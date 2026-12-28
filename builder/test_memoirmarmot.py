"""MemoirMarmot source page, served as is over a local port, so its own CSP applies. Synthetic data."""
import base64
import functools
import json
import shutil
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "sources/apps/APPS-APPS-MemoirMarmot-v0.1.0.html"
STORE = "omn.apps.memoirmarmot.v1"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFElEQVR4nGP4z8DAwMDAxAADCAAAHgQBA1kCqOQAAAAASUVORK5CYII=")
SPY = """() => { const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); window.streams = [];
  navigator.mediaDevices.getUserMedia = c => real(c).then(s => { window.streams.push(s); return s; }); }"""
SECRET = "synthetic pass phrase"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class MemoirMarmot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        shutil.copy(SOURCE, Path(temp.name) / "index.html")
        server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=temp.name))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        cls.url = "http://127.0.0.1:%d/" % server.server_address[1]
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.ctx = self.browser.new_context(viewport={"width": 390, "height": 800}, accept_downloads=True)
        self.addCleanup(self.ctx.close)
        self.errors = []
        self.page = self.open()

    def open(self):
        page = self.ctx.new_page()
        page.set_default_timeout(8000)
        page.on("console", lambda m: m.type == "error" and self.errors.append(m.text))
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.on("request", lambda r: r.url.startswith((self.url, "data:", "blob:"))
                or self.errors.append("request " + r.url))
        page.on("dialog", lambda d: d.accept())
        page.goto(self.url)
        return page

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def click(self, name):
        self.page.get_by_role("button", name=name, exact=True).click()

    def msg(self):
        return self.page.locator("#msg").inner_text()

    def saved(self):
        return json.loads(self.page.evaluate("k => localStorage.getItem(k)", STORE))

    def raw(self, key=STORE):
        return self.page.evaluate("k => localStorage.getItem(k)", key)

    def add(self, name, born=""):
        self.click("People")
        self.page.fill("#newName", name)
        self.click("Add person")
        if born:
            self.page.fill("#born", born)

    def answer(self, text):
        self.click("Stories")
        self.page.locator("#questions textarea").first.fill(text)

    def backup(self, secret=SECRET):
        self.page.fill("#pass1", secret)
        self.page.fill("#pass2", secret)
        with self.page.expect_download() as download:
            self.page.locator("#export").click()
        return Path(download.value.path()).read_text("utf8")

    def restore(self, raw, secret=SECRET):
        self.page.evaluate("() => document.getElementById('msg').textContent = ''")
        self.page.fill("#openPass", secret)
        self.page.locator("#restore").set_input_files(
            {"name": "synthetic.json", "mimeType": "application/json", "buffer": raw.encode()})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.replace('Opening the copy...', '') !== ''")

    def ask(self, name, text):
        self.click("Question")
        self.page.fill("#dailyWho", name)
        self.page.fill("#dailyText", text)
        self.click("Save answer")

    def write(self, to, date, text):
        self.click("Letters")
        self.page.fill("#letterTo", to)
        self.page.fill("#letterDate", date)
        self.page.fill("#letterText", text)
        self.click("Seal letter")

    def test_question_of_the_day(self):
        self.page.clock.set_fixed_time("2030-03-10T12:00:00")
        self.page.reload()
        self.click("Question")
        self.assertIn("Quizzical Quokka", self.page.locator("#tab-daily h2").first.inner_text())
        first = self.page.inner_text("#dailyQuestion")
        self.ask("Ada <b>x</b>", "")
        self.assertIn("answer", self.msg())
        self.ask("Ada <b>x</b>", "Porridge.")
        self.ask("Ben", "Toast.")
        self.ask("Ben", "Eggs.")
        self.page.reload()
        self.click("Question")
        self.assertEqual(self.page.inner_text("#dailyQuestion"), first)
        rows = self.page.locator("#dailyPast li")
        self.assertEqual(rows.count(), 2)
        for part in (first, "2030-03-10", "Ben", "Eggs."):
            self.assertIn(part, self.page.inner_text("#dailyPast"))
        self.assertEqual(self.page.locator("#dailyPast b b").count(), 0)
        self.page.clock.set_fixed_time("2030-03-11T12:00:00")
        self.page.reload()
        self.click("Question")
        self.assertNotEqual(self.page.inner_text("#dailyQuestion"), first)

    def test_letter_stays_closed_until_its_date(self):
        self.page.clock.set_fixed_time("2030-03-10T12:00:00")
        self.page.reload()
        self.click("Letters")
        said = self.page.inner_text("#tab-letters")
        for part in ("Postdated Possum", "cannot truly enforce", "stored readably on this device"):
            self.assertIn(part, said)
        self.write("Kid", "2030-03-10", "Too soon.")
        self.assertIn("after today", self.msg())
        self.write("Kid", "2030-04-01", "Hidden words.")
        self.assertIn("2030-04-01", self.page.inner_text("#letters"))
        self.assertNotIn("Hidden words", self.page.locator("main").text_content())
        self.assertEqual(self.page.input_value("#letterText"), "")
        self.page.evaluate("() => { window.print = () => {}; }")
        self.click("Print pages")
        self.assertNotIn("Hidden words", self.page.locator("#book").text_content())
        self.page.clock.set_fixed_time("2030-04-01T08:00:00")
        self.page.reload()
        self.click("Letters")
        self.click("Open letter 1")
        self.assertIn("Hidden words.", self.page.inner_text("#letters"))

    def test_new_things_are_in_the_locked_copy_and_old_saves_load(self):
        self.ask("Ada", "Porridge.")
        self.write("Kid", "2199-01-01", "Hidden words.")
        before = self.saved()
        copy = self.backup()
        self.page.fill("#dailyText", "draft") if self.page.locator("#dailyText").is_visible() else None
        self.click("Delete all")
        self.assertEqual(self.page.locator("#dailyText").input_value(), "")
        self.restore(copy)
        self.assertEqual(self.saved(), before)
        old = {"app": "memoirmarmot", "schema": 1, "people": []}
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(old)])
        self.page.reload()
        self.assertNotIn("could not be read", self.msg())
        self.click("Question")
        self.assertEqual(self.page.locator("#dailyPast li").count(), 1)
        self.assertIn("No answers yet", self.page.inner_text("#dailyPast"))

    def record(self, button):
        self.page.get_by_role("button", name=button).click()
        self.page.get_by_role("button", name="Stop recording").wait_for()
        self.page.wait_for_timeout(400)
        self.page.get_by_role("button", name="Stop recording").click()
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Recording saved.'")

    def media(self):
        return self.page.evaluate("""() => new Promise(done => { const o = indexedDB.open('omn.apps.memoirmarmot.media');
            o.onsuccess = () => { const g = o.result.transaction('items').objectStore('items').getAll();
                g.onsuccess = () => { o.result.close(); done(g.result); }; }; })""")

    def mic_off(self):
        return self.page.evaluate("window.streams.length > 0 && window.streams.every(s => s.getTracks().every(t => t.readyState === 'ended'))")

    def face(self, name, note):
        self.click("Faces")
        self.page.fill("#faceName", name)
        self.page.fill("#faceNote", note)
        self.page.locator("#facePhoto").set_input_files({"name": "p.png", "mimeType": "image/png", "buffer": PNG})
        self.click("Add face")
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Face added.'")

    def test_interview_answer_can_be_recorded(self):
        self.page.evaluate(SPY)
        self.add("Ada Example")
        self.click("Stories")
        self.assertIn("Vocal Vole", self.page.inner_text("#tab-stories"))
        self.assertEqual(self.page.evaluate("window.streams.length"), 0)   # no microphone before the tap
        self.record("Record an answer to: What is the first place you remember living?")
        self.assertTrue(self.mic_off())
        item = self.media()[0]
        self.assertEqual((item["kind"], item["for"], item["key"]), ("voice", "answer", "p1/childhood1"))
        self.assertTrue(item["data"].startswith("data:audio/"))
        self.page.reload()
        self.click("Stories")
        audio = self.page.locator("#questions audio")
        self.assertEqual(audio.count(), 1)
        self.page.wait_for_function("() => document.querySelector('#questions audio').readyState > 0")   # CSP lets it load
        self.click("Delete recording")
        self.page.wait_for_function("() => !document.querySelector('#questions audio')")
        self.assertEqual(self.media(), [])

    def test_leaving_the_part_stops_the_microphone_and_keeps_the_recording(self):
        self.page.evaluate(SPY)
        self.add("Ada Example")
        self.click("Stories")
        self.page.get_by_role("button", name="Record an answer to: What is the first place you remember living?").click()
        self.page.get_by_role("button", name="Stop recording").wait_for()
        self.page.wait_for_timeout(400)
        self.click("Tree")
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'Recording saved.'")
        self.assertTrue(self.mic_off())
        self.click("People")
        self.click("Delete person")
        self.page.wait_for_timeout(300)
        self.assertEqual(self.media(), [])

    def test_refused_microphone_says_so(self):
        self.page.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('no', 'NotAllowedError')); }")
        self.click("Question")
        self.page.fill("#dailyWho", "Ada")
        self.page.get_by_role("button", name="Record a spoken answer").click()
        self.page.wait_for_function("() => document.getElementById('msg').textContent.includes('not allowed')")
        self.assertEqual(self.media(), [])

    def test_question_of_the_day_voice_answer(self):
        self.page.clock.set_system_time("2030-03-10T12:00:00")
        self.page.reload()
        self.page.evaluate(SPY)
        self.click("Question")
        self.assertIn("Warbling Wombat", self.page.inner_text("#tab-daily"))
        self.page.get_by_role("button", name="Record a spoken answer").click()
        self.assertIn("who is answering", self.msg())
        self.page.fill("#dailyWho", "Ben <b>x</b>")
        self.record("Record a spoken answer")
        self.assertTrue(self.mic_off())
        said = self.page.inner_text("#dailyVoices")
        for part in ("2030-03-10", "Ben <b>x</b>", self.page.inner_text("#dailyQuestion")):
            self.assertIn(part, said)
        self.assertEqual(self.page.locator("#dailyVoices audio").count(), 1)
        self.click("Delete recording")
        self.page.wait_for_function("() => !document.querySelector('#dailyVoices audio')")

    def test_faces_and_voices_viewer(self):
        self.page.evaluate(SPY)
        self.click("Faces")
        said = self.page.inner_text("#tab-faces")
        for part in ("Familiar Finch", "personal"):
            self.assertIn(part, said)
        self.face("Rosa <i>x</i>", "Your daughter")
        self.face("Sam", "Your neighbour")
        self.record("Record a voice note for Rosa <i>x</i>")
        self.assertTrue(self.mic_off())
        face = [m for m in self.media() if m["kind"] == "face"][0]
        self.assertTrue(face["photo"].startswith("data:image/jpeg;base64,"))
        self.page.reload()
        self.click("Faces")
        self.click("Show Rosa <i>x</i> large")
        view = self.page.locator("#viewer")
        for part in ("Rosa <i>x</i>", "Your daughter", "1 of 2"):
            self.assertIn(part, view.inner_text())
        self.assertGreater(self.page.evaluate("document.querySelector('#viewer img').naturalWidth"), 0)
        self.assertEqual(view.locator("i").count(), 0)
        self.click("Play voice note 1")
        self.click("Next")
        self.assertIn("Sam", view.inner_text())
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)
        self.page.keyboard.press("Escape")
        self.assertFalse(view.is_visible())
        self.click("Delete Rosa <i>x</i>")
        self.page.wait_for_function("() => document.querySelectorAll('#faces li.face').length === 1")
        self.assertEqual([m["name"] for m in self.media()], ["Sam"])

    def test_tap_a_photo_to_call(self):
        self.click("Faces")
        self.page.fill("#facePhone", "555-0100")
        self.face("Rosa", "Your daughter")
        self.face("Sam", "Your neighbour")
        link = self.page.locator("#callBook a")
        self.assertEqual(link.count(), 1)
        self.assertEqual(link.get_attribute("href"), "tel:5550100")
        self.assertIn("Call Rosa", link.inner_text())
        self.assertGreater(link.bounding_box()["height"], 120)
        self.page.evaluate("window.prompt = () => '555 0111 #2'")
        self.click("Phone number for Sam")
        self.page.wait_for_function("() => document.querySelectorAll('#callBook a').length === 2")
        self.page.reload()
        self.click("Faces")
        self.page.wait_for_function("() => document.querySelectorAll('#callBook a').length === 2")
        self.assertEqual(self.page.locator("#callBook a").last.get_attribute("href"), "tel:5550111%232")
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390)

    def test_recordings_and_photos_are_in_the_locked_copy(self):
        self.add("Ada Example")
        self.click("Stories")
        self.record("Record an answer to: What is the first place you remember living?")
        self.face("Rosa", "Your daughter")
        before = sorted(self.media(), key=lambda m: m["id"])
        copy = self.backup()
        self.assertNotIn("Rosa", copy)
        self.click("Delete all")
        self.page.wait_for_function("() => document.getElementById('msg').textContent === 'All deleted.'")
        self.assertEqual(self.media(), [])
        self.restore(copy)
        self.assertIn("restored", self.msg())
        self.assertEqual(sorted(self.media(), key=lambda m: m["id"]), before)

    def test_bad_media_in_a_copy_is_refused_and_older_copies_keep_faces(self):
        self.face("Rosa", "Your daughter")
        before = self.media()
        text = {"app": "memoirmarmot", "schema": 1, "people": []}
        bad = dict(before[0], photo="data:text/html;base64,AAAA")
        self.restore(self.lock({**text, "media": [bad]}))
        self.assertIn("not restored", self.msg())
        self.assertEqual(self.media(), before)
        self.restore(self.lock(text))
        self.assertIn("restored", self.msg())
        self.assertEqual(self.media(), before)

    def lock(self, plain):
        """A copy made the same way the page makes one, holding any content."""
        return self.page.evaluate("""async ([plain, secret]) => {
            const b = a => btoa(String.fromCharCode(...new Uint8Array(a))), e = new TextEncoder();
            const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
            const base = await crypto.subtle.importKey('raw', e.encode(secret), 'PBKDF2', false, ['deriveKey']);
            const key = await crypto.subtle.deriveKey({name: 'PBKDF2', hash: 'SHA-256', salt, iterations: 600000}, base, {name: 'AES-GCM', length: 256}, false, ['encrypt']);
            const out = await crypto.subtle.encrypt({name: 'AES-GCM', iv}, key, e.encode(plain));
            return JSON.stringify({app: 'memoirmarmot', locked: 1, iterations: 600000, salt: b(salt), iv: b(iv), data: b(out)});
        }""", [json.dumps(plain), SECRET])

    # ----- home videos: a synthetic tape, two seconds red then two seconds blue -----
    def tape(self, name="tape.webm"):
        data = self.page.evaluate("""async () => {
            const c = document.createElement('canvas'); c.width = 64; c.height = 48; const g = c.getContext('2d');
            const rec = new MediaRecorder(c.captureStream(20)), parts = [];
            rec.ondataavailable = e => parts.push(e.data);
            const t0 = performance.now(), draw = () => { g.fillStyle = performance.now() - t0 < 2000 ? '#c00' : '#00c'; g.fillRect(0, 0, 64, 48); };
            draw(); const timer = setInterval(draw, 40); rec.start();
            await new Promise(r => setTimeout(r, 4000));
            await new Promise(r => { rec.onstop = r; rec.stop(); }); clearInterval(timer);
            return new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result.split(',')[1]); f.readAsDataURL(new Blob(parts)); });
        }""")
        self.click("Videos")
        self.page.locator("#tape").set_input_files({"name": name, "mimeType": "video/webm", "buffer": base64.b64decode(data)})
        self.page.wait_for_function("() => document.getElementById('msg').textContent.startsWith('Video ready')")

    def test_cut_a_clip_from_a_video(self):
        self.click("Videos")
        self.assertIn("Snippy Stoat", self.page.inner_text("#tab-videos"))
        self.click("Save clip file")
        self.assertIn("Choose a video", self.msg())
        self.tape()
        self.page.fill("#from", "0:03")
        self.page.fill("#to", "0:01")
        self.click("Save clip file")
        self.assertIn("after the start", self.msg())
        self.page.fill("#from", "0:01")
        self.page.fill("#to", "0:02.5")
        with self.page.expect_download(timeout=20000) as download:
            self.click("Save clip file")
        self.assertRegex(download.value.suggested_filename, r"^tape-clip\.(webm|mp4)$")
        clip = Path(download.value.path()).read_bytes()
        seconds = self.page.evaluate("""async b => { const v = document.createElement('video'); v.src = 'data:video/webm;base64,' + b;
            await new Promise(r => v.onloadedmetadata = r);
            if (v.duration === Infinity) { v.currentTime = 1e9; await new Promise(r => v.onseeked = r); }
            return v.duration; }""", base64.b64encode(clip).decode())
        self.assertTrue(0.8 < seconds < 2.6, seconds)

    def test_split_a_tape_into_the_family_archive(self):
        self.tape("<b>holiday</b>.webm")
        self.assertIn("Chapter Chinchilla", self.page.inner_text("#tab-videos"))
        self.click("Suggest parts")
        self.page.wait_for_function("() => document.querySelectorAll('#parts li').length === 2")
        self.page.get_by_role("button", name="Use part 2", exact=True).click()
        self.assertRegex(self.page.input_value("#from"), r"^0:0(1\.[5-9]|2(\.\d)?)$")
        self.click("Add to archive")
        self.assertIn("title", self.msg())
        self.page.fill("#clipTitle", "Blue <i>day</i>")
        self.page.fill("#clipYear", "1994")
        self.page.fill("#clipWho", "Ada, Ben")
        self.click("Add to archive")
        self.page.reload()
        self.click("Videos")
        text = self.page.inner_text("#archive")
        for part in ("Blue <i>day</i>", "1994", "Ada, Ben", "<b>holiday</b>.webm"):
            self.assertIn(part, text)
        self.assertEqual(self.page.locator("#archive i, #archive b b").count(), 0)
        self.page.get_by_role("button", name="Play Blue <i>day</i>", exact=True).click()
        self.assertIn("holiday", self.msg())   # asks for the tape again: videos are not stored
        copy = self.backup()
        self.click("Delete all")
        self.assertEqual(self.page.locator("#archive button").count(), 0)
        self.restore(copy)
        self.assertEqual(self.saved()["clips"][0]["title"], "Blue <i>day</i>")
        self.click("Videos")
        self.page.get_by_role("button", name="Remove Blue <i>day</i>", exact=True).click()
        self.assertEqual(self.saved()["clips"], [])
        plain = {"app": "memoirmarmot", "schema": 1, "people": []}
        self.restore(self.lock(plain))   # a copy from before videos still opens
        self.assertEqual(self.saved()["clips"], [])
        self.restore(self.lock(dict(plain, clips=[{"title": "x", "year": None, "who": "", "tape": "t", "from": 5, "to": 1}])))
        self.assertIn("not restored", self.msg())
        self.assertTrue(self.page.evaluate("() => document.documentElement.scrollWidth <= 390"))

    def test_home_link_and_policy(self):
        text = SOURCE.read_text("utf8")
        self.assertEqual(text.count('href="../"'), 1)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn("innerHTML", text.split("<script>")[1])
        self.assertEqual(self.page.title(), "MemoirMarmot")

    def test_answers_are_kept_per_person(self):
        self.add("Ada <b>Example</b>")
        self.answer("A blue door.")
        self.add("Ben Example")
        self.click("Stories")
        self.assertEqual(self.page.locator("#questions textarea").first.input_value(), "")
        self.page.select_option("#theme", "work")
        self.answer("Baked bread.")
        self.page.reload()
        self.click("Stories")
        self.page.select_option("#who", label="Ada <b>Example</b>")
        self.assertEqual(self.page.locator("#questions textarea").first.input_value(), "A blue door.")
        self.assertEqual(self.page.locator("main b b").count(), 0)

    def test_tree_and_timeline(self):
        self.add("Gran Example", "1930")
        self.add("Mum Example", "1958")
        self.page.select_option("#parent1", label="Gran Example")
        self.add("Kid Example", "1990")
        self.page.select_option("#parent1", label="Mum Example")
        self.page.select_option("#who", label="Gran Example")
        offered = self.page.locator("#parent1 option").all_inner_texts()
        self.assertNotIn("Kid Example", offered)   # a descendant cannot be a parent
        self.page.fill("#eventYear", "1950")
        self.page.fill("#eventText", "Moved to the coast")
        self.click("Add event")
        self.click("Tree")
        self.assertIn("Kid Example", self.page.locator("#tree > li > ul > li > ul > li").inner_text())
        self.click("Timeline")
        rows = self.page.locator("#timeline li").all_inner_texts()
        self.assertEqual([r[:4] for r in rows], ["1930", "1950", "1958", "1990"])
        self.click("People")
        self.click("Delete person")
        self.assertEqual([p["parents"] for p in self.saved()["people"]], [[], ["p2"]])

    def test_bad_year_is_refused_and_data_reloads(self):
        self.add("Ada Example", "1950")
        self.page.fill("#born", "12")
        self.page.locator("#born").blur()
        self.assertIn("Year", self.msg())
        self.assertEqual(self.page.input_value("#born"), "1950")
        self.page.fill("#name", "   ")
        self.page.locator("#name").blur()
        self.assertEqual(self.page.input_value("#name"), "Ada Example")
        self.page.reload()
        self.assertNotIn("could not be read", self.msg())
        self.assertEqual(self.saved()["people"][0]["born"], 1950)

    def test_locked_file_round_trip_and_wrong_password(self):
        self.add("Ada Example", "1950")
        self.answer("A blue door.")
        copy = self.backup()
        self.assertNotIn("Ada", copy)
        self.assertNotIn("blue door", copy)
        self.assertGreaterEqual(json.loads(copy)["iterations"], 600000)
        self.assertEqual(self.page.input_value("#pass1"), "")
        before = self.saved()
        self.click("Delete all")
        self.restore(copy, "not the right one")
        self.assertIn("Wrong password", self.msg())
        self.assertIsNone(self.raw())
        for bad in ("not json", json.dumps(before), json.dumps({**json.loads(copy), "iterations": 1})):
            self.restore(bad)
            self.assertIn("not restored", self.msg())
            self.assertIsNone(self.raw())
        self.restore(copy)
        self.assertIn("restored", self.msg())
        self.assertEqual(self.saved(), before)

    def test_short_or_unmatched_password_makes_no_file(self):
        downloads = []
        self.page.on("download", lambda d: downloads.append(d))
        for one, two in (("short", "short"), (SECRET, SECRET + "x")):
            self.page.fill("#pass1", one)
            self.page.fill("#pass2", two)
            self.page.locator("#export").click()
            self.assertIn("password", self.msg())
        self.page.wait_for_timeout(300)
        self.assertEqual(downloads, [])

    def test_print_pages(self):
        self.add("Ada <i>Example</i>", "1950")
        self.answer("A blue door.")
        self.page.evaluate("() => { window.print = () => { window.printed = true; }; }")
        self.click("Print pages")
        self.assertTrue(self.page.evaluate("window.printed"))
        self.page.emulate_media(media="print")
        book = self.page.locator("#book").inner_text()
        self.assertIn("Ada <i>Example</i>", book)
        self.assertIn("A blue door.", book)
        self.assertFalse(self.page.locator("#tab-stories").is_visible())

    def test_failed_save_keeps_screen_and_memory_and_says_so(self):
        self.add("Ada Example")
        old = self.raw()
        self.page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('full'); }; }")
        self.add("Ben Example")
        self.assertIn("Not saved", self.msg())
        self.assertEqual(self.page.locator("#who option").all_inner_texts(), ["Ada Example", "Ben Example"])
        self.assertEqual(self.raw(), old)
        self.assertIn("locked", self.backup())

    def test_first_unreadable_copy_is_kept(self):
        self.page.evaluate("k => localStorage.setItem(k, '{first')", STORE)
        self.page.reload()
        self.assertIn("could not be read", self.msg())
        self.add("Ada Example")
        self.assertEqual(self.raw(STORE + ".unread"), "{first")
        self.page.evaluate("k => localStorage.setItem(k, '{second')", STORE)
        self.page.reload()
        self.add("Ben Example")
        self.assertEqual((self.raw(), self.raw(STORE + ".unread")), ("{second", "{first"))
        self.click("Delete all")
        self.assertIsNone(self.raw(STORE + ".unread"))

    def test_loop_in_family_is_unreadable(self):
        self.add("Ada Example")
        self.add("Ben Example")
        data = self.saved()
        data["people"][0]["parents"] = ["p2"]
        data["people"][1]["parents"] = ["p1"]
        self.page.evaluate("([k, v]) => localStorage.setItem(k, v)", [STORE, json.dumps(data)])
        self.page.reload()
        self.assertIn("could not be read", self.msg())

    def test_other_tab_is_followed_and_focus_kept(self):
        self.add("Ada Example")
        other = self.open()
        self.page.locator("#born").focus()
        other.fill("#name", "Ada Changed")
        self.page.wait_for_function("() => document.getElementById('name').value === 'Ada Changed'")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "born")

    def test_other_tab_is_not_overwritten_when_this_one_has_unsaved_work(self):
        self.add("Ada Example")
        other = self.open()
        self.page.evaluate("""() => { window.real = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new Error('full'); }; }""")
        self.page.fill("#name", "Mine")
        self.page.evaluate("() => { Storage.prototype.setItem = window.real; }")
        other.fill("#name", "Theirs")
        self.page.locator("#conflict").wait_for()
        self.page.fill("#name", "Mine again")
        self.assertEqual(self.saved()["people"][0]["name"], "Theirs")
        self.assertEqual(self.page.input_value("#name"), "Mine again")
        self.click("Keep this version")
        self.assertEqual(self.saved()["people"][0]["name"], "Mine again")
        self.assertFalse(self.page.locator("#conflict").is_visible())

    def test_focus_after_removing(self):
        self.add("Ada Example")
        self.page.fill("#eventYear", "1950")
        self.page.fill("#eventText", "Something")
        self.click("Add event")
        self.click("Remove event 1")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "eventYear")
        self.click("Delete person")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "newName")

    def test_fits_narrow_screen_in_light_and_dark(self):
        self.add("Ada Example", "1950")
        self.add("B" * 80)
        self.ask("C" * 80, "D" * 300)
        self.write("E" * 80, "2199-01-01", "F")
        self.face("G" * 80, "H" * 200)
        for dark in (False, True):
            if dark:
                self.page.locator("#look").click()
            for name in ("People", "Stories", "Tree", "Timeline", "Question", "Letters", "Faces"):
                self.click(name)
                self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, name)
                small = self.page.evaluate("""() => [...document.querySelectorAll('button,select,input,textarea')]
                    .filter(e => e.type !== 'file' && e.offsetParent)
                    .filter(e => e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)
                    .map(e => e.outerHTML.slice(0, 80))""")
                self.assertEqual(small, [], name)
                unnamed = self.page.evaluate("""() => [...document.querySelectorAll('input,select,textarea')]
                    .filter(e => !e.labels.length && !e.getAttribute('aria-label')).map(e => e.outerHTML)""")
                self.assertEqual(unnamed, [], name)


if __name__ == "__main__":
    unittest.main()

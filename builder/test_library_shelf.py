"""The Library reads saved course progress: what to carry on with and what is due. It never writes. Synthetic records."""
import json
import unittest

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

SEED = """([c, o]) => {
  const day = n => { const d = new Date(); d.setDate(d.getDate() + n); const p = x => String(x).padStart(2, '0');
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) };
  if (c.kind === 'pmq') {
    const t = Date.now() - (o.ago || 30) * 864e5;
    localStorage.setItem('pmquiz.reviewlog', JSON.stringify({v: 1, events: [
      {q: '1:00000001', d: 1, t: t, ok: 0, r: 1}, {q: '1:00000001', d: 1, t: t, ok: 0, r: 1},
      {q: '2:00000002', d: 2, t: t, ok: 1, r: 3}, {q: '3:00000003', d: 3, t: Date.now() - 1000, ok: 1, r: 4},
      {q: 'bad', d: 1, t: t, r: 1}]}));
    return;
  }
  const done = {}, q = {}, qd = {};
  (o.done || [c.lessons[0][0]]).forEach(i => done[i] = true);
  q[c.cards[0]] = 'review';
  q[c.cards[1]] = 'got';                                    // no date saved: the old kind of answer
  q[c.cards[2]] = 'got'; qd[c.cards[2]] = {b: 2, d: day(2)};  // not due yet
  q[c.cards[3]] = 'got'; qd[c.cards[3]] = {b: 2, d: day(900)}; // a clock that was wrong
  q[c.cards[4]] = 'got'; qd[c.cards[4]] = {b: 9, d: 'nonsense'};
  localStorage.setItem(c.key + '.progress', JSON.stringify(
    {v: 2, first: day(-40), done: done, q: q, qd: qd, days: [day(-(o.ago || 30))], log: []}));
}"""
ALL = "() => JSON.stringify(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)]))"
SUMMARY = "c => OmnevumShelf.summary(c, k => localStorage.getItem(k), new Date())"


class Shelf(OfflineFiles):
    def setUp(self):
        super().setUp()
        self.courses = json.loads((SITE / "library/index/courses.json").read_text("utf-8"))
        self.kd = [c for c in self.courses if c["kind"] == "kd"]

    def library(self):
        p = self.tab(hub=True)
        p.goto(ORIGIN + "/library/")
        for name in ("kd-due.js", "fsrs.js", "shelf.js"):
            p.add_script_tag(url=ORIGIN + "/library/" + name)
        return p

    def summary(self, p):
        before = p.evaluate(ALL)
        out = p.evaluate(SUMMARY, self.courses)
        self.assertEqual(before, p.evaluate(ALL), "the Library must not write")
        return out

    def page_count(self, p, course):
        """The number the course's own page shows."""
        q = self.tab(hub=True, beside=p)
        q.goto(ORIGIN + "/" + course["href"] + ("#me" if course["kind"] == "kd" else ""))
        if course["kind"] == "pmq":
            self.wait(q, "/due now/.test((document.getElementById('reviewStatus')||{}).textContent||'')")
            n = int(q.evaluate("parseInt(document.getElementById('reviewStatus').textContent, 10)"))
        else:
            self.wait(q, "!!document.querySelector('#review-stats .kd-calendar')")
            n = int(q.evaluate("""[...document.querySelectorAll('#review-stats h3')].filter(h => h.textContent === 'Due in the next 30 days')[0]
                .nextElementSibling.nextElementSibling.querySelector('.kd-day strong').textContent"""))
        q.close()
        return n

    def test_due_equals_each_course_page(self):
        for c in self.courses:
            with self.subTest(c["id"]):
                p = self.library()
                p.evaluate(SEED, [c, {}])
                out = self.summary(p)
                want = c["href"] + ("#review" if c["kind"] == "pmq" else "#drill")
                self.assertEqual([want], [x["href"] for x in out["due"]["courses"]])
                self.assertEqual(out["due"]["total"], out["due"]["courses"][0]["n"])
                self.assertEqual(self.page_count(p, c), out["due"]["courses"][0]["n"])
                p.context.close()

    def test_next_is_the_latest_course_and_its_first_unfinished_lesson(self):
        p = self.library()
        a, b = self.kd[0], self.kd[1]
        p.evaluate(SEED, [a, {"ago": 1, "done": [a["lessons"][0][0], a["lessons"][2][0]]}])
        p.evaluate(SEED, [b, {"ago": 5}])
        nxt = self.summary(p)["next"]
        self.assertEqual((a["title"], a["lessons"][1][1]), (nxt["title"], nxt["lesson"]))
        self.assertEqual(a["href"] + "#c-" + a["lessons"][1][0], nxt["href"])
        p.goto(ORIGIN + "/" + nxt["href"])
        self.wait(p, "document.body.innerText.includes(%s)" % json.dumps(a["lessons"][1][1]))

    def test_finished_and_empty(self):
        p = self.library()
        self.assertEqual({"next": None, "due": {"total": 0, "courses": []}}, self.summary(p))
        a = self.kd[0]
        p.evaluate(SEED, [a, {"done": [i for i, _ in a["lessons"]]}])
        self.assertIsNone(self.summary(p)["next"])

    def test_junk_scheduling_fields_are_ignored_as_the_course_engine_ignores_them(self):
        p = self.library()
        a = self.kd[0]
        p.evaluate("""c => { const d = new Date(Date.now() + 100 * 864e5).toISOString().slice(0, 10);
            localStorage.setItem(c.key + '.progress', JSON.stringify({v: 2, first: '2026-01-01', done: {},
              q: {[c.cards[0]]: 'got'}, qd: {[c.cards[0]]: {b: 1, d: d, s: 'x', last: 'nope'}}})); }""", a)
        self.assertEqual(1, self.summary(p)["due"]["total"])

    def test_damaged_records_are_skipped(self):
        p = self.library()
        good = self.kd[0]
        p.evaluate(SEED, [good, {}])
        bad = ["{", "null", "[]", '{"v":9}', '{"v":2,"first":"2026-01-01","done":[],"q":"x","qd":7,"log":{},"days":5}',
               '{"v":2,"first":"nope"}']
        for course, text in zip(self.kd[1:], bad):
            p.evaluate("a => localStorage.setItem(a[0], a[1])", [course["key"] + ".progress", text])
        p.evaluate("() => localStorage.setItem('pmquiz.reviewlog', '{\"events\":5}')")
        out = self.summary(p)
        self.assertEqual([good["href"] + "#drill"], [x["href"] for x in out["due"]["courses"]])
        self.assertEqual(good["title"], out["next"]["title"])
        thrown = p.evaluate("c => OmnevumShelf.summary(c, () => { throw new Error('blocked') }, new Date())", self.courses)
        self.assertEqual({"next": None, "due": {"total": 0, "courses": []}}, thrown)

    def test_a_record_under_the_earlier_id_counts(self):
        p = self.library()
        c = next(x for x in self.kd if x["prev"])
        old, new = c["prevCh"]
        ids = [i for i, _ in c["lessons"]]
        self.assertIn(new, ids)
        p.evaluate("""([k, l]) => localStorage.setItem(k, JSON.stringify(
            {v: 2, first: '2026-01-01', done: {[l]: true}, q: {[l + ':0']: 'review'}, days: ['2026-01-02']}))""",
                   [c["prev"] + ".progress", old])
        out = self.summary(p)
        self.assertEqual((c["title"], next(t for i, t in c["lessons"] if i != new), 1), (out["next"]["title"], out["next"]["lesson"], out["due"]["total"]))

    def test_a_future_date_does_not_hold_continue(self):
        p = self.library()
        a, b, c = self.kd[0], self.kd[1], next(x for x in self.courses if x["kind"] == "pmq")
        p.evaluate(SEED, [a, {"ago": 1}])
        p.evaluate("""k => localStorage.setItem(k, JSON.stringify({v: 2, first: '2099-01-01', done: {x: true},
            days: ['2099-01-02'], log: [{id: 'a', g: 3, at: 4e12}], at: 4e12}))""", b["key"] + ".progress")
        p.evaluate("""() => localStorage.setItem('pmquiz.reviewlog', JSON.stringify(
            {v: 1, events: [{q: '1:00000001', d: 1, t: 4e12, ok: 1, r: 3}]}))""")
        self.assertEqual(a["title"], self.summary(p)["next"]["title"])

    def test_finishing_a_chapter_by_reading_counts_as_studying(self):
        a, b = self.kd[0], self.kd[1]
        for button in ('button[data-c]', 'a.btn.primary:has-text("Next chapter")'):
            with self.subTest(button):
                p = self.library()
                p.evaluate(SEED, [a, {"ago": 9}])
                p.evaluate(SEED, [b, {"ago": 1}])
                self.assertEqual(b["title"], self.summary(p)["next"]["title"])
                p.goto(ORIGIN + "/" + a["href"] + "#r-" + a["lessons"][1][0])
                p.click(button)
                p.goto(ORIGIN + "/" + a["href"])            # a fresh load reads and saves the record again
                p.wait_for_timeout(300)
                p.goto(ORIGIN + "/library/")
                for name in ("kd-due.js", "fsrs.js", "shelf.js"):
                    p.add_script_tag(url=ORIGIN + "/library/" + name)
                self.assertEqual(a["title"], self.summary(p)["next"]["title"])
                p.context.close()


    def test_the_reading_date_survives_reopening_and_saving(self):
        a = self.kd[0]
        p = self.library()
        p.evaluate(SEED, [a, {}])
        key = a["key"] + ".progress"
        p.evaluate("k => { const o = JSON.parse(localStorage.getItem(k)); o.at = 1760000000000; localStorage.setItem(k, JSON.stringify(o)) }", key)
        p.goto(ORIGIN + "/" + a["href"] + "#r-" + a["lessons"][2][0])
        p.locator('button[aria-controls]:has-text("Show answer")').first.click()
        p.locator('button.gr:visible').first.click()
        self.assertEqual(1760000000000, p.evaluate("k => JSON.parse(localStorage.getItem(k)).at", key))


class Page(OfflineFiles):
    def setUp(self):
        super().setUp()
        self.courses = json.loads((SITE / "library/index/courses.json").read_text("utf-8"))

    def open_library(self, seed=None, width=None):
        p = self.tab(hub=True)
        if width:
            p.set_viewport_size({"width": width, "height": 800})
        p.goto(ORIGIN + "/library/")
        if seed:
            p.evaluate(SEED, seed)
            p.reload()
        self.wait(p, "!document.getElementById('example').hidden")
        return p

    def test_order_and_label(self):
        p = self.open_library()
        ids = p.evaluate("""[...document.querySelectorAll('main [id]')].map(e => e.id).filter(i =>
            ['q', 'continue', 'reviews', 'courses', 'guides', 'prompts', 'scripts', 'recipes'].includes(i))""")
        want = ["q", "continue", "reviews", "courses", "guides", "prompts", "scripts", "recipes"]
        self.assertEqual([i for i in want if i in ids], ids)
        self.assertTrue({"q", "continue", "reviews", "courses", "prompts", "scripts"} <= set(ids))
        self.assertEqual("Ask the Library", p.get_attribute("#q", "aria-label"))
        for c in self.courses:
            self.assertEqual(1, p.locator('#shelf-%s a[href="../%s"]' % (c["shelf"], c["href"])).count(), c["id"])
        self.assertNotIn("ScrollShed: browse", p.inner_text("main"))

    def test_continue_and_reviews_show_only_with_saved_progress(self):
        p = self.open_library()
        self.assertFalse(p.is_visible("#continue") or p.is_visible("#reviews"))
        a, b = [c for c in self.courses if c["kind"] == "kd"][:2]
        p.evaluate(SEED, [a, {"ago": 1}])
        p.evaluate(SEED, [b, {"ago": 5}])
        p.reload()
        self.wait(p, "!document.getElementById('continue').hidden")
        self.assertIn(a["title"], p.inner_text("#continue"))
        self.assertIn(a["lessons"][1][1], p.inner_text("#continue"))
        self.assertRegex(p.inner_text("#reviews"), r"\d+ \(from 2 courses\)")
        self.assertEqual(2, p.locator("#reviews li a").count())

    def test_example_is_invented_and_stores_nothing(self):
        p = self.open_library()
        p.click("#example")
        self.wait(p, "!document.getElementById('continue').hidden && !document.getElementById('reviews').hidden")
        self.assertEqual("Exit example", p.inner_text("#example"))
        self.assertIn("(from 2 courses)", p.inner_text("#reviews"))
        p.click("#example")
        self.assertFalse(p.is_visible("#continue") or p.is_visible("#reviews"))
        self.assertEqual("[]", p.evaluate(ALL))

    def test_due_quizzes_alone_are_called_quizzes(self):
        p = self.open_library()
        p.evaluate("""() => { window.OmnevumShelf = {summary: () => ({next: null, due: {total: 3, courses: [
            {kind: 'quiz', title: 'A', href: 'library/', n: 1}, {kind: 'quiz', title: 'B', href: 'library/', n: 2}]}})}; }""")
        p.click("#example")
        self.wait(p, "!document.getElementById('reviews').hidden")
        self.assertIn("(from 2 quizzes)", p.inner_text("#reviews"))

    def test_an_example_that_cannot_load_says_so(self):
        p = self.open_library()
        p.route("**/index/courses.json", lambda route: route.abort())
        p.click("#example")
        self.wait(p, "/could not load/.test(document.getElementById('status').textContent)")

    def test_opening_fetches_no_course_and_back_returns(self):
        p = self.tab(hub=True)
        seen = []
        p.on("request", lambda r: seen.append(r.url))
        p.goto(ORIGIN + "/library/")
        self.wait(p, "!document.getElementById('example').hidden")
        self.assertEqual([], [u for u in seen if "/courses/" in u.replace("index/courses.json", "") or "lessons.json" in u])
        p.click('#courses a[href="../%s"]' % self.courses[0]["href"])
        p.wait_for_url("**/" + self.courses[0]["href"])
        p.go_back()
        self.assertEqual(ORIGIN + "/library/", p.url)

    def test_narrow_screen_has_no_sideways_scroll(self):
        p = self.open_library(width=320)
        p.click("#example")
        self.wait(p, "!document.getElementById('continue').hidden")
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_searching_hides_the_shelf_and_blocked_storage_is_quiet(self):
        p = self.tab(hub=True)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.add_init_script("Object.defineProperty(window, 'localStorage', {get() { throw new Error('blocked') }})")
        p.goto(ORIGIN + "/library/")
        self.wait(p, "!document.getElementById('example').hidden")
        self.assertFalse(p.is_visible("#continue") or p.is_visible("#reviews"))
        p.fill("#q", "accounting")
        self.wait(p, "document.body.dataset.done === 'accounting'")
        self.assertFalse(p.is_visible("#courses"))
        self.assertEqual([], errors)


class Lessons(OfflineFiles):
    """Search inside lessons."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        index = SITE / "library/index"
        cls.rows = json.loads((index / "lessons.json").read_text("utf-8"))
        others = " ".join(f.read_text("utf-8").lower() for f in index.glob("*.json") if f.name != "lessons.json")
        texts = [" " + r[1].lower() + " " + r[3] + " " for r in cls.rows]
        everything = " ".join(texts)
        cls.found = []
        for n, row in enumerate(cls.rows):
            for w in row[3].split():
                if len(w) >= 8 and w.isascii() and w.isalpha() and w not in others and everything.count(w) == 1 \
                        and w not in row[1].lower():
                    cls.found.append((w, row))
                    break
            if len(cls.found) == 2:
                break

    def library(self, block=False, hold=None):
        p = self.tab(hub=True)
        self.asked = []
        p.on("request", lambda r: self.asked.append(r.url))
        if block:
            p.route("**/lessons.json", lambda route: route.abort())
        if hold is not None:
            p.route("**/lessons.json", lambda route: hold.append(route))
        p.goto(ORIGIN + "/library/")
        self.wait(p, "!document.getElementById('find').hidden")
        return p

    def lessons_asked(self):
        return len([u for u in self.asked if u.endswith("lessons.json")])

    def search(self, p, query):
        p.fill("#q", query)
        self.wait(p, "document.body.dataset.done === %s" % json.dumps(query))
        return p.inner_text("#results")

    def test_a_word_in_one_lesson_finds_it_and_opens_it(self):
        word, row = self.found[0]
        p = self.library()
        self.assertEqual(0, self.lessons_asked())
        out = self.search(p, word)
        self.assertIn(row[1], out)
        self.assertIn(row[2], out)
        self.assertEqual(1, p.locator("#results a").count())
        self.assertEqual("../" + row[0], p.get_attribute("#results a", "href"))
        wrong = word[:3] + ("q" if word[3] != "q" else "z") + word[4:]
        self.assertIn(row[1], self.search(p, wrong))
        self.assertEqual(1, self.lessons_asked())
        self.search(p, "zzqqxx")
        self.assertEqual("Not in the Library", p.inner_text("#status"))
        p.select_option("#type", "lessons")
        self.search(p, word)
        self.assertEqual(1, p.locator("#results a").count())
        p.click("#results a")
        self.wait(p, "location.hash === %s && !!document.body && document.body.innerText.includes(%s)"
                  % (json.dumps("#" + row[0].split("#")[1]), json.dumps(row[1])))

    def test_blocked_lessons_say_so_and_are_asked_again(self):
        p = self.library(block=True)
        self.assertTrue(self.search(p, "accounting"))
        self.assertIn("Lessons could not load", p.inner_text("#status"))
        self.search(p, "accountin")
        self.assertEqual(2, self.lessons_asked())

    def test_the_latest_query_wins_while_lessons_load(self):
        (first, _), (second, row) = self.found
        held = []
        p = self.library(hold=held)
        p.fill("#q", first)
        p.fill("#q", second)
        self.wait(p, "true")
        p.wait_for_timeout(500)
        self.assertEqual(1, len(held))
        held[0].fallback()
        self.wait(p, "document.body.dataset.done === %s" % json.dumps(second))
        p.wait_for_timeout(300)
        self.assertEqual(["../" + row[0]], p.eval_on_selector_all("#results a", "a => a.map(x => x.getAttribute('href'))"))

    def test_titles_show_while_lessons_are_still_loading(self):
        held = []
        p = self.library(hold=held)
        p.fill("#q", "accounting")
        self.wait(p, "document.querySelectorAll('#results a').length > 0")
        self.assertIn("Searching lessons", p.inner_text("#status"))
        p.fill("#q", "zzqqxx")
        self.wait(p, "!document.querySelector('#results a')")
        self.assertNotIn("Not in the Library", p.inner_text("#status"))
        held[0].fallback()
        self.wait(p, "document.body.dataset.done === 'zzqqxx'")
        self.assertEqual("Not in the Library", p.inner_text("#status"))

    def test_no_match_without_lesson_text_does_not_claim_absence(self):
        p = self.library(block=True)
        self.search(p, "zzqqxx")
        self.assertNotIn("Not in the Library", p.inner_text("#status"))
        self.assertIn("No title matches", p.inner_text("#status"))

    def test_on_a_phone_the_course_name_sits_under_the_lesson(self):
        p = self.library()
        p.set_viewport_size({"width": 320, "height": 700})
        self.search(p, self.found[0][0])
        a, s = p.locator("#results li.lesson a").bounding_box(), p.locator("#results li.lesson span").bounding_box()
        self.assertGreaterEqual(s["y"], a["y"] + a["height"] - 1)
        self.assertLessEqual(s["x"], a["x"] + 1)

    def test_on_a_phone_each_result_stands_apart(self):
        p = self.library()
        p.set_viewport_size({"width": 320, "height": 700})
        self.search(p, "stakeholder")
        rows = p.locator("#results li.lesson")
        self.assertGreater(rows.count(), 1)
        a, s = rows.nth(0).locator("a").bounding_box(), rows.nth(0).locator("span").bounding_box()
        b = rows.nth(1).locator("a").bounding_box()
        within, between = s["y"] - (a["y"] + a["height"]), b["y"] - (s["y"] + s["height"])
        self.assertGreaterEqual(between, within + 8)

    def test_home_search_does_not_fetch_lessons(self):
        p = self.tab(hub=True)
        self.asked = []
        p.on("request", lambda r: self.asked.append(r.url))
        p.locator('[data-omn-panel-target="apps"]:visible').first.click()
        p.fill("#appFilter", "accounting")
        self.wait(p, "document.getElementById('omnMore').dataset.done === 'accounting'")
        self.assertEqual(0, self.lessons_asked())

    def test_home_has_one_library_tile_found_by_its_old_name_and_a_pin_survives(self):
        p = self.tab(hub=True)
        p.locator('[data-omn-panel-target="apps"]:visible').first.click()
        tile = p.locator('.groups a.tile[data-id="course-library"]')
        self.assertEqual(("Library", "./library/"), (tile.locator(".nm").inner_text().strip(), tile.get_attribute("href")))
        p.locator('.groups button.pin[data-id="course-library"]').click()
        p.reload()
        p.locator('[data-omn-panel-target="apps"]:visible').first.click()
        self.assertEqual("true", p.locator('.groups button.pin[data-id="course-library"]').get_attribute("aria-pressed"))
        p.fill("#appFilter", "ScrollShed")
        self.wait(p, "document.getElementById('omnMore').dataset.done === 'ScrollShed' || !!document.querySelector('.groups a.tile[data-id=course-library]').offsetParent")
        p.wait_for_timeout(1000)
        self.assertTrue(p.locator('.groups a.tile[data-id="course-library"]').is_visible()
                        or p.locator('#omnMore a[href="./library/"], #omnMore a[href="library/"]').count())
        rows = json.loads((SITE / "library/index/titles.json").read_text("utf-8"))
        self.assertEqual([["Library", "library/", ["ScrollShed"]]], [[r[0], r[1], r[5]] for r in rows if r[1] == "library/"])


if __name__ == "__main__":
    unittest.main()

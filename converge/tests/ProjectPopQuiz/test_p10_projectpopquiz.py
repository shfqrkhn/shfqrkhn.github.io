"""Phase 10 ProjectPopQuiz: daily cap, grade preview, TSV bank export and question notes."""
import csv
import datetime as dt
import io
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "KD-App"))
from p10_kd_course import fits, run

ROOT = Path(__file__).resolve().parents[3]
URL = (ROOT / "site/courses/projectpopquiz-exams/index.html").as_uri()
DAY = 86400000


def local_day():
    now = dt.date.today()
    return "%04d-%02d-%02d" % (now.year, now.month, now.day)


def open_quiz(page):
    now = int(time.time() * 1000)
    events = [
        {"q": "1:aaaaaaaa", "d": 1, "t": now - 2 * DAY, "ok": 1, "r": 3},
        {"q": "2:bbbbbbbb", "d": 2, "t": now - 10 * DAY, "ok": 0, "r": 1},
    ]
    seed = {
        "pmquiz.save": "1",
        "pmquiz.reviewlog": json.dumps({"v": 1, "events": events}),
        "pmquiz.reviewday": json.dumps({"d": "1999-01-01", "n": 99}),
    }
    page.add_init_script(
        "(s=>{ if (!sessionStorage.getItem('seeded')) { for (const k in s) localStorage.setItem(k, s[k]); sessionStorage.setItem('seeded','1'); } })("
        + json.dumps(seed)
        + ")"
    )
    page.goto(URL)
    page.wait_for_function("() => document.querySelectorAll('#readyList li').length === 8 && ((document.getElementById('readySuggest') || {textContent:''}).textContent.indexOf('Weakest now:') === 0)", timeout=8000)


def test_projectpopquiz_baseline(page):
    open_quiz(page)
    assert page.locator("#readyList li").count() == 8, "ready count: " + str(page.locator("#readyList li").count())
    suggestion = page.inner_text("#readySuggest")
    assert suggestion.startswith("Weakest now:"), "unexpected readySuggest: " + suggestion
    page.select_option("#dailyCap", "10")
    page.wait_for_function("() => localStorage.getItem('pmquiz.dailycap') === '10'")
    assert page.evaluate("localStorage.getItem('pmquiz.dailycap')") == "10", "dailycap not persisted: " + str(page.evaluate("localStorage.getItem('pmquiz.dailycap')"))
    page.reload()
    page.wait_for_function("() => !!document.getElementById('dailyCap') && document.getElementById('dailyCap').value === '10'")
    assert page.input_value("#dailyCap") == "10", "dailyCap input after reload: " + page.input_value("#dailyCap")
    page.evaluate("day => localStorage.setItem('pmquiz.reviewday', JSON.stringify({d: day, n: 10}))", local_day())
    page.reload()
    page.wait_for_function("() => (document.getElementById('forecastStatus') || {textContent:''}).textContent.indexOf('10 reviewed today, 0 left') >= 0")
    assert "10 reviewed today, 0 left" in page.inner_text("#forecastStatus"), "forecastStatus: " + page.inner_text("#forecastStatus")
    page.click("#startReviewBtn")
    page.wait_for_function("() => document.body.innerText.indexOf('Daily cap of 10 reached') >= 0")
    assert "Daily cap of 10 reached" in page.inner_text("body"), "daily cap notice missing after startReview"
    before = page.evaluate("localStorage.getItem('pmquiz.reviewlog')")
    page.evaluate("() => { const box = document.getElementById('importText') || document.querySelector('textarea'); if (box) box.value = 'broken::'; }")
    assert page.evaluate("localStorage.getItem('pmquiz.reviewlog')") == before, "reviewlog changed on unrelated edit"
    fits(page)


def test_projectpopquiz_2(page):
    open_quiz(page)
    before = page.evaluate("JSON.stringify(localStorage.getItem('pmquiz.reviewlog'))")
    compared = page.evaluate("""() => {
        const now = Date.now();
        const card = {due: now, stability: 1, difficulty: 5, reps: 1, lapses: 0, state: 2, last: now - 86400000};
        const preview = PMQ_API.previewGrades(card, now);
        const stored = Number(localStorage.getItem('pmquiz.retention'));
        const retention = [0.8, 0.85, 0.9, 0.95].includes(stored) ? stored : 0.9;
        const committed = [1,2,3,4].map(g => PMQ_API.fsrs.scheduleCard(Object.assign({}, card), g, now, retention).intervalDays);
        return {preview, committed, card};
    }""")
    assert compared["preview"] == compared["committed"], str(compared)
    assert compared["preview"] and len(compared["preview"]) == 4, str(compared["preview"])
    after = page.evaluate("JSON.stringify(localStorage.getItem('pmquiz.reviewlog'))")
    assert before == after, "previewGrades mutated reviewlog"
    fits(page)


def test_projectpopquiz_3(page):
    open_quiz(page)
    rows = page.evaluate("""() => PMQ_API.exportBank([
      {questionText:'Line one\\nLine two', choices:['A','B'], correctAnswer:0, explanation:'Keep\\nboth'}
    ])""")
    lines = rows.split("\n")
    assert lines[:3] == ["#separator:tab", "#html:false", "#columns:question\tanswer\texplanation"], str(lines[:3])
    parsed = list(csv.reader(io.StringIO("\n".join(lines[3:])), delimiter="\t"))
    assert parsed and all(len(row) == 3 for row in parsed), str(parsed)
    assert any("Line one" in row[0] for row in parsed), str(parsed)
    assert any("Keep" in row[2] for row in parsed), str(parsed)
    fits(page)


def test_projectpopquiz_4(page):
    open_quiz(page)
    page.evaluate("() => { PMQ_API.saveQuestionNote('q-one', 'alpha'); PMQ_API.saveQuestionNote('q-two', 'beta'); }")
    page.reload()
    page.wait_for_selector("#readyList li")
    notes = page.evaluate("() => PMQ_API.loadQuestionNotes()")
    assert notes.get("q-one") == "alpha" and notes.get("q-two") == "beta", str(notes)
    page.evaluate("() => PMQ_API.saveQuestionNote('q-one', '')")
    notes = page.evaluate("() => PMQ_API.loadQuestionNotes()")
    assert "q-one" not in notes or not notes.get("q-one"), str(notes)
    assert notes.get("q-two") == "beta", str(notes)
    fits(page)


def test_projectpopquiz_notes_in_export(page):
    """Typed question notes travel in the log export and come back on import."""
    open_quiz(page)
    page.evaluate("() => { PMQ_API.saveQuestionNote('q-one', 'alpha'); PMQ_API.saveQuestionNote('q-two', 'beta'); }")
    with page.expect_download() as got:
        page.evaluate("() => document.getElementById('exportLogBtn').click()")
    env = json.loads(Path(got.value.path()).read_text(encoding="utf-8"))
    assert env["data"]["notes"] == {"q-one": "alpha", "q-two": "beta"}, str(env["data"].get("notes"))
    page.evaluate("() => { localStorage.removeItem('pmquiz.notes'); PMQ_API.saveQuestionNote('q-two', 'newer'); }")
    env["data"]["notes"]["bad"] = 7
    page.set_input_files("#importLog", files=[{"name": "log.json", "mimeType": "application/json", "buffer": json.dumps(env).encode()}])
    page.wait_for_function("() => document.getElementById('logStatus').textContent.startsWith('Imported')")
    assert page.evaluate("() => PMQ_API.loadQuestionNotes()") == {"q-one": "alpha", "q-two": "newer"}, str(page.evaluate("() => PMQ_API.loadQuestionNotes()"))
    fits(page)


if __name__ == "__main__":
    run([
        ("test_projectpopquiz_baseline", test_projectpopquiz_baseline),
        ("test_projectpopquiz_2", test_projectpopquiz_2),
        ("test_projectpopquiz_3", test_projectpopquiz_3),
        ("test_projectpopquiz_4", test_projectpopquiz_4),
        ("test_projectpopquiz_notes_in_export", test_projectpopquiz_notes_in_export),
    ])

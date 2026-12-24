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
                self.assertEqual([c["href"]], [x["href"] for x in out["due"]["courses"]])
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
        self.wait(p, "document.querySelector('main').innerText.includes(%s)" % json.dumps(a["lessons"][1][1]))

    def test_finished_and_empty(self):
        p = self.library()
        self.assertEqual({"next": None, "due": {"total": 0, "courses": []}}, self.summary(p))
        a = self.kd[0]
        p.evaluate(SEED, [a, {"done": [i for i, _ in a["lessons"]]}])
        self.assertIsNone(self.summary(p)["next"])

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
        self.assertEqual([good["href"]], [x["href"] for x in out["due"]["courses"]])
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


if __name__ == "__main__":
    unittest.main()

"""Header controls stay in ONE row, in one order, each with a name, in every active built page at 390 and 360 px.

Owner rule: "Always keep all top-panel icons in one row with visual integrity, in every app" and "Top buttons (Home,
etc.) must be uniform across all apps". Chromium, file URLs, no network, mobile viewport (overlay scrollbars).

What counts as a header control: the Home link and every visible link, button or select in the bar that holds it,
except the title itself. Order: Home, then the page's own controls, then Help, then Look (rank 0, 1, 2, 3, left to right).
A page with no Help in its bar is allowed only if it is listed in NO_HELP below: those pages have no help content,
and a Help button without help would mislead. Remove a page from that list when it gains help."""
import json
import unittest

from builder.browser_harness import OfflineFiles, SITE
from builder.paths import OM

PAGES = [p for p in json.load(open(OM + "/registry.json", encoding="utf-8"))["pages"]
         if not p.get("archived") and p.get("form") != "remote" and not p.get("standalone_sha256")]
WIDTHS = (390, 360)
# Active pages whose bar has no Help control because the page has no help content to open (reported, not invented).
NO_HELP = {"sourcesifter-github-catalogue", "mellowmuffle-radio", "riffready-music-practice",
           "slysolve-puzzle-parlour", "castcrumbs-atlas", "trimtuck-tools"}

MEASURE = """()=>{
  const home = document.querySelector('#back-to-hub');
  if (!home) return {error: 'no #back-to-hub'};
  const bar = home.closest('header, .ph, .top, .strip, .topbar, .omni-bar, .omn-bar, .lfa-bar') || home.parentElement;
  const title = bar.querySelector('[data-omn-title], h1, .ttl, .brand, .title, strong#ttl');
  const shown = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = e => (e.getAttribute('aria-label') || e.getAttribute('title') || (e.querySelector('select') &&
    (e.querySelector('select').getAttribute('aria-label') || e.querySelector('select').title)) ||
    e.textContent || '').trim();
  const caption = e => { const a = getComputedStyle(e, '::after').content;
    const after = a && a !== 'none' && a !== 'normal' ? a.replace(/^["']|["']$/g, '') : '';
    return (after || e.textContent || '').trim(); };
  const rank = e => e.id === 'back-to-hub' ? 0 : /^look\\b/i.test(name(e)) || e.id === 'look' ? 3 :
    /^help$/i.test(name(e)) || e.getAttribute('href') === '#help' ? 2 : 1;
  const all = [...bar.querySelectorAll('a[href], button, select, [role=button]')].filter(e =>
    shown(e) && !(title && title.contains(e)) && !(e.closest('nav, [role=tablist], [role=tab]') !== bar &&
      bar.contains(e.closest('nav, [role=tablist], [role=tab]'))))
    .filter(e => !all_inner(e));
  function all_inner(e) { const p = e.parentElement && e.parentElement.closest('a[href], button, [role=button]');
    return p && bar.contains(p); }
  const items = all.map(e => { const r = e.getBoundingClientRect();
    return {id: e.id, tag: e.tagName.toLowerCase(), name: name(e), caption: caption(e), rank: rank(e),
      x: Math.round(r.left), right: Math.round(r.right), cy: Math.round(r.top + r.height / 2),
      w: Math.round(r.width), h: Math.round(r.height)}; });
  let lines = 0, over = false;
  if (title) {
    const tops = [], tb = title.getBoundingClientRect();
    const it = document.createTreeWalker(title, NodeFilter.SHOW_TEXT); let n;
    while ((n = it.nextNode())) {
      if (!n.nodeValue.trim() || (n.parentElement && n.parentElement.closest('.omn-desc'))) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) {
        if (q.width < 1) continue;
        if (!tops.some(t => Math.abs(t - q.top) < 3)) tops.push(q.top);
        if (q.right > tb.right + 1 || q.left < tb.left - 1) over = true;
      }
    }
    lines = tops.length;
  }
  return {items, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
    title: title ? {text: title.textContent.trim().replace(/\\s+/g, ' '), lines, over} : null};
}"""


class HeaderRow(OfflineFiles):
    def measure(self, page, width):
        ctx = self.browser.new_context(viewport={"width": width, "height": 780}, is_mobile=True, has_touch=True,
                                       offline=True)
        ctx.route("http**", lambda route: route.abort())
        tab = ctx.new_page()
        tab.set_default_timeout(6500)
        tab.goto((SITE / page["kind"] / page["slug"] / "index.html").as_uri())
        tab.wait_for_timeout(450)
        got = tab.evaluate(MEASURE)
        ctx.close()
        return got

    def problems(self, page, width):
        got = self.measure(page, width)
        if "error" in got:
            return [got["error"]]
        out, items = [], got["items"]
        if not items:
            return ["no header controls found"]
        row = {i["cy"] for i in items}
        if max(row) - min(row) > 6:
            out.append("controls are not in one row: " + ", ".join("%s@y%d" % (i["name"] or i["tag"], i["cy"]) for i in items))
        for i in items:
            if not i["name"]:
                out.append("control without an accessible name: %s#%s" % (i["tag"], i["id"]))
            if not i["caption"] and i["tag"] != "select":
                out.append("control without a visible label: %s" % i["name"])
            if i["x"] < 0 or i["right"] > got["innerW"]:
                out.append("control off screen: %s (%d..%d of %d)" % (i["name"], i["x"], i["right"], got["innerW"]))
        ranks = [i["rank"] for i in sorted(items, key=lambda i: (i["x"], i["cy"]))]
        if ranks != sorted(ranks):
            out.append("order is not Home, own controls, Help, Look: " + ", ".join(
                i["name"] for i in sorted(items, key=lambda i: i["x"])))
        if ranks and ranks[0] != 0:
            out.append("Home is not the first control")
        if not any(i["rank"] == 2 for i in items) and page["id"] not in NO_HELP:
            out.append("no Help control and the page is not in NO_HELP")
        if page["id"] in NO_HELP and any(i["rank"] == 2 for i in items):
            out.append("page is in NO_HELP but now has Help: remove it from the list")
        if not any(i["rank"] == 3 for i in items):
            out.append("no Look control")
        if got["scrollW"] > got["innerW"]:
            out.append("page scrolls sideways: %d > %d" % (got["scrollW"], got["innerW"]))
        t = got["title"]
        if t and (t["lines"] > 1 or t["over"]):
            out.append("title wraps or is clipped (%d lines, overflow %s): %r" % (t["lines"], t["over"], t["text"]))
        return out

    def test_every_active_page_keeps_one_row(self):
        bad = {}
        for width in WIDTHS:
            for page in PAGES:
                found = self.problems(page, width)
                if found:
                    bad["%d %s" % (width, page["slug"])] = found
        self.assertFalse(bad, "\n" + json.dumps(bad, indent=1))


if __name__ == "__main__":
    unittest.main()

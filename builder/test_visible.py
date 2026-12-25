"""Task 11: visible defects, checked on the built pages. Chromium, file URLs, no network, synthetic state."""
import unittest

from builder.browser_harness import OfflineFiles, SITE


class Visible(OfflineFiles):
    def page(self, route, width=390, fragment="", **options):
        ctx = self.browser.new_context(viewport={"width": width, "height": 720}, offline=True, **options)
        ctx.route("http**", lambda route: route.abort())
        page = ctx.new_page()
        page.set_default_timeout(6500)
        page.goto((SITE / route / "index.html").as_uri() + fragment)
        page.wait_for_timeout(400)
        return page

    def test_flexxfiles_footer_buttons_are_not_covered(self):
        page = self.page("apps/flexxfiles-workout-log")
        page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
        covered = page.evaluate("""()=>[...document.querySelectorAll('.omn-frame-kit button')].filter(b=>{
            const r=b.getBoundingClientRect(), t=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
            return !t || !b.contains(t)}).map(b=>b.textContent.trim())""")
        self.assertEqual(covered, [])

    def test_footer_hub_link_is_not_clipped(self):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 720}, offline=True)
        page = ctx.new_page()
        page.goto((SITE / "courses/diagramduel-systems-design/auctionacademy-classroom-game.html").as_uri())
        page.wait_for_selector(".omn-frame-kit #back-to-hub")
        look = page.evaluate("""()=>{const e=document.querySelector('#back-to-hub');
            return [e.scrollWidth<=e.clientWidth, getComputedStyle(e,'::after').content]}""")
        self.assertEqual(look, [True, "none"])

    def test_content_h1_keeps_its_case(self):
        for route in ("games/dicedigest-board-game-guides", "guides/rootroutine-planting-calendar",
                      "guides/towertinkerer-pc-workstation-guide"):
            page = self.page(route)
            shouted = page.evaluate("""()=>[...document.querySelectorAll('h1')].filter(h=>
                getComputedStyle(h).textTransform==='uppercase'&&!h.closest('[data-omn-title],.omn-bar,.omni-bar'))
                .map(h=>h.textContent.trim())""")
            self.assertEqual(shouted, [], route)

    def test_tickletodo_icons_have_no_box(self):
        page = self.page("apps/tickletodo-tasks")
        boxed = page.evaluate("""()=>[...document.querySelectorAll('svg.ic')].filter(e=>
            getComputedStyle(e).borderTopWidth!=='0px').length""")
        self.assertEqual(boxed, 0)

    def test_riffready_summary_is_a_list_item(self):
        page = self.page("apps/riffready-music-practice")
        shown = page.evaluate("[...document.querySelectorAll('summary')].map(s=>getComputedStyle(s).display)")
        self.assertTrue(shown)
        self.assertEqual(set(shown), {"list-item"})

    def test_forced_colors_lit_and_unlit_cells_differ(self):
        page = self.page("games/dicedigest-board-game-guides", fragment="#puzzles", forced_colors="active")
        look = page.evaluate("""()=>{const c=[...document.querySelectorAll('.cell')];
            if(c.length<2)return null;const lit=c[0], off=c[1];
            lit.setAttribute('aria-pressed','true');off.setAttribute('aria-pressed','false');
            const s=e=>{const k=getComputedStyle(e);return [k.backgroundColor,k.color,k.borderTopColor].join('|')};
            return [s(lit),s(off)]}""")
        self.assertIsNotNone(look, "no cells")
        self.assertNotEqual(look[0], look[1])


if __name__ == "__main__":
    unittest.main()

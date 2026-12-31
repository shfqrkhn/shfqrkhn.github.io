"""Phosphor theme + persistent status strip (hub qqz item 78). Built site, Chromium."""
import unittest

from builder.browser_harness import ORIGIN, OfflineFiles

LUM = """(sel)=>{const e=document.querySelector(sel); if(!e) return null;
 const cs=getComputedStyle(e);
 const rgb=s=>{const m=s.match(/\\d+/g); return m?m.slice(0,3).map(Number):[0,0,0]};
 const lum=c=>{const f=v=>{v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)}; return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])};
 let bg=cs.backgroundColor, el=e;
 while((bg==='rgba(0, 0, 0, 0)'||bg==='transparent')&&el.parentElement){el=el.parentElement; bg=getComputedStyle(el).backgroundColor}
 const l1=lum(rgb(cs.color)), l2=lum(rgb(bg));
 return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05)}"""


class HubTheme(OfflineFiles):
    def page(self, fragment="", width=390):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 844})
        page.goto(ORIGIN + "/" + fragment)
        return page

    def test_theme_toggle_persists_and_keeps_contrast(self):
        page = self.page("#settings")
        self.wait(page, "()=>!!document.getElementById('themeToggle')")
        page.click("#themeToggle")
        self.wait(page, "()=>document.documentElement.dataset.theme==='phosphor-green'")
        saved = page.evaluate("()=>localStorage.getItem('hub.theme.v1')")
        self.assertIn("phosphor-green", saved or "")
        ratio = page.evaluate(LUM, "#panel-settings")
        self.assertGreaterEqual(ratio, 7.0, ratio)
        page.reload()
        self.wait(page, "()=>document.documentElement.dataset.theme==='phosphor-green'")
        page.click("#themeToggle")
        self.wait(page, "()=>document.documentElement.dataset.theme==='phosphor-amber'")
        self.assertIn("amber", page.evaluate("()=>localStorage.getItem('hub.theme.v1')") or "")
        ratio = page.evaluate(LUM, "#panel-settings")
        self.assertGreaterEqual(ratio, 7.0, ratio)
        acc = page.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--acc').trim()")
        self.assertTrue(acc)

    def test_status_strip_on_every_panel(self):
        page = self.page()
        for fragment in ("", "#apps", "#city", "#settings"):
            with self.subTest(fragment=fragment):
                page.goto(ORIGIN + "/" + fragment)
                self.wait(page, "()=>{const s=document.getElementById('hubStatus'); return s && !s.hidden}")
                text = page.locator("#hubStatus").inner_text()
                self.assertIn("Backup", text)


if __name__ == "__main__":
    unittest.main()

"""iPhone and iPad have no install prompt: the hub shows Add to Home Screen steps instead. Built site, Chromium."""
from builder.browser_harness import ORIGIN, OfflineFiles

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"


class HubIosInstall(OfflineFiles):
    def page(self, ua=None, touch=0, standalone=False):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": 390, "height": 844})
        if ua:
            page.add_init_script(
                "for(const [k,v] of Object.entries({userAgent:%r,maxTouchPoints:%d,standalone:%s}))"
                "Object.defineProperty(Navigator.prototype,k,{configurable:true,get:()=>v})"
                % (ua, touch, "true" if standalone else "false"))
        page.goto(ORIGIN + "/#settings")
        page.reload()  # the tab is already on the hub, so a hash change alone would not run the override
        return page

    def test_iphone_and_ipad_show_the_steps_and_the_data_warning(self):
        for ua, touch in ((IPHONE, 5), (MAC, 5)):
            with self.subTest(ua=ua):
                page = self.page(ua, touch)
                self.assertTrue(page.locator("#omnIosInstall").is_visible())
                text = page.locator("#omnIosInstall").inner_text()
                for words in ("Share", "Add to Home Screen", "keeps its own data", "Back up all apps", "Restore backup"):
                    self.assertIn(words, text)
                self.assertTrue(page.locator("#install").is_visible())

    def test_the_install_button_opens_the_steps_and_stays(self):
        page = self.page(IPHONE, 5)
        page.locator('[data-omn-panel-target="today"]:visible').first.click()
        page.locator("#install").click()
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")
        self.assertEqual(page.evaluate("document.activeElement.id"), "omnIosInstallTitle")
        self.assertTrue(page.locator("#install").is_visible())

    def test_the_button_works_without_service_workers(self):
        page = self.page(IPHONE, 5)
        page.add_init_script("delete Navigator.prototype.serviceWorker")
        page.reload()
        page.locator('[data-omn-panel-target="today"]:visible').first.click()
        page.locator("#install").click()
        self.wait(page, "()=>!document.getElementById('panel-settings').hidden")


    def test_hidden_once_installed_and_elsewhere(self):
        for ua, touch, standalone in ((IPHONE, 5, True), (MAC, 0, False), (None, 0, False)):
            with self.subTest(ua=ua, standalone=standalone):
                page = self.page(ua, touch, standalone)
                self.assertFalse(page.locator("#omnIosInstall").is_visible())
                self.assertFalse(page.locator("#install").is_visible())

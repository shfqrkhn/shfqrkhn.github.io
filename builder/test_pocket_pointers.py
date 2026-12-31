"""Pocket Pointers: one Settings section for installing, keeping, moving and offline use. Built site, Chromium."""
import json
import unittest

from builder.browser_harness import ORIGIN, SITE, OfflineFiles

OLD_HUB = {"format": "omnevum-export", "exportedAt": "2026-11-01T00:00:00.000Z",
           "localStorage": {"pmquiz.save": "from-old-hub-file"}, "omittedSecrets": []}
OLD_VAULT = {"format": "omnevum-vault", "schemaVersion": 1, "exportedAt": "2026-11-01T00:00:00.000Z",
             "records": [], "meta": [], "localStorage": {"pmquiz.save": "from-old-vault-file"}}


class PocketPointers(OfflineFiles):
    def settings(self, width=320, hash_="#settings", init=None):
        page = self.tab(hub=True)
        page.set_viewport_size({"width": width, "height": 800})
        if init:
            page.add_init_script(init)
        page.goto(ORIGIN + "/" + hash_)
        page.reload()
        self.wait(page, "!!document.querySelector('#omnImportData') && !!window.omnevumRestorePreflight")
        return page

    def test_one_section_one_backup_one_restore_one_date(self):
        page = self.settings()
        self.assertEqual(page.locator("#panel-settings .omn-settings-block").count(), 1)
        self.assertEqual(page.locator("#omnPointers h3").text_content(), "Pocket Pointers")
        panel = page.locator("#panel-settings")
        self.assertEqual(panel.get_by_role("button", name="Back up all apps", exact=True).count(), 1)
        self.assertEqual(panel.get_by_role("button", name="Restore backup", exact=True).count(), 1)
        self.assertEqual(panel.get_by_role("button", name="Restore", exact=True).count(), 0)
        self.assertEqual(panel.inner_text().count("Last full export:"), 1)
        heads = page.locator("#omnPointers h4").all_inner_texts()
        for head in ("Install", "Keep", "Move", "Remind", "Limits", "Saved on this device"):
            self.assertIn(head, heads)
        text = panel.inner_text()
        for words in ("Your data lives only on this device", "keeps its own data", "can't alert you",
                      "official alert service", "Add to Home Screen"):
            self.assertIn(words, text)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"), 0)

    def test_each_pointer_sits_with_its_control_and_stays_short(self):
        page = self.settings()
        sections = page.locator("#omnPointers .omn-pointer")
        self.assertGreaterEqual(sections.count(), 4)
        expect = {"Install": "Install", "Keep": "Back up", "Move": "Restore", "Remind": "calendar",
                  "Offline": "saved", "Limits": "alert", "Saved on this device": "Back up"}
        for i in range(sections.count()):
            sec = sections.nth(i)
            head = sec.locator("h4").inner_text().strip()
            if head in expect:
                with self.subTest(head=head):
                    self.assertIn(expect[head], sec.inner_text())
        joined = " ".join(sections.all_inner_texts())
        for words in ("Add to Home Screen", "Back up", "Restore"):
            self.assertIn(words, joined)

    def test_pointers_address_opens_the_section_and_focuses_it(self):
        page = self.settings(hash_="#pointers")
        self.assertFalse(page.evaluate("document.getElementById('panel-settings').hidden"))
        self.wait(page, "document.activeElement.id === 'omnPointersTitle'")

    def test_both_kinds_of_old_backup_file_restore(self):
        for name, data in (("hub", OLD_HUB), ("vault", OLD_VAULT)):
            with self.subTest(name):
                page = self.settings()
                page.on("dialog", lambda d: d.accept())
                page.set_input_files("#omnImportFile", self.upload(data))
                self.wait(page, "localStorage.getItem('pmquiz.save') === 'from-old-%s-file'" % name)

    def test_a_date_kept_only_by_the_old_vault_button_is_shown(self):
        page = self.settings()
        page.evaluate("async () => { localStorage.removeItem('hub.lastexport.v1');"
                      " await OmnevumVault.setMeta({lastBackup: '2026-01-15T12:00:00.000Z'}); }")
        page.reload()
        self.wait(page, "(document.querySelector('#omnLastExport') || {textContent: ''}).textContent.includes('2026-01-15')")

    def test_share_is_offered_only_after_a_backup_and_never_by_itself(self):
        page = self.settings(init="window.__shares=0;navigator.share=()=>{window.__shares++;return Promise.resolve()};"
                                  "navigator.canShare=()=>true;")
        page.on("dialog", lambda d: d.accept())
        share = page.get_by_role("button", name="Share backup (not encrypted)")
        self.assertEqual(share.count(), 0)
        with page.expect_download():
            page.get_by_role("button", name="Back up all apps", exact=True).click()
        share.wait_for()
        self.assertEqual(page.evaluate("window.__shares"), 0)
        share.click()
        self.assertEqual(page.evaluate("window.__shares"), 1)

    def test_install_pointer_is_hidden_once_installed(self):
        page = self.settings(init="Object.defineProperty(Navigator.prototype,'standalone',{configurable:true,get:()=>true})")
        self.assertFalse(page.locator("#omnInstall").is_visible())

    def test_an_app_links_straight_to_the_section(self):
        page = self.tab()
        page.goto(ORIGIN + "/apps/musingmug-journal/")
        page.locator("[data-omnevum-about]").first.click()
        link = page.locator("#omnAbout a")
        self.assertEqual(link.inner_text(), "Pocket Pointers")
        self.assertEqual(page.evaluate("document.querySelector('#omnAbout a').href"), ORIGIN + "/#pointers")

    def test_a_downloaded_copy_gets_the_full_address(self):
        page = self.open("musingmug-journal")
        page.locator("[data-omnevum-about]").first.click()
        self.assertEqual(page.locator("#omnAbout a").get_attribute("href"),
                         "https://shfqrkhn.github.io/#pointers")
        self.assertIn("separate from the site", page.locator("#omnAbout").inner_text())


if __name__ == "__main__":
    unittest.main()

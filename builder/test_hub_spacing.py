"""The hub uses one spacing rhythm: equal gaps between sections, and content lined up with the header.

Chromium on the built hub, served from the harness origin, no network.
"""
import unittest

from builder.browser_harness import OfflineFiles

WIDTHS = (360, 390, 800, 1280)

MEASURE = """()=>{
  const shown = e => e && e.getBoundingClientRect().height > 0;
  const box = e => e.getBoundingClientRect();
  const show = id => { for (const p of document.querySelectorAll('.omn-panel')) p.hidden = p.id !== id; };
  show('panel-apps');
  const secs = [...document.querySelectorAll('#panel-apps details.sec')].filter(shown).map(box);
  // vertical gap above each section, from the lowest section that ends before it starts
  const gaps = secs.map(b => secs.filter(a => a.bottom <= b.top + 1).map(a => a.bottom))
    .map((ends, i) => ends.length ? Math.round(secs[i].top - Math.max(...ends)) : null).filter(g => g !== null);
  const head = box(document.querySelector('header.bar .top'));
  const filter = box(document.querySelector('#appFilter'));
  show('panel-settings');
  const title = box(document.querySelector('#omnVaultTitle'));
  const insets = [...document.querySelectorAll('#omnVault li, #omnVault button')].filter(shown)
    .slice(0, 2).map(e => Math.round(box(e).left - title.left));
  const blocks = [...document.querySelectorAll('#panel-settings .omn-settings-block')].filter(shown);
  const rules = blocks.slice(1).map(b => parseFloat(getComputedStyle(b).borderTopWidth));
  return {gaps, left: Math.round(filter.left - head.left), right: Math.round(head.right - filter.right), insets, rules};
}"""


class HubSpacing(OfflineFiles):
    def measure(self, width):
        tab = self.tab(hub=True)
        tab.set_viewport_size({"width": width, "height": 900})
        tab.wait_for_selector("#omnVault button", state="attached")
        got = tab.evaluate(MEASURE)
        tab.context.close()
        return got

    def test_sections_are_evenly_spaced(self):
        for width in WIDTHS:
            with self.subTest(width=width):
                gaps = self.measure(width)["gaps"]
                self.assertEqual(gaps, [8] * len(gaps))
                self.assertGreaterEqual(len(gaps), 1)  # four groups: three share the first row on wide screens, one sits below

    def test_content_lines_up_with_the_header(self):
        for width in WIDTHS[:3]:  # from 1000px the side menu takes the left edge
            with self.subTest(width=width):
                got = self.measure(width)
                self.assertEqual((got["left"], got["right"]), (0, 0))

    def test_vault_block_is_not_indented(self):
        got = self.measure(390)
        self.assertEqual(got["insets"], [0, 0])

    def test_settings_blocks_share_one_divider(self):
        rules = self.measure(390)["rules"]
        self.assertEqual(rules, [0] * len(rules))
        self.assertGreaterEqual(len(rules), 1)


if __name__ == "__main__":
    unittest.main()

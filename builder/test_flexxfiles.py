"""FlexxFiles live Bluetooth readings (Pulse Pelican and Gym Gossip), against a fake navigator.bluetooth.

The fake plays packets laid out as in the Bluetooth SIG GATT Specification Supplement (and, for one width, as FTMS 1.0 machines
send them). No real strap or machine is involved.
"""
import unittest

from playwright.sync_api import expect

from builder.test_week_timer_bill import Page

FAKE = """
(() => {
  const chars = {}, log = window.__bt = {requests: [], writes: 0, chars, connected: false, fail: null, has: []};
  const make = uuid => {
    const c = new EventTarget();
    c.startNotifications = async () => c;
    c.writeValue = c.writeValueWithResponse = c.writeValueWithoutResponse = async () => { log.writes++; };
    return c;
  };
  const device = new EventTarget();
  device.name = '<img src=x onerror=alert(1)>';
  device.gatt = {
    get connected() { return log.connected; },
    async connect() { log.connected = true; return {
      async getPrimaryService() { return {
        async getCharacteristic(uuid) {
          if (!log.has.includes(uuid)) throw new DOMException('none', 'NotFoundError');
          return chars[uuid] = make(uuid);
        }
      }; }
    }; },
    disconnect() { log.connected = false; device.dispatchEvent(new Event('gattserverdisconnected')); }
  };
  log.send = (uuid, bytes) => {
    const c = chars[uuid];
    c.value = new DataView(Uint8Array.from(bytes).buffer);
    c.dispatchEvent(new Event('characteristicvaluechanged'));
  };
  Object.defineProperty(navigator, 'bluetooth', {configurable: true, value: {
    async requestDevice(options) {
      log.requests.push(options);
      if (log.fail) throw new DOMException('x', log.fail);
      return device;
    }
  }});
})();
"""
NONE = "Object.defineProperty(navigator, 'bluetooth', {configurable: true, value: undefined});"


class Live(Page):
    PATTERN = "*-FlexxFiles-v*.html"
    INIT = FAKE

    def start(self):
        self.page.clock.install()
        self.page.goto(self.url)
        expect(self.page.locator("body.ready")).to_have_count(1)

    def connect(self, card, button, has):
        self.page.evaluate("h => __bt.has = h", has)
        self.page.locator(card + " summary").click()
        self.page.locator(card).get_by_role("button", name=button).click()

    def send(self, uuid, bytes_):
        self.page.evaluate("a => __bt.send(a[0], a[1])", [uuid, bytes_])

    def test_resume_restores_scroll_after_reload(self):
        self.page.evaluate("()=>{window.scrollTo(0, 1000000000); window.dispatchEvent(new Event('scroll'))}")
        self.page.clock.fast_forward(300)
        before = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(before, 100)
        saved = self.page.evaluate("()=>JSON.parse(localStorage.getItem('omn.resume.flexxfiles.v1')||'null')")
        self.assertIsNotNone(saved)
        self.assertEqual(saved["schemaVersion"], 1)
        self.assertAlmostEqual(saved["y"], before, delta=60)
        self.page.reload()
        self.page.clock.run_for(800)
        after = self.page.evaluate("()=>window.scrollY")
        self.assertGreater(after, 100)
        self.assertAlmostEqual(after, before, delta=60)

    def test_heart_rate_formats_contact_and_disconnect(self):
        card = self.page.locator("#pulse-card")
        expect(card).to_contain_text("Pulse Pelican")
        self.connect("#pulse-card", "Connect strap", [0x2A37])
        self.assertEqual(self.page.evaluate("__bt.requests"), [{"filters": [{"services": [0x180D]}]}])
        expect(card.locator("#hr-status")).to_contain_text("Connected to <img")
        self.assertEqual(self.page.locator("#pulse-card img").count(), 0)
        self.send(0x2A37, [0x00, 72])
        expect(card.locator("#hr-value")).to_have_text("72 bpm")
        expect(card.locator("summary")).to_contain_text("72 bpm")
        self.send(0x2A37, [0x01, 0x2C, 0x01])  # 16-bit value: 300
        expect(card.locator("#hr-value")).to_have_text("300 bpm")
        self.send(0x2A37, [0x04, 80])  # contact supported, not detected
        expect(card.locator("#hr-value")).to_have_text("--")
        expect(card.locator("#hr-note")).to_contain_text("skin contact")
        self.send(0x2A37, [0x06, 81])
        expect(card.locator("#hr-value")).to_have_text("81 bpm")
        self.send(0x2A37, [0x01, 5])  # cut short: ignored
        expect(card.locator("#hr-value")).to_have_text("81 bpm")
        self.page.clock.run_for(11000)
        expect(card.locator("#hr-value")).to_have_text("--")
        expect(card.locator("#hr-note")).to_contain_text("No new reading")
        self.assert_fits_phone("#live-card")
        card.get_by_role("button", name="Disconnect").click()
        expect(card.locator("#hr-status")).to_contain_text("Disconnected")
        expect(card.locator("#hr-value")).to_have_text("--")
        expect(card.get_by_role("button", name="Connect strap")).to_be_visible()

    def rows(self):
        return dict(self.page.eval_on_selector_all(
            "#gym-values dt", "ds => ds.map(d => [d.textContent, d.nextElementSibling.textContent])"))

    def test_bike_numbers_both_resistance_widths_and_split_packets(self):
        self.connect("#gym-card", "Connect machine", [0x2AD2])
        self.assertEqual(self.page.evaluate("__bt.requests"), [{"filters": [{"services": [0x1826]}]}])
        expect(self.page.locator("#gym-status")).to_contain_text("Connected")
        # speed 25.50, cadence 90, distance 1234 m, resistance 7 (2 bytes), power 185, heart 130, time 125 s
        flags = [0x74, 0x0A]
        self.send(0x2AD2, flags + [0xF6, 0x09, 180, 0, 0xD2, 0x04, 0, 7, 0, 185, 0, 130, 125, 0])
        want = {"Speed": "25.5 km/h", "Cadence": "90 rpm", "Distance": "1234 m", "Resistance": "7",
                "Power": "185 W", "Heart rate": "130 bpm", "Time": "2:05"}
        self.assertEqual(self.rows(), want)
        # the same with resistance in 1 byte, as the current supplement writes it
        self.send(0x2AD2, flags + [0xF6, 0x09, 180, 0, 0xD2, 0x04, 0, 9, 200, 0, 130, 125, 0])
        self.assertEqual(self.rows(), {**want, "Resistance": "9", "Power": "200 W"})
        # a follow-up packet without speed (More Data set) keeps the other numbers
        self.send(0x2AD2, [0x41, 0x00, 0xFB, 0xFF])
        self.assertEqual(self.rows()["Power"], "-5 W")
        self.assertEqual(self.rows()["Speed"], "25.5 km/h")
        self.send(0x2AD2, [0x41])  # too short: ignored
        self.assertEqual(self.rows()["Power"], "-5 W")
        self.assertEqual(self.page.evaluate("__bt.writes"), 0)
        self.assert_fits_phone("#live-card")

    def test_treadmill_rower_cross_trainer_and_climbers(self):
        self.connect("#gym-card", "Connect machine", [0x2ACD, 0x2ACE, 0x2ACF, 0x2AD0, 0x2AD1])
        expect(self.page.locator("#gym-status")).to_contain_text("Connected")
        self.send(0x2ACD, [0x08, 0x00, 0xE8, 0x03, 0xF1, 0xFF, 0, 0])  # 10.00 km/h, -1.5 %
        self.assertEqual(self.rows(), {"Speed": "10 km/h", "Incline": "-1.5 %"})
        self.send(0x2AD1, [0x08, 0x00, 56, 0x2C, 0x01, 110, 0])  # 28 spm, 300 strokes, 1:50 / 500 m
        self.assertEqual(self.rows()["Stroke rate"], "28 strokes/min")
        self.assertEqual(self.rows()["Strokes"], "300")
        self.assertEqual(self.rows()["Pace per 500 m"], "1:50")
        self.send(0x2ACE, [0x18, 0x00, 0x00, 0x58, 0x02, 0x3C, 0, 0x3A, 0, 0x7B, 0])  # 6 km/h, 60 steps/min, 12.3 strides
        self.assertEqual(self.rows()["Step rate"], "60 steps/min")
        self.assertEqual(self.rows()["Strides"], "12.3")
        self.send(0x2AD0, [0x02, 0x00, 4, 0, 70, 0])
        self.assertEqual(self.rows()["Floors"], "4")
        self.send(0x2ACF, [0x00, 0x00, 5, 0, 99, 0])
        self.assertEqual(self.rows()["Steps"], "99")
        self.page.locator("#gym-card").get_by_role("button", name="Disconnect").click()
        self.assertEqual(self.rows(), {})

    def test_cancel_and_missing_numbers_are_explained_and_nothing_is_saved(self):
        before = self.page.evaluate("JSON.stringify([db, {...localStorage}])")
        self.page.evaluate("__bt.fail = 'NotFoundError'")
        self.connect("#gym-card", "Connect machine", [])
        expect(self.page.locator("#gym-status")).to_contain_text("No device chosen")
        self.page.evaluate("__bt.fail = 'SecurityError'")
        self.page.locator("#gym-connect").click()
        expect(self.page.locator("#gym-status")).to_contain_text("blocked")
        self.page.evaluate("__bt.fail = null")
        self.page.locator("#gym-connect").click()
        expect(self.page.locator("#gym-status")).to_contain_text("sends no numbers")
        self.assertFalse(self.page.evaluate("__bt.connected"))
        expect(self.page.locator("#gym-connect")).to_be_enabled()
        self.assertEqual(self.page.evaluate("JSON.stringify([db, {...localStorage}])"), before)

    def test_card_shows_on_the_workout_view_only_and_during_a_workout(self):
        self.page.locator(".nav button[data-view=more]").click()
        expect(self.page.locator("#live-card")).to_be_hidden()
        self.page.locator(".nav button[data-view=train]").click()
        expect(self.page.locator("#live-card")).to_be_visible()
        self.connect("#pulse-card", "Connect strap", [0x2A37])
        self.page.get_by_role("button", name="Start workout").click()
        self.send(0x2A37, [0, 99])
        expect(self.page.locator("#hr-value")).to_have_text("99 bpm")


class NoBluetooth(Page):
    PATTERN = "*-FlexxFiles-v*.html"
    INIT = NONE

    def start(self):
        self.page.goto(self.url)
        expect(self.page.locator("body.ready")).to_have_count(1)

    def test_says_why_and_offers_no_button(self):
        for card in ("#pulse-card", "#gym-card"):
            self.page.locator(card + " summary").click()
            expect(self.page.locator(card)).to_contain_text("iPhone")
            expect(self.page.locator(card).get_by_role("button")).to_have_count(0)
        self.assert_fits_phone("#live-card")


if __name__ == "__main__":
    unittest.main()

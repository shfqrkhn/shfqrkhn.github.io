import sys
from pathlib import Path
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from p10_tools import run, poll


def test_chartchomp_baseline(page):
    import_csv = page.get_by_role("button", name="Import CSV", exact=True)
    visible = import_csv.filter(visible=True)
    if not visible.count():
        page.get_by_role("button", name="Menu", exact=True).first.click()
    visible.first.click()
    page.wait_for_selector("[data-drop=csv]")
    before = page.evaluate("JSON.stringify(localStorage)")
    workers = []
    page.on("worker", lambda worker: workers.append(worker))
    page.evaluate("""() => {
      const dt=new DataTransfer();
      dt.items.add(new File(['date,value\\n','2026-01-01,1\\n'.repeat(800000)],'big.csv'));
      document.querySelector('[data-drop=csv]').dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true}));
    }""")
    poll(page, "parseInt(document.querySelector('#csv-prog')?.textContent.split(':')[1]) > 10")
    page.locator("#csv-cancel").evaluate("b=>b.click()")
    page.get_by_text("Reading was cancelled.", exact=False).wait_for()
    assert before == page.evaluate("JSON.stringify(localStorage)")
    assert workers
    page.click("text=Paste CSV text instead")
    page.fill("#csv-paste", 'date,weight_kg,steps,note\n2026-01-01,80,8000,"two\nlines"\n2026-01-02,81,8300,ok\n')
    page.click("#csv-paste-go")
    page.check("#import-more input[type=checkbox]")
    page.fill("[aria-label='Unit for steps']", "steps")
    page.locator("button", has_text="Import").last.click()
    poll(page, "window.__tsImp?.n === 4")


def test_chartchomp_2(page):
    page.locator(".ts-rb", has_text="ALL").first.click()
    page.check("#cc-trend")
    assert "per week" in page.inner_text("#cc-trend-out")
    page.check("#cc-log")
    page.select_option("#cc-y2", "weight")
    for style in ("bars", "step"):
        page.select_option("#cc-style", style)
        page.wait_for_timeout(350)
        if page.is_hidden("#cc-svg"):
            page.locator("button", has_text="Menu").first.click()
        with page.expect_download() as download:
            page.click("#cc-svg")
        svg = ET.parse(download.value.path())
        assert svg.findall(f".//*[@data-style='{style}']")
        assert svg.findall(".//*[@data-axis='y2']")
        ns = "{http://www.w3.org/2000/svg}"
        for axis in ("y", "x"):
            ticks = [(float(t.get("data-v")), float(t.get("x" if axis == "x" else "y")), t.text)
                     for t in svg.iter(ns + "text") if t.get("data-tick") == axis]
            assert len(ticks) >= 2 and all(label for _, _, label in ticks), (axis, ticks)
            ticks.sort()
            positions = [pos for _, pos, _ in ticks]
            # canvas ticks: value order must match screen order (y grows downward)
            assert positions == sorted(positions, reverse=(axis == "y")), (axis, ticks)
        assert svg.findall(".//" + ns + "line"), "grid lines"
        if style == "bars":
            assert page.locator("#cc-style").is_visible()


def test_chartchomp_3(page):
    assert page.evaluate("""async () => {
      window.Worker=class { constructor(){throw new Error('blocked')} };
      const rows='date,value\\n'+'2026-01-01,1\\n'.repeat(170000);
      return new Promise((resolve,reject)=>__ccParse(new File([rows],'test.csv'),()=>{}, {},reject,
          r=>resolve(r.data.length===170000)));
    }""")


if __name__ == "__main__":
    run("trimtuck-tools/chartchomp", test_chartchomp_baseline, test_chartchomp_2, test_chartchomp_3)


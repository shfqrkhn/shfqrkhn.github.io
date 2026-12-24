"""Lock a file with a passphrase and open it again. Runs on the source page as the build would ship it."""
import pathlib, sys, tempfile
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from _serve import expanded_copy  # noqa: E402

page_path = pathlib.Path(expanded_copy(str(next((pathlib.Path(__file__).resolve().parents[3] / "sources/apps").glob("*-TrimTuck-v*.html")))))
tmp = pathlib.Path(tempfile.mkdtemp())
res, errors = [], []


def check(name, cond, info=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else " :: " + str(info)[:400]))


def saved(pg, name):
    with pg.expect_download() as d:
        pg.locator("#results a", has_text=name).first.click()
    out = tmp / d.value.suggested_filename
    d.value.save_as(out)
    return d.value.suggested_filename, out.read_bytes()


original = b"meet at noon\n" * 50 + bytes(range(256))
src = tmp / "plans.txt"; src.write_bytes(original)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 320, "height": 720}, accept_downloads=True)
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.set_default_timeout(20000)
    pg.goto(page_path.as_uri() + "#tool/lock-file")
    check("direct link opens the Lock tab", pg.locator("#panel-lock").is_visible())
    check("no sideways scroll at 320", not pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    pg.locator("#lockFile").set_input_files(str(src))
    pg.locator("#lockPass").fill("short"); pg.locator("#lockPass2").fill("short")
    pg.locator("#lockGo").click()
    expect(pg.locator("#lockMsg")).to_contain_text("at least 8")
    pg.locator("#lockPass").fill("correct horse"); pg.locator("#lockPass2").fill("correct hose")
    pg.locator("#lockGo").click()
    expect(pg.locator("#lockMsg")).to_contain_text("do not match")
    pg.locator("#lockPass2").fill("correct horse")
    pg.locator("#lockGo").click()
    expect(pg.locator("#lockMsg")).to_contain_text("Locked")
    check("passphrase fields are cleared", pg.locator("#lockPass").input_value() == "" and pg.locator("#lockPass2").input_value() == "")
    name, locked = saved(pg, "plans.txt.locked")
    check("saved as .locked", name == "plans.txt.locked", name)
    check("contents and name are not readable", b"meet at noon" not in locked and b"plans" not in locked)

    lp = tmp / "in.locked"; lp.write_bytes(locked)
    pg.locator("#unlockFile").set_input_files(str(lp))
    pg.locator("#unlockPass").fill("wrong horse")
    pg.locator("#unlockGo").click()
    expect(pg.locator("#unlockMsg")).to_contain_text("Wrong passphrase")
    pg.locator("#unlockPass").fill("correct horse")
    pg.locator("#unlockGo").click()
    expect(pg.locator("#unlockMsg")).to_contain_text("Opened plans.txt")
    name, opened = saved(pg, "plans.txt")
    for i in range(pg.locator("#results a").count()):
        with pg.expect_download() as d:
            pg.locator("#results a").nth(i).click()
        if d.value.suggested_filename == "plans.txt":
            out = tmp / "opened.bin"; d.value.save_as(out); name, opened = "plans.txt", out.read_bytes()
    check("opening gives back the same bytes and name", name == "plans.txt" and opened == original, name)

    lp.write_bytes(locked[:-1] + bytes([locked[-1] ^ 1]))
    pg.locator("#unlockFile").set_input_files(str(lp))
    pg.locator("#unlockPass").fill("correct horse")
    pg.locator("#unlockGo").click()
    expect(pg.locator("#unlockMsg")).to_contain_text("damaged")
    other = tmp / "other.bin"; other.write_bytes(b"not a locked file at all, just bytes")
    pg.locator("#unlockFile").set_input_files(str(other))
    pg.locator("#unlockPass").fill("correct horse")
    pg.locator("#unlockGo").click()
    expect(pg.locator("#unlockMsg")).to_contain_text("not a locked file")
    b.close()

check("no page errors", not errors, errors)
print(f"{sum(res)}/{len(res)} checks passed")
sys.exit(0 if all(res) else 1)

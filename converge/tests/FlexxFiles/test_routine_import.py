"""Exercise FlexxFiles imports and routines with synthetic records and the real CSP."""
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _serve import expanded_copy  # noqa: E402

SOURCE = Path(expanded_copy(sorted((Path(__file__).resolve().parents[3] / "sources/apps").glob("*FlexxFiles-v*.html"))[-1]))  # vendor markers expanded, real CSP kept
STRONG = ('Date,Workout Name,Exercise Name,Set Order,Weight,Reps,Notes,RPE\r\n'
          '2025-09-05 12:00:00,Push,Bench Press,1,45,8,"pause, ""slow""\nreturn",7.5\r\n')
HEVY = ('title,start_time,end_time,description,exercise_title,superset_id,exercise_notes,'
        'set_index,set_type,weight_kg,reps,distance_km,duration_seconds,rpe\n'
        'Leg day,"7 Sep 2025, 08:00","7 Sep 2025, 08:45",,Squat,,<b>depth</b>,0,normal,55,6,,,8\n')


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 320, "height": 720})
        page.set_default_timeout(4500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(SOURCE.as_uri() + "#data")
        page.wait_for_selector("body.ready")
        js = page.evaluate
        for malformed in [STRONG, HEVY.replace("7 Sep", "31 Sep"),
                          HEVY.replace(",,,8", ",,,15"), HEVY.replace("55,6", "55,-6"),
                          HEVY.replace("55,6", '55,"6'), HEVY.replace("Squat", "")]:
            assert js("s=>{try{parseLiftCsv(s);return false}catch{return true}}", malformed)
        assert js("s=>parseLiftCsv(s)[0].sets[0].unit", STRONG.replace("Weight", "Weight (lbs)")) == "lb"
        assert js("s=>parseLiftCsv(s)[0].sets[0].weight",
                  STRONG.replace("Weight", "Weight (kg)").replace(",", ";").replace("45;", "45,5;")) == 45.5
        assert js("s=>parseLiftCsv(s,'lb')[0].sets[0].note", STRONG) == 'pause, "slow"\nreturn'
        two = HEVY + 'Leg day,"7 Sep 2025, 08:00","7 Sep 2025, 08:45",,Lunge,,,1,normal,20,-3,,,\n'
        assert js("s=>{const r=parseLiftCsv(s);return [r.length,r[0].sets.length,r.skipped]}", two) == [1, 1, ["Row 3: invalid reps"]]
        print("PASS CSV validation, units, quoted fields and dates; a bad row is skipped with its reason")

        def upload(text):
            page.locator("#lift-csv").set_input_files(
                {"name": "fixture.csv", "mimeType": "text/csv", "buffer": text.encode()})

        for i, text in enumerate([STRONG, HEVY]):
            js("navTo('data')")
            page.select_option("#csv-unit", "lb")
            upload(text)
            page.wait_for_selector("#modal.show")
            if page.is_visible('[data-action="lift-map-go"]'):  # unknown exercise names are matched first
                page.click('[data-action="lift-map-go"]')
                page.wait_for_selector('[data-action="confirm-yes"]')
            assert js("(db.liftHistory||[]).length") == i
            page.click('[data-action="confirm-yes"]')
            page.wait_for_selector("#view-log:visible")
            assert js("db.liftHistory.length") == i + 1
            assert js("db.sessions.length") == 0
        assert js("db.recovery.preImport.data.liftHistory.length") == 1
        js("navTo('data')")
        upload(HEVY)
        expect(page.locator("#toast")).to_contain_text("No new or changed workouts")
        assert js("db.liftHistory.length") == 2
        page.goto(SOURCE.as_uri() + "#log/2025-09-07")
        page.reload()
        page.wait_for_selector("body.ready")
        expect(page.locator("#view-log")).to_contain_text("Leg day")
        expect(page.locator("#view-log")).not_to_contain_text("Push")
        page.locator("#view-log .log-item summary").first.click()
        expect(page.locator("#view-log")).to_contain_text("<b>depth</b>")
        assert not page.locator("#view-log .log-item b").count()
        page.click('[href="#log/2025-09-05"]')
        expect(page.locator("#view-log")).to_contain_text("Push")
        page.go_back()
        expect(page.locator("#view-log")).to_contain_text("Leg day")
        print("PASS preview, duplicate detection, calendar history, escaped text and rollback data")

        js("navTo('train')")
        page.click('[data-action="choose-workout"][data-id="B"]')
        page.click('[data-action="add-set"]')
        page.wait_for_selector("#set-note", state="attached")
        page.locator("summary", has_text="Set notes and effort").click()
        page.fill("#set-note", "=test")
        page.select_option("#set-rpe", "8.5")
        js("flushDraftSave()")
        page.reload()
        page.wait_for_selector("body.ready")
        expect(page.locator("#set-note")).to_have_value("=test")
        expect(page.locator("#set-rpe")).to_have_value("8.5")
        page.locator("summary", has_text="Save as a routine").click()
        page.fill("#routine-name", "Morning B")
        page.click('[data-action="save-routine"]')
        expect(page.locator("#toast")).to_contain_text("Routine saved")
        assert js("db.prefs.routines[0].lifts[0].count") == 3
        js("commitChange(c=>{c.draft=null})")
        page.locator("summary", has_text="Morning B").click()
        page.click('[data-action="run-routine"]')
        page.wait_for_selector(".current-card")
        assert js("db.draft.workout==='B'&&db.draft.exercises[0].sets.length===3")
        assert js("db.draft.exercises[0].sets.every(z=>!z.done&&!z.note&&z.rpe==null)")
        assert js("validateDB(stripUnknown(portableData(db)))")
        assert js("stripUnknown(portableData(db)).prefs.routines.length===1")
        assert js("stripUnknown(portableData(db)).liftHistory.length===2")
        assert js("()=>{const x=clone(db);x.draft.exercises[0].sets[0].rpe=12;return !validateDB(x)}")
        assert not errors, errors
        print("PASS custom routines, set metadata, backup validation and no page errors")
        browser.close()


if __name__ == "__main__":
    run()


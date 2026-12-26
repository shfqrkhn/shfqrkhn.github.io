"""ElementalEon P06-P09 built-page E2E, offline SW, storage recovery, and budget smoke test.
Run from repo root after `python builder/build.py`:
    python -B converge/tests/ElementalEon/smoke_elementaleon.py
"""
import functools
import gzip
import http.server
import json
import os
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parents[3]
SITE = REPO / "site"
MODE_REL = "games/dicedigest-board-game-guides/elementaleon/"
MODE_HTML = SITE / "games" / "dicedigest-board-game-guides" / "elementaleon" / "index.html"
HOST_REL = "games/dicedigest-board-game-guides/"


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def start_server():
    handler = functools.partial(QuietHandler, directory=str(SITE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def play_reference_thermal(page):
    page.evaluate("() => window.__elementalEonTest.loadReference()")
    ops = [
        ("move", 14, None), ("move", 26, None),
        ("place", 27, {"fixture": "steamConverter", "orientation": "E"}),
        ("move", 27, None),
        ("place", 28, {"fixture": "pressureRotor", "orientation": "E"}),
        ("step", None, None), ("step", None, None), ("step", None, None),
        ("step", None, None), ("step", None, None),
    ]
    for op, target, arg in ops:
        page.evaluate("([o,t,a]) => window.__elementalEonTest.dispatch(o, t, a)", [op, target, arg])


def play_reference_wind(page):
    page.evaluate("() => window.__elementalEonTest.loadReference()")
    ops = [
        ("move", 25, None), ("move", 37, None), ("move", 38, None),
        ("move", 39, None), ("move", 40, None),
        ("place", 41, {"fixture": "pressureRotor", "orientation": "N"}),
        ("step", None, None), ("step", None, None), ("step", None, None), ("step", None, None),
    ]
    for op, target, arg in ops:
        page.evaluate("([o,t,a]) => window.__elementalEonTest.dispatch(o, t, a)", [op, target, arg])


def main():
    assert MODE_HTML.is_file(), f"Built mode page missing: {MODE_HTML}"
    raw_bytes = MODE_HTML.read_bytes()
    gz_bytes = gzip.compress(raw_bytes, compresslevel=9)
    metrics = {
        "rawBytes": len(raw_bytes),
        "gzipBytes": len(gz_bytes),
        "payloadBudgetOk": len(gz_bytes) <= 256000,
        "targets": [],
    }
    assert metrics["payloadBudgetOk"], f"Compressed payload {len(gz_bytes)} > 256000 B"

    srv, base = start_server()
    try:
        with sync_playwright() as p:
            # 1. Full mobile portrait (360x640) journey + SW offline + IndexedDB + cold restore + DiceDigest nav
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 360, "height": 640}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            ext_reqs, page_errs = [], []
            page.on("request", lambda r: ext_reqs.append(r.url) if not r.url.startswith((base, "data:", "blob:", "about:")) else None)
            page.on("pageerror", lambda e: page_errs.append(str(e)))

            # Navigate from DiceDigest host -> ElementalEon -> back to DiceDigest -> ElementalEon
            page.goto(base + HOST_REL, wait_until="load")
            page.wait_for_selector("#root > *")
            ee_link = page.locator('a[href="./elementaleon/"]').first
            assert ee_link.count() == 1, "DiceDigest missing link to ./elementaleon/"
            ee_link.click()
            page.wait_for_selector("#board button.ee-cell")
            back_href = page.locator("#back-to-hub").get_attribute("href")
            assert back_href == "../", f"Expected Back to DiceDigest href '../', got {back_href}"

            # Seed sentinel key for SlySolve isolation check
            page.evaluate("""() => {
                localStorage.setItem('omn.games.slysolve-puzzle-parlour.v1', '{"sentinel":"keep"}');
                localStorage.setItem('hub.prefs.v1', '{"schemaVersion":1,"look":"paper"}');
            }""")

            # Wait for initial admitted seed 0 world
            page.wait_for_function("() => !!window.__elementalEonTest.getState()")
            assert page.locator("#board button.ee-cell").count() == 144

            # Zoom 44px target check
            page.click("#btnZoom")
            z_box = page.evaluate("() => { const r = document.querySelector('#board button.ee-cell').getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height)}; }")
            assert z_box["w"] >= 44 and z_box["h"] >= 44, f"Zoom cell too small: {z_box}"
            page.click("#btnZoom")

            # Presentation toggles (Eco, Sound, FS, Reduced Motion, LO reflection) must NOT mutate canonical hash
            h_before = page.evaluate("() => window.__elementalEonTest.getHash()")
            page.click("#btnEco")
            page.click("#btnSound")
            page.click("#btnFS")
            page.emulate_media(reduced_motion="reduce")
            page.click("#panelReflect summary")
            h_after = page.evaluate("() => window.__elementalEonTest.getHash()")
            assert h_before == h_after, "Presentation toggle mutated canonical hash"
            page.click("#btnEco")
            page.emulate_media(reduced_motion="no-preference")

            # Keyboard roving focus + Step + input latency measurement (20 steps)
            latencies = []
            for _ in range(10):
                t0 = time.perf_counter()
                page.click("#btnStep")
                latencies.append((time.perf_counter() - t0) * 1000.0)
            latencies.sort()
            p95_ms = round(latencies[int(0.95 * (len(latencies) - 1))], 2)

            # P07: Reload persistence + portable RunEnvelope export + corrupt rejection + cold restore
            h_saved = page.evaluate("() => window.__elementalEonTest.getHash()")
            env_json = page.evaluate("() => window.__elementalEonTest.exportEnvelope()")
            env_gz = len(gzip.compress(env_json.encode("utf-8"), compresslevel=9))
            assert len(env_json.encode("utf-8")) <= 262144 and env_gz <= 65536

            # Corrupt import must reject and preserve current state
            bad_imp = page.evaluate("() => window.__elementalEonTest.importEnvelope('{\"format\":\"elementaleon-run\",\"schemaVersion\":99}')")
            assert not bad_imp["ok"], "Corrupt envelope was accepted"
            assert page.evaluate("() => window.__elementalEonTest.getHash()") == h_saved

            # Reload same context -> resumes from IndexedDB checkpoint
            page.evaluate("() => window.__elementalEonTest.flushSave()")
            page.reload(wait_until="load")
            page.wait_for_function("() => window.__elementalEonTest.getState()?.lastSequence === 10")
            assert page.evaluate("() => window.__elementalEonTest.getHash()") == h_saved

            # Review Pass 2 regressions:
            # (a) Valid ARIA hierarchy on tablist and 12x12 grid
            aria_ok = page.evaluate("""() => {
                const tl = document.querySelector('[role="tablist"]');
                const tlKids = tl ? Array.from(tl.children) : [];
                const onlyTabs = tlKids.length === 2 && tlKids.every(el => el.getAttribute('role') === 'tab' && !el.hasAttribute('aria-pressed'));
                const rows = document.querySelectorAll('#board [role="row"]');
                const cells = document.querySelectorAll('#board [role="row"] [role="gridcell"]');
                return { onlyTabs, rows: rows.length, cells: cells.length };
            }""")
            assert aria_ok == {"onlyTabs": True, "rows": 12, "cells": 144}, f"Invalid ARIA hierarchy: {aria_ok}"

            # (b) Look toggle actually switches data-look (not double-bound no-op)
            look_before = page.evaluate("() => document.documentElement.getAttribute('data-look')")
            page.click("#look")
            look_after = page.evaluate("() => document.documentElement.getAttribute('data-look')")
            assert look_before != look_after, f"Look toggle did not change data-look ({look_before})"
            # Visual active tab state differs from inactive tab
            tab_bgs = page.evaluate("() => [getComputedStyle(document.getElementById('tabIndividual')).backgroundColor, getComputedStyle(document.getElementById('tabSettlement')).backgroundColor]")
            assert tab_bgs[0] != tab_bgs[1], f"Active tab has no visual distinction: {tab_bgs}"
            page.click("#look")

            # (c) Single-char shortcuts scoped strictly to #board focus (WCAG 2.1.4) + focus preserved across STEP
            page.locator("#tabIndividual").focus()
            seq_before_outside = page.evaluate("() => window.__elementalEonTest.getState().lastSequence")
            page.keyboard.press("s")
            assert page.evaluate("() => window.__elementalEonTest.getState().lastSequence") == seq_before_outside, "Shortcut fired outside #board"
            page.locator('#board button[tabindex="0"]').focus()
            idx_start = page.evaluate("() => document.activeElement?.dataset?.idx")
            page.keyboard.press("ArrowRight")
            idx_arrow = page.evaluate("() => document.activeElement?.dataset?.idx")
            assert idx_arrow != idx_start, "ArrowRight did not move focus"
            page.keyboard.press("s")
            idx_after_step = page.evaluate("() => document.activeElement?.dataset?.idx")
            assert idx_after_step == idx_arrow, f"Focus lost after STEP: {idx_after_step} != {idx_arrow}"

            # (d) Corrupting IndexedDB 'current' falls back to valid 'previous' on reload AND next save keeps valid 'previous'
            page.evaluate("() => window.__elementalEonTest.flushSave()")
            page.evaluate("""async () => {
                const db = await new Promise((res, rej) => {
                    const r = indexedDB.open('ElementalEonDB', 1);
                    r.onsuccess = () => res(r.result);
                    r.onerror = () => rej(r.error);
                });
                await new Promise((res, rej) => {
                    const tx = db.transaction('checkpoints', 'readwrite');
                    tx.objectStore('checkpoints').put({ slot: 'current', rev: 99, payload: { state: { corrupt: true }, initialState: {}, hash: 'bad' } });
                    tx.oncomplete = () => { db.close(); res(); };
                    tx.onerror = () => { db.close(); rej(tx.error); };
                });
            }""")
            page.reload(wait_until="load")
            page.wait_for_function("() => window.__elementalEonTest.getState()?.lastSequence === 10")
            assert page.evaluate("() => window.__elementalEonTest.getHash()") == h_saved, "Did not recover valid 'previous' checkpoint"
            page.evaluate("() => window.__elementalEonTest.flushSave()")
            page.click("#btnStep")
            page.evaluate("() => window.__elementalEonTest.flushSave()")
            prev_valid = page.evaluate("""async () => {
                const db = await new Promise((res, rej) => {
                    const r = indexedDB.open('ElementalEonDB', 1);
                    r.onsuccess = () => res(r.result);
                    r.onerror = () => rej(r.error);
                });
                return await new Promise((res, rej) => {
                    const tx = db.transaction('checkpoints', 'readonly');
                    const g = tx.objectStore('checkpoints').get('previous');
                    g.onsuccess = () => { db.close(); res(g.result?.payload?.hash || ''); };
                    g.onerror = () => { db.close(); rej(g.error); };
                });
            }""")
            assert prev_valid == h_saved, f"Corrupt current overwrote previous slot: {prev_valid}"
            # Also verify missing 'current' slot recovers cleanly from 'previous' with no stale lockout + opaque border rock
            assert page.evaluate("() => getComputedStyle(document.querySelector('.ee-cell.t-border')).opacity") == "1"
            page.evaluate("""async () => {
                const db = await new Promise((res, rej) => {
                    const r = indexedDB.open('ElementalEonDB', 1);
                    r.onsuccess = () => res(r.result);
                    r.onerror = () => rej(r.error);
                });
                await new Promise((res, rej) => {
                    const tx = db.transaction('checkpoints', 'readwrite');
                    tx.objectStore('checkpoints').delete('current');
                    tx.oncomplete = () => { db.close(); res(); };
                    tx.onerror = () => { db.close(); rej(tx.error); };
                });
            }""")
            page.reload(wait_until="load")
            page.wait_for_function("() => window.__elementalEonTest.getState()?.lastSequence === 10")
            page.evaluate("() => window.__elementalEonTest.flushSave()")
            assert page.evaluate("() => document.getElementById('storageWarn').hidden") is True, "Missing-current recovery falsely tripped stale warning"

            # (e) Explicit prefix branch creates a shorter replayed run from initialState
            page.on("dialog", lambda d: d.accept())
            page.locator("#panelWorld > summary").click()
            h_orig = page.evaluate("() => window.__elementalEonTest.getHash()")
            page.fill("#branchPrefix", "4")
            page.click("#btnBranch")
            page.wait_for_function("() => window.__elementalEonTest.getState()?.lastSequence === 4")
            assert page.evaluate("() => window.__elementalEonTest.getCommandLog().length") == 4

            # The pre-branch run survives further actions and can be restored
            page.click("#btnStep")
            page.wait_for_selector("#btnRestoreKept:not([hidden])", timeout=4000)
            page.click("#btnRestoreKept")
            deadline = time.monotonic() + 30  # wait_for_function does not await a promise
            while page.evaluate("() => window.__elementalEonTest.getHash()") != h_orig:
                assert time.monotonic() < deadline, 'the pre-branch run was not restored'
                page.wait_for_timeout(50)

            # Save-safety, focus and prompt regressions, each in a fresh context
            sctx = b.new_context(viewport={"width": 1280, "height": 800})
            sp = sctx.new_page()
            asked = []
            sp_dismiss = lambda d: (asked.append(d.message), d.dismiss())
            sp.on("dialog", sp_dismiss)
            sp.goto(base + MODE_REL, wait_until="load")
            sp.wait_for_function("() => !!window.__elementalEonTest.getState()")
            assert sp.locator(".ee-lo-card").count() == 0, "Reflection prompts shown before any completed run"
            sp.click("#btnStep")
            h_one = sp.evaluate("() => window.__elementalEonTest.getHash()")
            sp.click("#panelWorld > summary")
            sp.click("#btnNewSeed")
            time.sleep(0.5)
            assert len(asked) == 1 and sp.evaluate("() => window.__elementalEonTest.getHash()") == h_one, "Run replaced without confirmation"

            sp.locator("#btnEco").focus()
            cell = sp.locator('#board button[tabindex="0"]')
            style = "e => getComputedStyle(e).outlineColor + getComputedStyle(e).outlineOffset"
            unfocused = cell.evaluate(style)
            for _ in range(12):
                sp.keyboard.press("Tab")
                if sp.evaluate("() => !!document.activeElement.closest('#board')"):
                    break
            assert cell.evaluate(style) != unfocused, "Focused selected cell looks identical to unfocused"
            assert cell.evaluate("e => e.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft', altKey: true, bubbles: true, cancelable: true}))"), "Alt+Left swallowed"

            # Every replaced run stays reachable: A (1 action), B (2), C (3)
            sp.remove_listener("dialog", sp_dismiss)
            sp.on("dialog", lambda d: d.accept())
            for steps in (1, 2):
                sp.click("#btnNewSeed")
                sp.wait_for_function("() => window.__elementalEonTest.getState().lastSequence === 0")
                for _ in range(steps + 1):
                    sp.click("#btnStep")
            seen = set()
            for _ in range(3):
                before = sp.evaluate("() => window.__elementalEonTest.getHash()")
                sp.click("#btnRestoreKept")
                deadline = time.monotonic() + 30  # wait_for_function does not await a promise
                while sp.evaluate("() => window.__elementalEonTest.getHash()") == before:
                    assert time.monotonic() < deadline, 'restore did not change the run'
                    sp.wait_for_timeout(50)
                sp.evaluate("() => window.__elementalEonTest.flushSave()")
                sp.wait_for_selector("#btnRestoreKept:not([hidden])")
                seen.add(sp.evaluate("() => window.__elementalEonTest.getState().lastSequence"))
            assert seen == {1, 2, 3}, f"Some replaced runs are unreachable: {seen}"

            sp.evaluate("() => window.__elementalEonTest.flushSave()")
            # Leave the game first: a running game saves again and would overwrite the edit below.
            sp.goto(base + "not-the-game")
            sp.evaluate("""async () => {
                const db = await new Promise(res => { const r = indexedDB.open('ElementalEonDB', 1); r.onsuccess = () => res(r.result); });
                await new Promise(res => {
                    const tx = db.transaction('checkpoints', 'readwrite');
                    const st = tx.objectStore('checkpoints');
                    for (const slot of ['current', 'previous']) {
                        const g = st.get(slot);
                        g.onsuccess = () => {
                            const rec = g.result;
                            if (!rec) return;
                            rec.payload.state.descriptor.ruleVersion = '9.9.9';
                            st.put(rec);
                        };
                    }
                    tx.oncomplete = () => { db.close(); res(); };
                });
            }""")
            sp.goto(base + MODE_REL, wait_until="load")
            sp.wait_for_function("() => !!window.__elementalEonTest.getState()")
            sp.wait_for_function("() => document.getElementById('msg').textContent.includes('set aside')", timeout=4000)
            sp.click("#btnStep")
            sp.click("#btnStep")
            sp.evaluate("() => window.__elementalEonTest.flushSave()")
            held = sp.evaluate("""async () => {
                const db = await new Promise(res => { const r = indexedDB.open('ElementalEonDB', 1); r.onsuccess = () => res(r.result); });
                return await new Promise(res => {
                    const g = db.transaction('checkpoints').objectStore('checkpoints').getAll();
                    g.onsuccess = () => { db.close(); res(g.result.filter(r => r.slot.startsWith('hold-') && r.payload.state.descriptor.ruleVersion === '9.9.9').length); };
                });
            }""")
            assert held >= 1, "Unreadable save was destroyed"

            sp.evaluate("() => window.__elementalEonTest.loadReference()")
            for op, target, arg in [("move", 25, None), ("move", 37, None), ("move", 38, None), ("move", 39, None), ("move", 40, None),
                                    ("place", 41, {"fixture": "pressureRotor", "orientation": "N"})] + [("step", None, None)] * 4:
                sp.evaluate("([o,t,a]) => window.__elementalEonTest.dispatch(o, t, a)", [op, target, arg])
            assert sp.locator(".ee-lo-card").count() == 2, "Expected exactly two post-run prompts"
            sctx.close()

            # Cold restore in brand-new empty browser context
            ctx2 = b.new_context(viewport={"width": 360, "height": 640})
            pg2 = ctx2.new_page()
            pg2.goto(base + MODE_REL, wait_until="load")
            pg2.wait_for_function("() => !!window.__elementalEonTest.getState()")
            imp_ok = pg2.evaluate("raw => window.__elementalEonTest.importEnvelope(raw)", env_json)
            assert imp_ok["ok"], f"Cold restore failed: {imp_ok}"
            assert pg2.evaluate("() => window.__elementalEonTest.getHash()") == h_saved
            ctx2.close()

            # Both routes + Settlement grant journey
            play_reference_thermal(page)
            st_th = page.evaluate("() => window.__elementalEonTest.getState()")
            assert st_th["objective"]["complete"] and st_th["tick"] == 5 and st_th["resourceLedger"]["windConsumed"] == 0
            page.click("#tabSettlement")
            page.click("#btnClaimGrant")
            st_grant = page.evaluate("() => window.__elementalEonTest.getState()")
            assert st_grant["objective"]["claimedSupply"] and st_grant["actor"]["stone"] == 7
            assert page.locator("#btnClaimGrant").is_disabled()
            page.click("#tabIndividual")

            play_reference_wind(page)
            st_w = page.evaluate("() => window.__elementalEonTest.getState()")
            assert st_w["objective"]["complete"] and st_w["tick"] == 4 and st_w["resourceLedger"]["vaporMade"] == 0

            # P08: Real Omnevum Service Worker cache initialization -> offline launch -> complete both routes -> reconnect
            page.goto(base, wait_until="load")
            page.evaluate("""async () => {
                if ('serviceWorker' in navigator) {
                    const reg = await navigator.serviceWorker.register('./sw.js');
                    await navigator.serviceWorker.ready;
                }
            }""")
            page.goto(base + MODE_REL, wait_until="load")
            page.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=8000)
            # Reload once controlled so SW stores the mode page in its app cache
            page.reload(wait_until="load")
            page.wait_for_function("() => !!window.__elementalEonTest.getState()")
            time.sleep(0.3)

            ctx.set_offline(True)
            t_off = time.perf_counter()
            page.reload(wait_until="load")
            page.wait_for_function("() => !!window.__elementalEonTest.getState()")
            offline_start_ms = round((time.perf_counter() - t_off) * 1000.0, 2)
            assert offline_start_ms <= 2000.0, f"Offline start {offline_start_ms} ms > 2000 ms"
            play_reference_thermal(page)
            h_off = page.evaluate("() => window.__elementalEonTest.getHash()")
            assert page.evaluate("() => window.__elementalEonTest.getState().objective.complete")
            play_reference_wind(page)
            h_off2 = page.evaluate("() => window.__elementalEonTest.getHash()")
            assert page.evaluate("() => window.__elementalEonTest.getState().objective.complete")
            ctx.set_offline(False)
            assert page.evaluate("() => window.__elementalEonTest.getHash()") == h_off2

            # Verify other Omnevum keys untouched
            assert page.evaluate("() => localStorage.getItem('omn.games.slysolve-puzzle-parlour.v1')") == '{"sentinel":"keep"}'
            assert not ext_reqs, f"Unexpected external requests: {ext_reqs}"
            assert not page_errs, f"Page errors: {page_errs}"

            metrics["targets"].append({
                "browser": "chromium", "profile": "mobile-portrait-360x640",
                "offlineStartMs": offline_start_ms, "p95InputMs": p95_ms,
                "envelopeBytes": len(env_json.encode("utf-8")), "envelopeGzipBytes": env_gz,
                "ok": True,
            })

            # 2. Chromium landscape 640x360 + desktop 1280x800
            for prof, vp in (("mobile-landscape-640x360", {"width": 640, "height": 360}), ("desktop-1280x800", {"width": 1280, "height": 800})):
                c = b.new_context(viewport=vp)
                pg = c.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(base + MODE_REL, wait_until="load")
                pg.wait_for_function("() => !!window.__elementalEonTest.getState()")
                play_reference_thermal(pg)
                assert pg.evaluate("() => window.__elementalEonTest.getState().objective.complete")
                assert not errs
                metrics["targets"].append({"browser": "chromium", "profile": prof, "ok": True})
                c.close()
            b.close()

            # 3. Firefox desktop + WebKit mobile portrait (cross-engine canonical parity)
            for bname, prof, vp in (("firefox", "desktop-1280x800", {"width": 1280, "height": 800}),
                                    ("webkit", "mobile-portrait-390x844", {"width": 390, "height": 844})):
                br = getattr(p, bname).launch()
                c = br.new_context(viewport=vp)
                pg = c.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(base + MODE_REL, wait_until="load")
                pg.wait_for_function("() => !!window.__elementalEonTest.getState()")
                play_reference_thermal(pg)
                h_eng = pg.evaluate("() => window.__elementalEonTest.getHash()")
                assert h_eng == h_off, f"{bname} thermal hash mismatch: {h_eng} != {h_off}"
                assert not errs
                metrics["targets"].append({"browser": bname, "profile": prof, "hashMatch": True, "ok": True})
                br.close()
    finally:
        srv.shutdown()

    print(json.dumps(metrics, indent=2))
    print("smoke_elementaleon: OK")


if __name__ == "__main__":
    main()

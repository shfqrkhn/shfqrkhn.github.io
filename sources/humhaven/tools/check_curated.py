"""Re-check the curated Focus stations by a 4 s test play (MPES: curated list upkeep).
Run: python tools/check_curated.py. Contacts example.com (page origin) and each broadcaster."""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
cur = json.load(open(Path(__file__).resolve().parent.parent / "src" / "curated.json", encoding="utf-8"))
with sync_playwright() as p:
    b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page()
    pg.goto("https://example.com/")
    for s in cur:
        r = pg.evaluate("""async (u) => { const a = new Audio(); a.muted = true; a.src = u;
          try { await Promise.race([a.play(), new Promise((_, j) => setTimeout(() => j(new Error('start timeout')), 15000))]); }
          catch (e) { return 'FAIL ' + e.message; }
          const t0 = a.currentTime; await new Promise(r => setTimeout(r, 4000)); const d = a.currentTime - t0; a.pause(); a.src = '';
          return d > 2.5 ? 'OK advanced ' + d.toFixed(1) + ' s' : 'FAIL advanced ' + d.toFixed(1) + ' s'; }""", s["url_resolved"])
        print(r, "|", s["name"])
    b.close()

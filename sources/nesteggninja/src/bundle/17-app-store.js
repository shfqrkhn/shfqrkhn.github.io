// Cross-tab safety: every stored plan carries a counter (rev). A write re-reads the stored plan inside the same
// readwrite transaction; if another tab changed it since this tab last loaded or wrote it, only the fields this
// edit touched are merged onto the stored plan, so one tab never overwrites another tab's edits with stale data.
const nfSync = { id: void 0, rev: void 0, q: [], chain: Promise.resolve(), ch: null, bound: !1 };
function nfIsObj(x) {
  return x !== null && typeof x === "object" && !Array.isArray(x);
}
function nfMergePatch(b, n) {
  const p = { ...n };
  delete p.id;
  delete p.updated_at;
  delete p.rev;
  const i = {
    ...b,
    ...p,
    assets: { ...b.assets, ...(nfIsObj(p.assets) ? p.assets : {}) },
    pension: { ...b.pension, ...(nfIsObj(p.pension) ? p.pension : {}) },
    assumptions: { ...b.assumptions, ...(nfIsObj(p.assumptions) ? p.assumptions : {}) },
  };
  i.age > 90 && (i.age = 90);
  i.assumptions.lifespan <= i.age && (i.assumptions.lifespan = i.age + 1);
  return i;
}
// a stored value is usable when it has the same kind as the default: a finite number, a boolean or a string
function nfOkKind(v, d) {
  return typeof d === "number" ? typeof v === "number" && isFinite(v) : typeof v === typeof d;
}
// mine = this tab's plan: wrong-type or missing stored values fall back to it, then to the defaults; bad lists what was replaced
function nfNormStored(n, mine, bad) {
  if (!nfIsObj(n)) throw new Error("nf-unmergeable");
  const m = nfIsObj(mine) ? mine : defaultProfile,
    note = (k) => bad && bad.push(k),
    o = { ...n };
  for (const k of Object.keys(defaultProfile)) {
    const d = defaultProfile[k];
    if (nfIsObj(d)) {
      const base = { ...d, ...(nfIsObj(m[k]) ? m[k] : {}) };
      let sec = n[k];
      if (!nfIsObj(sec)) {
        k in n && note(k);
        sec = {};
      }
      o[k] = { ...base, ...sec };
      for (const q of Object.keys(d)) {
        if (q in sec && !nfOkKind(sec[q], d[q])) {
          o[k][q] = nfOkKind(base[q], d[q]) ? base[q] : d[q];
          note(k + "." + q);
        }
      }
    } else if (!nfOkKind(n[k], d)) {
      o[k] = nfOkKind(m[k], d) ? m[k] : d;
      k in n && note(k);
    }
  }
  const i = nfMergePatch(o, {}),
    g = nfIsObj(n.assumptions) ? n.assumptions.govBenefits : 0;
  typeof g === "number" && isFinite(g) && g && ((i.assumptions.cppAmount = g * 0.6), (i.assumptions.oasAmount = g * 0.4));
  i.id = n.id;
  i.rev = n.rev;
  i.updated_at = n.updated_at;
  return i;
}
// keep an untouched copy of a stored plan that had to be repaired, so nothing is lost silently
function nfBackupStored(stored, bad) {
  if (!bad.length) return;
  try {
    localStorage.setItem("nfire_plan_backup_" + Date.now(), JSON.stringify({ replaced: bad, plan: stored }));
  } catch (x) {}
}
// the withdrawal rate for the target number: a missing, zero or negative stored rate uses 4%, the same value the ledger shows
function nfWr(w) {
  return typeof w === "number" && Number.isFinite(w) && w > 0 ? w : 0.04;
}
// the plan without its storage fields, as a plain copy
function nfPlanCopy(p) {
  const c = JSON.parse(JSON.stringify(p || {}));
  delete c.id;
  delete c.rev;
  delete c.updated_at;
  return c;
}
function nfPlanKey(p) {
  return JSON.stringify(nfPlanCopy(p));
}
// keep a copy of the plan before a load or restore replaces it; only the newest 5 such copies are kept
function nfBackupBefore(plan, lab, what) {
  try {
    const pre = "nfire_plan_backup_",
      old = [];
    for (let k = 0; k < localStorage.length; k++) {
      const key = localStorage.key(k);
      if (key && key.indexOf(pre) === 0) {
        try {
          const v = JSON.parse(localStorage.getItem(key));
          v && v.before && old.push(key);
        } catch (x) {}
      }
    }
    localStorage.setItem(pre + Date.now(), JSON.stringify({ replaced: [what], before: what, plan, lab }));
    old.sort().slice(0, Math.max(0, old.length - 4)).forEach((key) => localStorage.removeItem(key));
    return !0;
  } catch (x) {
    return !1;
  }
}
// report the outcome of the save queued on nfSync.chain, so a failed save never reads as a plain success
function nfReportSave(get, ok, conflict, fail, readfail) {
  if (get().loadFailed) {
    window.__nfireStatus && window.__nfireStatus(readfail);
    return;
  }
  nfSync.chain.then(() => {
    const sv = window.__nfSv.s;
    window.__nfireStatus && window.__nfireStatus(sv === "saved" ? ok : sv === "conflict" ? conflict : fail);
  });
}
function nfSyncWrite(get, set) {
  nfSync.chain = nfSync.chain
    .then(() =>
      nfireDb
        .transaction("rw", nfireDb.profiles, async () => {
          const patch = nfSync.q[0] || {},
            stored = (await nfireDb.profiles.orderBy("updated_at").last()) || null,
            at = new Date();
          if (!stored) {
            const rec = { ...get().profile, rev: 1, updated_at: at };
            return { rec, key: await nfireDb.profiles.put(rec), merged: null };
          }
          if (!nfIsObj(stored)) throw new Error("nf-unmergeable");
          if (stored.id === nfSync.id && stored.rev === nfSync.rev) {
            const rec = { ...get().profile, id: stored.id, rev: (stored.rev || 0) + 1, updated_at: at };
            return { rec, key: await nfireDb.profiles.put(rec), merged: null };
          }
          const bad = [],
            merged = nfMergePatch(nfNormStored(stored, get().profile, bad), patch),
            rec = { ...merged, id: stored.id, rev: (stored.rev || 0) + 1, updated_at: at };
          nfBackupStored(stored, bad);
          return { rec, key: await nfireDb.profiles.put(rec), merged };
        })
        .then(
          (res) => {
            nfSync.q.shift();
            nfSync.id = res.key;
            nfSync.rev = res.rec.rev;
            try {
              if (res.merged) {
                // adopt the merged plan plus edits still waiting; if that is not usable, adopt what was stored
                let adopted = nfSync.q.reduce(nfMergePatch, res.merged),
                  sim;
                try {
                  sim = z0(adopted);
                } catch (y) {
                  adopted = res.merged;
                  sim = z0(adopted);
                }
                set({ profile: adopted, simulationResult: sim });
              }
              window.__nfSvSet("saved");
              try {
                nfSync.ch && nfSync.ch.postMessage({ rev: res.rec.rev });
              } catch (x) {}
            } catch (x) {
              console.error("Adopting the saved plan failed:", x);
              window.__nfSvSet("fail");
            }
          },
          (x) => {
            nfSync.q.shift();
            console.error("Save failed:", x);
            window.__nfSvSet(x && x.message === "nf-unmergeable" ? "conflict" : "fail");
          },
        ),
    )
    .catch((x) => {
      // one failure never breaks later writes
      console.error("Save chain failed:", x);
      try {
        window.__nfSvSet("fail");
      } catch (y) {}
    });
}
// pull a newer plan written by another tab, only when this tab has nothing waiting to be written
async function nfSyncRefresh(get, set) {
  if (nfSync.q.length || get().loadFailed) return;
  try {
    const stored = (await nfireDb.profiles.orderBy("updated_at").last()) || null;
    if (!stored || nfSync.q.length || (stored.id === nfSync.id && stored.rev === nfSync.rev)) return;
    const bad = [],
      p = nfNormStored(stored, get().profile, bad),
      sim = z0(p);
    if (nfSync.q.length) return;
    nfBackupStored(stored, bad);
    nfSync.id = stored.id;
    nfSync.rev = stored.rev;
    set({ profile: p, simulationResult: sim });
    window.__nfSvSet("saved");
  } catch (x) {}
}
function nfSyncBind(get, set) {
  if (nfSync.bound) return;
  nfSync.bound = !0;
  const go = () => nfSyncRefresh(get, set);
  try {
    if (typeof BroadcastChannel === "function") {
      nfSync.ch = new BroadcastChannel("nfire-plan");
      nfSync.ch.onmessage = go;
    }
  } catch (x) {}
  try {
    window.addEventListener("focus", go);
    document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && go());
  } catch (x) {}
}
const defaultProfile = {
    age: 32,
    target_retirement_age: 55,
    province: "ON",
    annual_income: 92e3,
    annual_spend: 48e3,
    annual_savings: 2e4,
    assets: {
      rrsp: 4e4,
      tfsa: 6e4,
      non_reg: 5e3,
    },
    pension: {
      enabled: !1,
      mode: "fixed",
      startAge: 60,
      isIndexed: !0,
      annualAmount: 42e3,
      bridgeAmount: 9e3,
      careerStartAge: 25,
      accrualRate: 0.02,
      bestAverageEarnings: 95e3,
      bridgeEnabled: !0,
    },
    assumptions: {
      growthRate: 0.05,
      inflationRate: 0.02,
      withdrawalRate: 0.035,
      cppAmount: 12e3,
      oasAmount: 8500,
      cppStartAge: 65,
      taxDrag: 0.005,
      lifespan: 95,
    },
  },
  useFireStore = createStore((e, t) => ({
    isHydrated: !1,
    welcomeDismissed: !1,
    loadFailed: !1,
    nfUndo: null,
    profile: defaultProfile,
    simulationResult: {
      projection: [],
      freedomYear: null,
      coastYear: null,
    },
    getFireNumber: () => {
      const n = t(),
        pp = n.profile.pension,
        ra = n.profile.target_retirement_age,
        r =
          pp.enabled
            ? pp.mode === "fixed"
              ? pp.annualAmount
              : Math.min(35, Math.max(0, ra - pp.careerStartAge)) * pp.accrualRate * pp.bestAverageEarnings
            : 0,
        i = Math.max(0, n.profile.annual_spend - r),
        o = nfWr(n.profile.assumptions.withdrawalRate),
        a = 1 / o;
      // a pension that starts after retirement still counts, plus its amount for each bridge year before it starts
      return i * a + r * Math.max(0, ((typeof pp.startAge === "number" && Number.isFinite(pp.startAge) ? pp.startAge : ra) - ra));
    },
    dismissWelcome: () => {
      try {
        localStorage.setItem("nfire_welcome_seen", "true");
      } catch (r) {}
      e({
        welcomeDismissed: !0,
      });
    },
    hydrate: async () => {
      // the welcome flag never blocks the plan read
      let r = !1;
      try {
        r = localStorage.getItem("nfire_welcome_seen") === "true";
      } catch (w) {}
      // absent (null) and a failed read (throw) are different: a failed read locks saving so the default plan never overwrites the real one
      let n = null,
        failed = !1;
      for (let k = 0; k < 2; k++) {
        try {
          n = (await nfireDb.profiles.orderBy("updated_at").last()) || null;
          failed = !1;
          break;
        } catch (x) {
          failed = !0;
          console.error("Hydration read failed:", x);
        }
      }
      if (failed) {
        window.__nfSvSet("readfail");
        e({
          simulationResult: z0(defaultProfile),
          isHydrated: !0,
          welcomeDismissed: r,
          loadFailed: !0,
        });
        return;
      }
      if (n) {
        try {
          if (typeof n !== "object" || Array.isArray(n)) throw new Error("not a plan record");
          const i = {
            ...defaultProfile,
            ...n,
            assets: {
              ...defaultProfile.assets,
              ...(n.assets || {}),
            },
            pension: {
              ...defaultProfile.pension,
              ...(n.pension || {}),
            },
            assumptions: {
              ...defaultProfile.assumptions,
              ...(n.assumptions || {}),
            },
          };
          n.assumptions &&
            n.assumptions.govBenefits &&
            ((i.assumptions.cppAmount = n.assumptions.govBenefits * 0.6),
            (i.assumptions.oasAmount = n.assumptions.govBenefits * 0.4));
          const o = z0(i);
          window.__nfSvSet("loaded");
          nfSync.id = n.id;
          nfSync.rev = n.rev;
          nfSyncBind(t, e);
          e({
            profile: i,
            simulationResult: o,
            isHydrated: !0,
            welcomeDismissed: r,
          });
        } catch (x) {
          // unreadable saved plan: keep a copy, never overwrite it silently
          console.error("Saved plan is unreadable:", x);
          try {
            localStorage.setItem("nfire_unreadable_plan_copy", JSON.stringify(n));
          } catch (w) {}
          window.__nfSvSet("readfail");
          e({
            simulationResult: z0(defaultProfile),
            isHydrated: !0,
            welcomeDismissed: r,
            loadFailed: !0,
          });
        }
      } else {
        nfSyncBind(t, e);
        e({
          simulationResult: z0(defaultProfile),
          isHydrated: !0,
          welcomeDismissed: r,
        });
      }
    },
    updateProfile: (n) => {
      e((r) => {
        const i = {
          ...r.profile,
          ...n,
          assets: {
            ...r.profile.assets,
            ...(n.assets || {}),
          },
          pension: {
            ...r.profile.pension,
            ...(n.pension || {}),
          },
          assumptions: {
            ...r.profile.assumptions,
            ...(n.assumptions || {}),
          },
        };
        i.age > 90 && (i.age = 90),
          i.assumptions.lifespan <= i.age && (i.assumptions.lifespan = i.age + 1);
        const o = z0(i);
        return (
          r.loadFailed || (nfSync.q.push(n), nfSyncWrite(t, e)),
          navigator.vibrate && o.freedomYear !== r.simulationResult.freedomYear && navigator.vibrate(50),
          {
            profile: i,
            simulationResult: o,
          }
        );
      });
    },
    resetProfile: () => {
      const prev = nfPlanCopy(t().profile),
        prevLab = window.__nfLab ? window.__nfLab.get() : void 0;
      nfBackupBefore(prev, prevLab, "restore example plan");
      const n = JSON.parse(JSON.stringify(defaultProfile));
      e({
        profile: n,
      }),
        t().updateProfile(n);
      e({ nfUndo: { prev, lab: prevLab, what: "restore", after: nfPlanKey(t().profile) } });
    },
    // bring back the plan from before the last load or restore, while nothing has been changed since
    undoReplace: () => {
      const u = t().nfUndo;
      if (!u) return !1;
      if (nfPlanKey(t().profile) !== u.after) {
        e({ nfUndo: null });
        window.__nfireStatus && window.__nfireStatus("Nothing changed: the plan was edited after it was replaced, so undo is no longer offered.");
        return !1;
      }
      e({ nfUndo: null });
      t().updateProfile(u.prev);
      u.lab && window.__nfLab && window.__nfLab.set(u.lab);
      nfReportSave(
        t,
        "Your earlier plan is back and saved on this device.",
        "Your earlier plan is back on screen, but not saved: another tab changed this plan. Reload to see it.",
        "Your earlier plan is back on screen, but not saved on this device (browser storage is blocked or full). Use Save plan file to keep a copy.",
        "Your earlier plan is back on screen. It is not saved on this device, because your saved plan could not be read. Reload to retry.",
      );
      return !0;
    },
    exportData: () => {
      const { profile: n } = t(),
        r = new Blob(
          [
            JSON.stringify(
              {
                app: "nFIRE",
                appVersion: "10.4.5",
                schemaVersion: 1,
                // local time with its offset, so the date matches the date in the file name
                exportedAt: (() => {
                  const d = new Date(),
                    z = -d.getTimezoneOffset(),
                    p2 = (x) => String(Math.floor(Math.abs(x))).padStart(2, "0");
                  return d.getFullYear() + "-" + p2(d.getMonth() + 1) + "-" + p2(d.getDate()) + "T" + p2(d.getHours()) + ":" + p2(d.getMinutes()) + ":" + p2(d.getSeconds()) + (z < 0 ? "-" : "+") + p2(z / 60) + ":" + p2(z % 60);
                })(),
                data: {
                  ...n,
                  tax_tables_year: NF_DATA.taxYear,
                  illustration_label: nfT(
                    "Illustration only. Not financial, tax or legal advice. Tax and benefit figures are for tax year {year} from canada.ca.",
                  ),
                  lab: window.__nfLab ? window.__nfLab.get() : void 0,
                  ageing: window.__nfAgeingPanel ? window.__nfAgeingPanel.get() : void 0,
                },
              },
              null,
              2,
            ),
          ],
          {
            type: "application/json;charset=utf-8",
          },
        );
      zj.saveAs(r, `nesteggninja_save_${(()=>{const t=new Date();return t.getFullYear()+"-"+String(t.getMonth()+1).padStart(2,"0")+"-"+String(t.getDate()).padStart(2,"0")})()}.json`),
        window.__nfireStatus && window.__nfireStatus("Plan file saved to your downloads. Keep it as your backup.");
    },
    exportCSV: () => {
      const { simulationResult: n } = t(),
        r = ["Age", "NetWorth", "RRSP", "TFSA", "NonReg", "TaxYear", "Note"],
        i = n.projection.map((s) =>
          [
            s.age,
            Math.round(s.netWorth),
            Math.round(s.rrsp),
            Math.round(s.tfsa),
            Math.round(s.nonReg),
            NF_DATA.taxYear,
            "Illustration only",
          ].join(","),
        ),
        o = [r.join(","), ...i].join(`
`),
        a = new Blob([o], {
          type: "text/csv;charset=utf-8;",
        });
      zj.saveAs(a, `nesteggninja_projection_${(()=>{const t=new Date();return t.getFullYear()+"-"+String(t.getMonth()+1).padStart(2,"0")+"-"+String(t.getDate()).padStart(2,"0")})()}.csv`),
        window.__nfireStatus && window.__nfireStatus("Year table saved to your downloads as CSV.");
    },
    importData: (n) => {
      const r = new FileReader();
      (r.onload = (i) => {
        try {
          let o = JSON.parse(i.target.result, (k, v) => {
            if (k === "__proto__" || k === "constructor" || k === "prototype") throw new Error("unsafe key");
            return v;
          });
          if (o && typeof o === "object" && o.app !== void 0) {
            const nfSv = Number(o.schemaVersion);
            if (o.app === "nFIRE" && nfSv > 1) throw new Error("newer schema");
            if (o.app !== "nFIRE" || typeof o.data !== "object" || o.data === null || !(nfSv >= 0 && nfSv <= 1))
              throw new Error("bad envelope");
            o = ((d, v) => d)(o.data, nfSv);
          }
          if (!o || typeof o !== "object") throw new Error("not plan");
          const nfLab = o.lab,
            nfAgeing = o.ageing;
          delete o.lab;
          delete o.ageing;
          delete o.tax_tables_year;
          delete o.illustration_label;
          delete o.app_version;
          if (["age", "annual_income", "annual_spend", "assets"].every((u) => u in o)) {
            const nfBad = ((d) => {
              const P = (x) => x !== null && typeof x === "object" && !Array.isArray(x),
                N = (x, a, b) => typeof x === "number" && isFinite(x) && x >= a && x <= b,
                M = 1e9,
                A = 1e10,
                F = [
                  ["age", 18, 90],
                  ["target_retirement_age", 30, 90],
                  ["annual_income", 0, M],
                  ["annual_spend", 0, M],
                  ["annual_savings", 0, M],
                ],
                S = [
                  [
                    "assets",
                    [
                      ["rrsp", 0, A],
                      ["tfsa", 0, A],
                      ["non_reg", 0, A],
                    ],
                  ],
                  [
                    "pension",
                    [
                      ["startAge", 0, 120],
                      ["annualAmount", 0, M],
                      ["bridgeAmount", 0, M],
                      ["careerStartAge", 0, 120],
                      ["accrualRate", 0, 1],
                      ["bestAverageEarnings", 0, M],
                    ],
                  ],
                  [
                    "assumptions",
                    [
                      ["growthRate", 0, 1],
                      ["inflationRate", 0, 1],
                      ["withdrawalRate", 0.001, 1],
                      ["cppAmount", 0, M],
                      ["oasAmount", 0, M],
                      ["cppStartAge", 0, 120],
                      ["taxDrag", 0, 1],
                      ["lifespan", 60, 120],
                    ],
                  ],
                ];
              for (const [k, a, b] of F) {
                if (k in d && !N(d[k], a, b)) return k;
              }
              // ages are whole years
              for (const k of ["age", "target_retirement_age"]) {
                if (k in d && !Number.isInteger(d[k])) return k;
              }
              if (
                "province" in d &&
                !["ON", "AB", "BC", "NS", "SK", "MB", "NB", "NL", "PE", "YT", "NT", "NU"].includes(d.province)
              )
                return "province";
              if (P(d.pension)) {
                // pension switches change the result, so a wrong type or unknown mode refuses the file
                for (const k of ["enabled", "isIndexed", "bridgeEnabled"]) {
                  if (k in d.pension && typeof d.pension[k] !== "boolean") return "pension." + k;
                }
                if ("mode" in d.pension && !["fixed", "service"].includes(d.pension.mode)) return "pension.mode";
              }
              for (const [g, L] of S) {
                if (g in d) {
                  if (!P(d[g])) return g;
                  for (const [k, a, b] of L) {
                    if (k in d[g] && !N(d[g][k], a, b)) return g + "." + k;
                  }
                }
              }
              return null;
            })(o);
            if (nfBad) {
              window.__nfireStatus &&
                window.__nfireStatus(
                  "This file was refused: the value for " +
                    nfBad +
                    " is missing, not a number or outside the range this app accepts. Your current inputs are unchanged.",
                );
              return;
            }
            // the file replaces the plan: a field the file leaves out takes the example value, not the value on screen,
            // and keys this app does not know are dropped
            const pick = (d, x) => {
                const r = {};
                if (x && typeof x === "object") for (const k of Object.keys(d)) if (k in x && !(d[k] !== null && typeof d[k] === "object")) r[k] = x[k];
                return r;
              },
              dp = JSON.parse(JSON.stringify(defaultProfile)),
              c = {
                ...dp,
                ...pick(dp, o),
                assets: { ...dp.assets, ...pick(dp.assets, o.assets) },
                pension: { ...dp.pension, ...pick(dp.pension, o.pension) },
                assumptions: { ...dp.assumptions, ...pick(dp.assumptions, o.assumptions) },
              },
              gb = o.assumptions && o.assumptions.govBenefits;
            // 10.5 life events and partner: a file without them clears them; a bad entry is dropped, never guessed
            const evOk = (x) =>
                nfIsObj(x) &&
                (x.kind === "once" || x.kind === "change") &&
                Number.isInteger(x.age) &&
                x.age >= 18 &&
                x.age <= 120 &&
                typeof x.amount === "number" &&
                isFinite(x.amount) &&
                Math.abs(x.amount) <= 1e9,
              cn = (x) => (typeof x === "number" && isFinite(x) && x >= 0 && x <= 1e9 ? x : 0),
              oc = nfIsObj(o.couple) ? o.couple : {};
            c.events = (Array.isArray(o.events) ? o.events : [])
              .filter(evOk)
              .slice(0, 20)
              .map((x) => ({
                kind: x.kind,
                age: x.age,
                amount: x.amount,
                label: String(x.label == null ? "" : x.label).replace(/[\u0000-\u001f\u007f]/g, "").trim().slice(0, 40),
              }));
            c.couple = { enabled: oc.enabled === true, cppAmount: cn(oc.cppAmount), oasAmount: cn(oc.oasAmount), split: oc.split === true };
            typeof gb === "number" &&
              isFinite(gb) &&
              gb > 0 &&
              !("cppAmount" in o.assumptions) &&
              !("oasAmount" in o.assumptions) &&
              ((c.assumptions.cppAmount = gb * 0.6), (c.assumptions.oasAmount = gb * 0.4));
            const prev = nfPlanCopy(t().profile),
              prevLab = window.__nfLab ? window.__nfLab.get() : void 0,
              kept = nfBackupBefore(prev, prevLab, "load plan file");
            t().updateProfile(c), nfLab && window.__nfLab && window.__nfLab.set(nfLab);
            nfAgeing && window.__nfAgeingPanel && window.__nfAgeingPanel.set(nfAgeing);
            e({ nfUndo: { prev, lab: prevLab, what: "load", after: nfPlanKey(t().profile) } });
            const back = " Undo load brings back your earlier plan" + (kept ? "; a copy is also kept in this browser." : ".");
            nfReportSave(
              t,
              "Plan file loaded and saved on this device. Your inputs now match the file." + back,
              "Plan file loaded, but not saved: another tab changed this plan. Reload to see it, then load the file again." + back,
              "Plan file loaded, but not saved on this device (browser storage is blocked or full). Your inputs match the file only until you close this page. Use Save plan file to keep a copy." + back,
              "Plan file loaded. Your inputs now match the file. It is not saved on this device, because your saved plan could not be read. Reload to retry." + back,
            );
          } else
            window.__nfireStatus &&
              window.__nfireStatus(
                "This file is not a NestEggNinja plan file: it lacks age, income, spending or account balances. Your current inputs are unchanged. Choose a file made with Save plan file.",
              );
        } catch (o) {
          console.error(o),
            window.__nfireStatus &&
              window.__nfireStatus(
                o && o.message === "unsafe key"
                  ? "This file was refused because it contains an unsafe key. Your current inputs are unchanged."
                  : o && o.message === "not plan"
                    ? "This file is not a NestEggNinja plan file: it lacks age, income, spending or account balances. Your current inputs are unchanged. Choose a file made with Save plan file."
                    : o && o.message === "newer schema"
                      ? "This plan file was made by a newer version of NestEggNinja than this one. Replace this app file with the newer version, then open the plan again. Your current inputs are unchanged."
                      : o && o.message === "bad envelope"
                        ? "This file was refused: its app name or schema version is not one this build reads. Your current inputs are unchanged."
                        : "This file could not be read as JSON. Your current inputs are unchanged. Choose a file made with Save plan file.",
              );
        }
      }),
        r.readAsText(n);
    },
  })),
  __nfX = (globalThis.__nfStore = useFireStore),
  QB = React.createContext({});

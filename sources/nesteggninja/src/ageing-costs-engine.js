// Clean-room Canadian ageing cost estimator (Omnevum). Not affiliated with NIA or coacalculator.ca.
// Living-standard names follow the Canadian Elder Standard (CES) research (Bonnie-Jeanne MacDonald et al.).
// Dollar amounts below are illustrative public-statistics-based estimates (as-of 2026-06), rounded for planning.
(function (global) {
  "use strict";

  var AS_OF = "2026-06";
  var LABEL =
    "Illustrative public-statistics-based estimates (Omnevum; not National Institute on Ageing outputs).";

  // Reference household: one person, Ontario, good health, no paid home care, modest CES band.
  // Category bands are Omnevum's rounded planning figures informed by published Canadian ranges
  // (StatCan household spending components, CMHC shelter cost discussions, provincial home-care fee schedules)
  // without copying any proprietary calculator dataset.
  var BASE = {
    modest: { food: 7200, housing: 16800, transport: 4200, homeCare: 0, otherLiving: 9600 },
    moderate: { food: 9000, housing: 21000, transport: 5400, homeCare: 0, otherLiving: 12600 },
    comfortable: { food: 11400, housing: 27600, transport: 7200, homeCare: 0, otherLiving: 16800 },
  };

  var PROVINCE_INDEX = {
    ON: 1.0,
    BC: 1.12,
    AB: 1.03,
    QC: 0.94,
    NS: 0.91,
    NB: 0.89,
    NL: 0.9,
    PE: 0.9,
    SK: 0.88,
    MB: 0.87,
    YT: 1.08,
    NT: 1.15,
    NU: 1.22,
  };

  var COUPLE = { food: 1.75, housing: 1.55, transport: 1.65, homeCare: 1.0, otherLiving: 1.7 };

  var HEALTH = {
    good: { other: 1.0, extra: 0 },
    fair: { other: 1.12, extra: 1400 },
    poor: { other: 1.28, extra: 5200 },
  };

  // Paid home care hours per week -> annual bill at an illustrative blended hourly rate (CAD).
  var CARE = { none: 0, low: 3, med: 10, high: 22 };
  var CARE_RATE = 38;

  var CATS = ["food", "housing", "transport", "homeCare", "otherLiving"];

  function round(n) {
    return Math.round(n / 10) * 10;
  }

  function scaleBase(base, household, province) {
    var idx = PROVINCE_INDEX[province] || 1;
    var h = household === 2 ? COUPLE : null;
    var out = {};
    CATS.forEach(function (k) {
      var v = base[k] * idx;
      if (h) v *= h[k] || 1;
      out[k] = round(v);
    });
    return out;
  }

  function careAnnual(level) {
    var hrs = (CARE[level] || 0) * 52;
    return round(hrs * CARE_RATE);
  }

  function estimate(input) {
    var household = input.household === 2 ? 2 : 1;
    var province = PROVINCE_INDEX[input.province] ? input.province : "ON";
    var health = HEALTH[input.health] ? input.health : "good";
    var care = CARE[input.homeCare] != null ? input.homeCare : "none";
    var standard = BASE[input.standard] ? input.standard : "moderate";
    var all = !!input.allStandards;

    function one(std) {
      var cats = scaleBase(BASE[std], household, province);
      var h = HEALTH[health];
      cats.otherLiving = round(cats.otherLiving * h.other + h.extra);
      cats.homeCare = round(cats.homeCare + careAnnual(care));
      var total = 0;
      CATS.forEach(function (k) {
        total += cats[k];
      });
      return { standard: std, categories: cats, total: round(total) };
    }

    var chosen = one(standard);
    var out = {
      asOf: AS_OF,
      label: LABEL,
      household: household,
      province: province,
      health: health,
      homeCare: care,
      chosen: chosen,
    };
    if (all) out.standards = ["modest", "moderate", "comfortable"].map(one);
    return out;
  }

  global.nfAgeingCosts = {
    estimate: estimate,
    meta: { asOf: AS_OF, label: LABEL, categories: CATS.slice(), provinces: Object.keys(PROVINCE_INDEX) },
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
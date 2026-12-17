"""DebtDial "Paying down a fixed-rate loan": the sim's built-in checks (which the KD engine re-runs on load and warns about
if its formulas disagree) are held against Paydown.js 0.0.18 (MIT, npm integrity sha512-lw/f1Mae...hJQ==, jutunen/Paydown.js).

Paydown was run once, outside the repo, with equal installments of the sim's monthly payment, act/365 daily interest,
start 01.01.2021, first payment 01.02.2021, payment day 1, end date start + term. Its results are recorded below, so this
test needs no network and no Node. Paydown charges interest by day, the sim by month, so the match is within a tolerance."""
import json, re, sys, unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "sources/apps/APPS-EDUC-DebtDial-v1.6.0.html"
# (amount USD thousand, rate %, years) -> Paydown: installment used, sum_of_interests, remaining_principal, unpaid_interest
PAYDOWN = {
    (500, 5, 10): (5303.28, 136514.44, 120.84, 0),
    (100, 3, 5): (1796.87, 7817.58, 5.38, 0),
    (1000, 8, 30): (7337.65, 1647039.31, 5485.31, 0),
    (250, 0.5, 1): (20889.8, 678.32, 0.72, 0),
    (750, 12, 20): (8258.15, 1235968.15, 4012.15, 0),
}


def sim():
    s = SRC.read_text(encoding="utf-8")
    d = json.loads(re.search(r'<template data-kd="base">(.*?)</template>', s, re.S).group(1))
    return next(a for a in d["activities"] if a["id"] == "sim-amortize")


class T(unittest.TestCase):
    def test_every_oracle_case_is_a_check(self):
        a = sim(); df = {i["id"]: i["default"] for i in a["inputs"]}
        keys = {(v["amt"], v["rate"], v["years"]) for v in ({**df, **c["in"]} for c in a["checks"])}
        self.assertEqual(keys, set(PAYDOWN))

    def test_checks_agree_with_paydown(self):
        a = sim(); df = {i["id"]: i["default"] for i in a["inputs"]}
        for c in a["checks"]:
            v = {**df, **c["in"]}; P = v["amt"] * 1000
            pay, interest, left, unpaid = PAYDOWN[(v["amt"], v["rate"], v["years"])]
            with self.subTest(case=v):
                self.assertAlmostEqual(c["out"]["pay"], pay, delta=0.006)  # Paydown was fed the payment rounded to cents
                self.assertLess(abs(c["out"]["interest"] - interest) / c["out"]["interest"], 0.004)  # daily vs monthly interest
                self.assertLess(left / P, 0.006)  # loan is (nearly) paid off at the end of the term
                self.assertEqual(unpaid, 0)
                self.assertAlmostEqual(c["out"]["first"], P * v["rate"] / 1200, places=6)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])

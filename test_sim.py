#!/usr/bin/env python3
"""Sim tests for financial-stress-early-warning (no server). Run: python3 test_sim.py"""
import sys

import stress_engine as E

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def approx(a, b, tol=0.01):
    return a is not None and abs(a - b) <= tol


def base(**kw):
    d = {"cash_in_bank": 300000, "monthly_burn": 100000,
         "monthly_revenue": 500000, "monthly_operating_expenses": 400000,
         "monthly_emi": 50000, "revenue_trend_pct": -5,
         "receivables": 600000, "payables": 200000,
         "current_assets": 800000, "current_liabilities": 500000,
         "total_debt": 1200000}
    d.update(kw)
    return d


def main():
    r = E.build(E.parse_inputs(base()))
    check("runway 3.0", approx(r["runway_months"], 3.0), str(r["runway_months"]))
    check("NOI 100000", r["net_operating_income_monthly"] == 100000.0)
    check("DSCR 2.0", approx(r["debt_service_coverage_ratio"], 2.0), str(r["debt_service_coverage_ratio"]))
    check("current ratio 1.6", approx(r["current_ratio"], 1.6), str(r["current_ratio"]))
    # score: runway 3.0 -> <6 = +20; DSCR 2.0 -> 0; CR 1.6 -> 0;
    # trend -5 -> +15; receivables 600k > 1.5*200k -> +10; total debt 1.2M not > 12*500k -> 0
    check("score 45", r["stress_score"] == 45, str(r["stress_score"]))
    check("band Amber", r["stress_band"] == "Amber")
    check("3 signals", len(r["warning_signals"]) == 3)
    check("first signal is runway", "runway" in r["warning_signals"][0].lower())
    check("signal mentions 3.0", "3.0" in r["warning_signals"][0])
    # healthy business -> Green, no signals beyond the default line
    r2 = E.build(E.parse_inputs(base(
        cash_in_bank=2400000, monthly_burn=100000, revenue_trend_pct=10,
        receivables=100000, payables=200000, total_debt=0,
        current_assets=1500000, current_liabilities=500000)))
    check("healthy runway 24", approx(r2["runway_months"], 24.0))
    check("healthy score 0", r2["stress_score"] == 0, str(r2["stress_score"]))
    check("healthy Green", r2["stress_band"] == "Green")
    check("healthy 1 default signal", len(r2["warning_signals"]) == 1 and "No warning" in r2["warning_signals"][0])
    # critical: runway <3, DSCR <1, CR <1 -> Red
    r3 = E.build(E.parse_inputs(base(
        cash_in_bank=100000, monthly_burn=100000,
        monthly_revenue=300000, monthly_operating_expenses=400000,
        monthly_emi=50000, revenue_trend_pct=-20,
        current_assets=400000, current_liabilities=500000)))
    check("critical runway 1", approx(r3["runway_months"], 1.0))
    check("critical DSCR -2", approx(r3["debt_service_coverage_ratio"], -2.0), str(r3["debt_service_coverage_ratio"]))
    check("critical CR 0.8", approx(r3["current_ratio"], 0.8))
    # score: runway 30 + DSCR 25 + CR 20 + trend 15 + receivables 10 = 100 (capped)
    check("critical score 100", r3["stress_score"] == 100, str(r3["stress_score"]))
    check("critical Red", r3["stress_band"] == "Red")
    check("critical signals mention EMI", any("EMI" in s for s in r3["warning_signals"]))
    # no burn -> runway None, no runway signal
    r4 = E.build(E.parse_inputs(base(monthly_burn=0, cash_in_bank=100000)))
    check("no burn runway None", r4["runway_months"] is None)
    check("no burn no runway signal", all("runway" not in s.lower() for s in r4["all_signals"]))
    # no EMI -> DSCR None
    r5 = E.build(E.parse_inputs(base(monthly_emi=0)))
    check("no EMI DSCR None", r5["debt_service_coverage_ratio"] is None)
    # no current liabilities -> current ratio None
    r6 = E.build(E.parse_inputs(base(current_liabilities=0)))
    check("no CL ratio None", r6["current_ratio"] is None)
    # validation
    for bad, why in [
        (base(cash_in_bank=-1), "negative cash"),
        (base(monthly_burn=-1), "negative burn"),
        (base(revenue_trend_pct=1001), "trend too high"),
        ({k: v for k, v in base().items() if k != "cash_in_bank"}, "missing field"),
        ("nope", "non-dict"),
    ]:
        try:
            E.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    md = E.export_text(r, "md")
    check("export has Amber", "Amber" in md)
    check("export txt has 45", "45/100" in E.export_text(r, "txt"))
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())

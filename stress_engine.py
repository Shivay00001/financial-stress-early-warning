#!/usr/bin/env python3
"""Financial Stress Early Warning engine — pure logic, stdlib only.

Inputs (all from the user; thresholds are labelled rules of thumb):
  cash_in_bank, monthly_burn (avg net monthly cash outflow),
  monthly_revenue, monthly_operating_expenses, monthly_emi,
  revenue_trend_pct (last 3 months vs prior 3, or user estimate),
  receivables, payables, current_assets, current_liabilities, total_debt.

Outputs: runway months, debt-service coverage ratio (DSCR),
current ratio, stress score 0-100 with Red/Amber/Green band, and the
3 earliest warning signals in plain language.
"""
import math


def _num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError("%s must be a number" % name)
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        raise ValueError("%s must be finite" % name)
    return float(v)


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    fields = ["cash_in_bank", "monthly_burn", "monthly_revenue",
              "monthly_operating_expenses", "monthly_emi",
              "revenue_trend_pct", "receivables", "payables",
              "current_assets", "current_liabilities", "total_debt"]
    out = {}
    for f in fields:
        if f not in payload:
            raise ValueError("missing field: %s" % f)
        out[f] = _num(payload[f], f)
    if out["cash_in_bank"] < 0:
        raise ValueError("cash_in_bank must be >= 0")
    for f in ("monthly_burn", "monthly_revenue", "monthly_operating_expenses",
              "monthly_emi", "receivables", "payables", "current_assets",
              "current_liabilities", "total_debt"):
        if out[f] < 0:
            raise ValueError("%s must be >= 0" % f)
    if not (-100 <= out["revenue_trend_pct"] <= 1000):
        raise ValueError("revenue_trend_pct must be between -100 and 1000")
    return out


def build(inp):
    cash = inp["cash_in_bank"]
    burn = inp["monthly_burn"]
    runway = (cash / burn) if burn > 0 else None  # None = no burn, no runway limit
    noi = inp["monthly_revenue"] - inp["monthly_operating_expenses"]
    emi = inp["monthly_emi"]
    dscr = (noi / emi) if emi > 0 else None  # None = no debt service
    ca, cl = inp["current_assets"], inp["current_liabilities"]
    current_ratio = (ca / cl) if cl > 0 else None
    signals = []  # (points, text) — most severe first
    score = 0

    def add(points, text):
        nonlocal score
        score += points
        signals.append((points, text))

    if runway is not None:
        if runway < 3:
            add(30, "Cash runway is only %.1f months — at the current burn the cash runs out within a quarter." % runway)
        elif runway < 6:
            add(20, "Cash runway is %.1f months — less than 6 months of cover at the current burn." % runway)
        elif runway < 12:
            add(10, "Cash runway is %.1f months — under a year of cover; build a buffer." % runway)
    if dscr is not None:
        if dscr < 1:
            add(25, "Debt-service cover is %.2f — monthly operating income does not cover the EMI." % dscr)
        elif dscr < 1.25:
            add(15, "Debt-service cover is %.2f — thin cover over the EMI (rule of thumb: 1.25 or more is comfortable)." % dscr)
    elif emi == 0 and noi < 0:
        add(15, "Monthly operating income is negative (Rs.%s) even with no EMI to pay." % format(round(noi, 2), ",.2f"))
    if current_ratio is not None:
        if current_ratio < 1:
            add(20, "Current ratio is %.2f — short-term liabilities exceed short-term assets." % current_ratio)
        elif current_ratio < 1.5:
            add(10, "Current ratio is %.2f — thin short-term liquidity (rule of thumb: 1.5 or more is comfortable)." % current_ratio)
    if inp["revenue_trend_pct"] < 0:
        add(15, "Revenue is falling (%.1f%% trend) — shrinking income while costs continue." % inp["revenue_trend_pct"])
    elif inp["revenue_trend_pct"] == 0:
        add(5, "Revenue is flat (0%% trend) — no growth to absorb rising costs.")
    if inp["payables"] > 0 and inp["receivables"] > inp["payables"] * 1.5:
        add(10, "Receivables (Rs.%s) are over 1.5x payables (Rs.%s) — a lot of cash is stuck with customers." % (
            format(round(inp["receivables"], 2), ",.2f"),
            format(round(inp["payables"], 2), ",.2f")))
    if inp["total_debt"] > 0 and inp["monthly_revenue"] > 0 and inp["total_debt"] > inp["monthly_revenue"] * 12:
        add(10, "Total debt (Rs.%s) is more than a full year of revenue." % format(round(inp["total_debt"], 2), ",.2f"))
    score = min(100, score)
    band = "Red" if score >= 60 else "Amber" if score >= 30 else "Green"
    signals.sort(key=lambda s: -s[0])
    top3 = [t for _, t in signals[:3]]
    if not top3:
        top3 = ["No warning signals fired on the numbers you entered — keep monitoring monthly."]
    return {
        "title": "Financial Stress Early Warning",
        "runway_months": runway,
        "debt_service_coverage_ratio": dscr,
        "current_ratio": current_ratio,
        "net_operating_income_monthly": noi,
        "stress_score": score,
        "stress_band": band,
        "warning_signals": top3,
        "all_signals": [t for _, t in signals],
        "footnotes": [
            "All thresholds are rules of thumb, not advice: runway under 3 months is treated as critical, DSCR under 1.0 means income does not cover EMI, current ratio under 1.0 means short-term liabilities exceed short-term assets.",
            "Bands: Green 0-29, Amber 30-59, Red 60-100 on this 0-100 stress score. The score is an early-warning aid built only from the numbers you entered.",
        ],
    }


def _inr(v):
    return "Rs.%s" % format(round(v, 2), ",.2f")


def export_text(r, fmt):
    lines = [r["title"], "",
             "Stress score: %d/100 — %s" % (r["stress_score"], r["stress_band"]),
             "Runway: %s months" % ("no burn (cash not depleting)" if r["runway_months"] is None else round(r["runway_months"], 1)),
             "Debt-service coverage ratio: %s" % ("no EMI" if r["debt_service_coverage_ratio"] is None else round(r["debt_service_coverage_ratio"], 2)),
             "Current ratio: %s" % ("n/a" if r["current_ratio"] is None else round(r["current_ratio"], 2)),
             "Monthly net operating income: %s" % _inr(r["net_operating_income_monthly"]),
             "Earliest warning signals:"]
    for s in r["warning_signals"]:
        lines.append("- " + s)
    if fmt == "md":
        return "# " + r["title"] + "\n\n" + "\n".join(lines[1:]) + "\n"
    return "\n".join(lines) + "\n"

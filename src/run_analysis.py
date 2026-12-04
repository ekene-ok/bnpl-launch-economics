"""Run the queries, test the approval rules with bootstrap ranges, and size the early-warning trigger.

Writes every number used in the README to results/. Run from the repo root:
    python src/generate_data.py && python src/run_analysis.py
"""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL, RES = ROOT / "sql", ROOT / "results"
B, SEED = 2000, 2026


def run_sql(con, name):
    return con.sql((SQL / name).read_text()).df()


def per_1000(df):
    return 1000 * (df.loan_profit.sum() - df.credit_check_cost.sum()) / len(df)


def bootstrap_gap(a, b, rng):
    """Range for the gap in profit per 1,000 applications between two randomized arms."""
    pa = (a.loan_profit - a.credit_check_cost).to_numpy()
    pb = (b.loan_profit - b.credit_check_cost).to_numpy()
    gaps = [1000 * (rng.choice(pa, pa.size).mean() - rng.choice(pb, pb.size).mean()) for _ in range(B)]
    return np.percentile(gaps, [5, 50, 95])


def main():
    RES.mkdir(exist_ok=True)
    import os
    os.chdir(ROOT)
    con = duckdb.connect()
    con.sql((SQL / "00_views.sql").read_text())

    outputs = {
        "rule_test": "01_rule_test.sql",
        "band_economics": "02_band_economics.sql",
        "first_payment_signal": "03_first_payment_signal.sql",
        "rule_by_period": "04_rule_by_period.sql",
        "calibration_by_history": "05_calibration_by_history.sql",
    }
    frames = {k: run_sql(con, v) for k, v in outputs.items()}
    for k, f in frames.items():
        f.to_csv(RES / f"{k}.csv", index=False)

    book = con.sql("SELECT * FROM book").df()
    rng = np.random.default_rng(SEED)
    arms = {a: book[book.arm == a] for a in ["Strict", "Middle", "Loose"]}
    gaps = []
    for other in ["Strict", "Loose"]:
        lo, mid, hi = bootstrap_gap(arms["Middle"], arms[other], rng)
        gaps.append({"comparison": f"Middle minus {other}", "gap_per_1000": per_1000(arms["Middle"]) - per_1000(arms[other]),
                     "low_5pct": lo, "high_95pct": hi})
    gaps = pd.DataFrame(gaps)
    gaps.to_csv(RES / "rule_gaps.csv", index=False)

    # Early-warning trigger: the first-payment miss rate at which a group of loans stops making money.
    # Fit default rate on miss rate across the eight band and history groups, then invert at break-even.
    cells = frames["band_economics"]
    slope, intercept = np.polyfit(cells.first_payment_miss_rate, cells.actual_default_rate, 1)
    mid_loans = book[(book.arm == "Middle") & book.approved]
    breakeven_default = mid_loans.profit_before_loss.mean() / (mid_loans.loss.sum() / mid_loans.defaulted.sum())
    trigger_miss = (breakeven_default - intercept) / slope
    cells = cells.assign(
        breakeven_default_rate=cells.profit_before_loss_per_loan / cells.loss_per_default,
    )
    cells["breakeven_miss_rate"] = (cells.breakeven_default_rate - intercept) / slope
    cells.to_csv(RES / "band_triggers.csv", index=False)

    rt = frames["rule_test"].set_index("arm")
    sig = frames["first_payment_signal"].set_index("missed_first_payment")
    cal = frames["calibration_by_history"].set_index("history")
    c_thin = cells[(cells.band == "C") & cells.thin_file].iloc[0]
    mid_approved = book[(book.arm == "Middle") & book.approved]
    headline = {
        "applications": len(book),
        "loans": int(book.approved.sum()),
        "profit_per_1000_strict": rt.loc["Strict", "profit_per_1000_apps"],
        "profit_per_1000_middle": rt.loc["Middle", "profit_per_1000_apps"],
        "profit_per_1000_loose": rt.loc["Loose", "profit_per_1000_apps"],
        "middle_vs_strict_pct": rt.loc["Middle", "profit_per_1000_apps"] / rt.loc["Strict", "profit_per_1000_apps"] - 1,
        "middle_vs_loose_pct": rt.loc["Middle", "profit_per_1000_apps"] / rt.loc["Loose", "profit_per_1000_apps"] - 1,
        "loose_vs_middle_lent_pct": rt.loc["Loose", "lent_per_1000_apps"] / rt.loc["Middle", "lent_per_1000_apps"] - 1,
        "approval_strict": rt.loc["Strict", "approval_rate"],
        "approval_middle": rt.loc["Middle", "approval_rate"],
        "approval_loose": rt.loc["Loose", "approval_rate"],
        "loss_rate_middle": rt.loc["Middle", "loss_rate"],
        "loss_rate_loose": rt.loc["Loose", "loss_rate"],
        "gap_vs_strict_low": gaps.iloc[0].low_5pct, "gap_vs_strict_high": gaps.iloc[0].high_95pct,
        "gap_vs_loose_low": gaps.iloc[1].low_5pct, "gap_vs_loose_high": gaps.iloc[1].high_95pct,
        "thin_actual_vs_predicted": cal.loc["Little local credit history", "actual_vs_predicted"],
        "established_actual_vs_predicted": cal.loc["Established credit history", "actual_vs_predicted"],
        "default_if_missed_first": sig.loc[True, "default_rate"],
        "default_if_paid_first": sig.loc[False, "default_rate"],
        "missed_first_times_more_likely": sig.loc[True, "default_rate"] / sig.loc[False, "default_rate"],
        "share_of_losses_missed_first": sig.loc[True, "losses"] / sig.losses.sum(),
        "breakeven_default_rate": breakeven_default,
        "trigger_first_payment_miss_rate": trigger_miss,
        "c_thin_profit_per_loan": c_thin.profit_per_loan,
        "c_thin_share_of_middle_loans": ((mid_approved.band == "C") & mid_approved.thin_file).mean(),
        "middle_yearly_profit_at_test_pace": rt.loc["Middle", "profit_per_1000_apps"] * 10 * 12,
        "gap_vs_strict_yearly_at_test_pace": (rt.loc["Middle", "profit_per_1000_apps"] - rt.loc["Strict", "profit_per_1000_apps"]) * 10 * 12,
        "gap_vs_strict_yearly_low": gaps.iloc[0].low_5pct * 10 * 12,
        "gap_vs_strict_yearly_high": gaps.iloc[0].high_95pct * 10 * 12,
    }
    pd.Series(headline, name="value").to_csv(RES / "headline_numbers.csv", index_label="metric")
    for k, v in headline.items():
        print(f"{k:45s} {v:,.4f}")


if __name__ == "__main__":
    main()

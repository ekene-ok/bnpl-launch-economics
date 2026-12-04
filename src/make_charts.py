"""README charts in the portfolio chart style: one message per chart, one highlight colour, direct labels.
Run twice for light and dark: python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
OUT.mkdir(exist_ok=True)
HL = b.PROJECT["bnpl-launch-economics"]
SRC = "made-up data, 60,000 applications over Marlow Pay's first six months in Australia, loans followed 12 months"
h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"]

# Chart 1: the middle rule earns the most per application
rt = pd.read_csv(RES / "rule_test.csv").set_index("arm")
order = ["Strict", "Middle", "Loose"]
cut = {"Strict": "4%", "Middle": "7%", "Loose": "12%"}
vals = [rt.loc[a, "profit_per_1000_apps"] for a in order]
subs = [f"Approves {rt.loc[a, 'approval_rate']:.0%} (risk under {cut[a]})" for a in order]
fig, ax = b.chart(height=3.9, label_in=2.15)
b.hbar(ax, order, vals, {1}, lambda v: f"${v:,.0f}", HL, sublabels=subs, room=0.35)
b.titles(fig, "The middle approval rule made the most money per application",
         "Profit per 1,000 applications after losses, by the approval rule each applicant was given")
b.credit(fig, SRC)
b.note_after(ax, f"${vals[1]:,.0f}", f"{h['middle_vs_strict_pct']:.0%} more than strict")
b.save(fig, OUT / "01_profit_by_rule.png")

# Chart 2: the home-market score misses badly for thin-file customers
be = pd.read_csv(RES / "band_economics.csv")
thin = be[be.thin_file].set_index("band").loc[["A", "B", "C", "D"]]
labels = ["Lowest risk", "Low risk", "Middle risk", "Higher risk"]
fig, ax = b.chart(height=4.4, label_in=1.35, right_in=0.4)
b.paired_hbar(ax, labels, list(thin.predicted_default_rate * 100), list(thin.actual_default_rate * 100), {2, 3},
              lambda v: f"{v:.1f}%", HL, names=("Score said", "Actual"))
b.titles(fig, "For newcomers to credit, defaults ran about twice what the score said",
         "Share of loans that defaulted, customers with little local credit history, by risk group")
b.credit(fig, SRC)
b.save(fig, OUT / "02_score_vs_actual_thin_file.png")

# Chart 3: a missed first payment is an early warning
sig = pd.read_csv(RES / "first_payment_signal.csv").set_index("missed_first_payment")
vals = [sig.loc[True, "default_rate"] * 100, sig.loc[False, "default_rate"] * 100]
fig, ax = b.chart(height=3.3, label_in=1.9)
b.hbar(ax, ["Missed first payment", "Paid first payment"], vals, {0}, lambda v: f"{v:.0f}%", HL, room=0.25)
b.titles(fig, "A missed first payment warns of a default months ahead",
         "Share of loans that defaulted within 12 months, by what happened at the first payment")
b.credit(fig, SRC)
b.note_after(ax, f"{vals[0]:.0f}%", f"{h['missed_first_times_more_likely']:.0f} times as likely")
b.save(fig, OUT / "03_first_payment_signal.png")
print("charts saved")

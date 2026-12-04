"""Run: python -m pytest tests"""
from pathlib import Path
import subprocess
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import generate_data


def test_band_edges():
    assert [generate_data.band_of(s) for s in [0.01, 0.03, 0.05, 0.1, 0.2]] == list("ABCDE")


def test_pipeline_reproduces_headline_numbers():
    subprocess.run([sys.executable, "src/generate_data.py"], cwd=ROOT, check=True, capture_output=True)
    subprocess.run([sys.executable, "src/run_analysis.py"], cwd=ROOT, check=True, capture_output=True)
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    assert int(h["applications"]) == 60_000
    assert int(h["loans"]) == 39_623
    assert round(h["profit_per_1000_middle"]) == 9_958
    assert round(h["middle_vs_strict_pct"], 3) == 0.289


def test_middle_rule_wins_in_both_halves():
    p = pd.read_csv(ROOT / "results" / "rule_by_period.csv")
    for _, g in p.groupby("launch_period"):
        assert g.set_index("arm").profit_per_1000_apps.idxmax() == "Middle"


def test_finds_the_planted_score_gap():
    """The data plants a 2.0x default rate for thin-file customers and 1.1x for the rest."""
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    assert 1.85 < h["thin_actual_vs_predicted"] < 2.15
    assert 1.0 < h["established_actual_vs_predicted"] < 1.25

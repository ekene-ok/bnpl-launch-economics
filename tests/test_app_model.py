"""The live simulator (docs/model.js) works out average results directly. Check it lands close to
the 60,000-applicant test for each approval rule. Needs Node.js; skipped without it."""
from pathlib import Path
import json
import shutil
import subprocess

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_simulator_matches_the_test():
    script = (f'import {{ simulate, sweep }} from "{(ROOT / "docs" / "model.js").as_uri()}";'
              'const r = {}; for (const [k, c] of [["Strict", .04], ["Middle", .07], ["Loose", .12]]) r[k] = simulate({cutoff: c});'
              'r.best = sweep({}).best.cutoff; console.log(JSON.stringify(r));')
    out = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
    rt = pd.read_csv(ROOT / "results" / "rule_test.csv").set_index("arm")
    for arm in ["Strict", "Middle", "Loose"]:
        assert abs(out[arm]["profit"] / rt.loc[arm, "profit_per_1000_apps"] - 1) < 0.06
        assert abs(out[arm]["approvalRate"] - rt.loc[arm, "approval_rate"]) < 0.01
    assert out["best"] == 0.07

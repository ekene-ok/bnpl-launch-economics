"""Generate six months of made-up applications and loans for Marlow Pay's launch in Australia.

Marlow Pay is a fictional Canadian pay-over-time lender. For its first six months in Australia it
randomly assigned each applicant to one of three approval rules, then followed every loan for
twelve months. All data is synthetic and seeded, so every number in the README reproduces.

Planted effects (what the analysis should find):
- The home-market risk score is calibrated on Canadian customers. In Australia it underestimates
  losses, most of all for thin-file applicants (little local credit history): their true default
  rate is 2.0 times the score, against 1.1 times for everyone else
- Customers who go on to default usually miss their first payment (70%), while customers who
  repay rarely do (4%), so a first missed payment is an early warning visible within weeks
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
N_APPS = 60_000
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"

# Approval rules tested: approve when the home-market score (predicted 12-month default rate) is below the cutoff
ARMS = {"Strict": 0.04, "Middle": 0.07, "Loose": 0.12}
BANDS = [(0.00, 0.02, "A"), (0.02, 0.04, "B"), (0.04, 0.07, "C"), (0.07, 0.12, "D"), (0.12, 1.00, "E")]

# Score miscalibration in the new market (true default rate = score x factor)
CALIBRATION = {True: 2.0, False: 1.1}
THIN_FILE_SHARE = 0.40

# Products and economics (Australian dollars)
PAY_IN_4 = dict(share=0.62, mean_amount=190, fee_rate=0.055, apr=0.0, weeks=6)
MONTHLY = dict(fee_rate=0.03, apr=0.19, mean_amount=950)
FUNDING_RATE = 0.075            # yearly cost of the money lent
PROCESSING_PER_LOAN = 1.40      # payments, servicing and collections per loan
CREDIT_CHECK_PER_APP = 1.10     # bureau and fraud checks on every application
RECOVERY_RATE = 0.12            # share of a defaulted balance recovered by collections
MISS_FIRST_IF_DEFAULT, MISS_FIRST_IF_REPAID = 0.70, 0.04


def band_of(score):
    for lo, hi, name in BANDS:
        if lo <= score < hi:
            return name
    return "E"


def outstanding_share_at_default(product, rng, n):
    """Share of the original amount still owed when a customer stops paying."""
    if product == "Pay in 4":
        return rng.choice([1.0, 0.75, 0.5, 0.25], size=n, p=[0.15, 0.55, 0.2, 0.1])
    return rng.uniform(0.45, 0.95, size=n)


def generate(seed=SEED):
    rng = np.random.default_rng(seed)
    n = N_APPS
    app_day = np.sort(rng.integers(0, 182, size=n))
    dates = pd.Timestamp("2026-07-01") + pd.to_timedelta(app_day, unit="D")
    arm = rng.choice(list(ARMS), size=n)
    thin = rng.random(n) < THIN_FILE_SHARE
    # Home-market score: lognormal around 4.5%, a little higher for thin-file applicants
    score = np.clip(np.exp(rng.normal(np.log(0.045) + 0.15 * thin, 0.75, size=n)), 0.003, 0.6)
    band = np.array([band_of(s) for s in score])
    cutoff = np.array([ARMS[a] for a in arm])
    approved = score < cutoff

    df = pd.DataFrame({
        "app_id": np.arange(1, n + 1), "app_date": dates, "arm": arm, "thin_file": thin,
        "home_score": score.round(4), "band": band, "approved": approved,
        "credit_check_cost": CREDIT_CHECK_PER_APP,
    })

    loans = df[df.approved].copy()
    m = len(loans)
    is_p4 = rng.random(m) < PAY_IN_4["share"]
    loans["product"] = np.where(is_p4, "Pay in 4", "Monthly")
    amount = np.where(is_p4, rng.gamma(4, PAY_IN_4["mean_amount"] / 4, m), rng.gamma(3, MONTHLY["mean_amount"] / 3, m))
    loans["amount"] = np.clip(amount, 40, 4000).round(2)
    loans["term_months"] = np.where(is_p4, 1.5, rng.choice([6, 12], size=m, p=[0.45, 0.55]))

    true_p = np.clip(loans.home_score.to_numpy() * np.where(loans.thin_file, CALIBRATION[True], CALIBRATION[False]), 0, 0.95)
    defaulted = rng.random(m) < true_p
    loans["defaulted"] = defaulted
    loans["missed_first_payment"] = rng.random(m) < np.where(defaulted, MISS_FIRST_IF_DEFAULT, MISS_FIRST_IF_REPAID)

    a, t = loans.amount.to_numpy(), loans.term_months.to_numpy()
    fee = np.where(is_p4, PAY_IN_4["fee_rate"], MONTHLY["fee_rate"]) * a
    avg_balance = a * 0.55                                   # balance falls as instalments are paid
    paid_share = np.where(defaulted, rng.uniform(0.1, 0.5, m), 1.0)  # defaulters pay part of the interest
    interest = np.where(is_p4, 0.0, a * MONTHLY["apr"] * 0.55 * t / 12) * paid_share
    owed = np.zeros(m)
    for prod in ["Pay in 4", "Monthly"]:
        mask = (loans["product"] == prod).to_numpy() & defaulted
        owed[mask] = outstanding_share_at_default(prod, rng, mask.sum())
    loans["merchant_fee"] = fee.round(2)
    loans["interest"] = interest.round(2)
    loans["funding_cost"] = (avg_balance * FUNDING_RATE * t / 12).round(2)
    loans["processing_cost"] = PROCESSING_PER_LOAN
    loans["loss"] = (a * owed * (1 - RECOVERY_RATE)).round(2)

    cols = ["product", "amount", "term_months", "merchant_fee", "interest", "funding_cost", "processing_cost",
            "loss", "missed_first_payment", "defaulted"]
    df = df.merge(loans[["app_id"] + cols], on="app_id", how="left")
    return df


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    d = generate()
    apps = d[["app_id", "app_date", "arm", "thin_file", "home_score", "band", "approved", "credit_check_cost"]]
    loans = d[d.approved][["app_id", "product", "amount", "term_months", "merchant_fee", "interest", "funding_cost",
                           "processing_cost", "loss", "missed_first_payment", "defaulted"]]
    apps.to_csv(OUT / "applications.csv", index=False)
    loans.to_csv(OUT / "loans.csv", index=False)
    print(f"{len(apps):,} applications, {len(loans):,} loans written to {OUT}")

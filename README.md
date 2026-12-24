# Who should a pay-over-time lender approve when it launches in a new country?

**In one line:** the middle of three approval rules made 29% more profit per application than the strictest. And if someone misses their first payment, that's your warning, months before most losses show up.

**Try it:** [the live simulator](https://ekene-ok.github.io/bnpl-launch-economics/) lets you change the approval rule and the assumptions.

Marlow Pay is a made-up Canadian company that lets shoppers split a purchase into smaller payments. In its first six months in Australia, 60,000 people applied, and each one was randomly given one of three approval rules. I followed every loan for a year to see which rule made the most money.

## What I found

- **The middle rule won.** It approved 69% of applicants. It made 29% more per application than the strict rule and 25% more than the loose one, in both halves of the test
- **Lending more made less.** The loose rule lent 28% more, but losses went from 3.3% to 4.4% of every dollar lent
- **The Canadian score got newcomers wrong.** For people with little credit history in Australia, defaults were twice what the score said. The middle-risk ones earned nothing
- **Watch the first payment.** When someone missed it, 53% of those loans defaulted, compared to 2% of the rest. They caused 67% of all losses

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_profit_by_rule_dark.png">
  <img alt="The middle approval rule made the most money per application" src="charts/01_profit_by_rule.png">
</picture>

**How to read it:** each bar is the profit from 1,000 applicants given that rule. The middle rule approves people whose predicted risk of not paying is under 7%.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_first_payment_signal_dark.png">
  <img alt="A missed first payment warns of a default months ahead" src="charts/03_first_payment_signal.png">
</picture>

**How to read it:** each bar is the share of loans that later defaulted, split by the first payment.

## What I'd do

1. **Go with the middle rule** and approve when the predicted risk is under 7%
2. **Keep newcomers on the strict rule** until the score is rebuilt on Australian loans. You give up 17% of loans, but those earned nothing
3. **Look at first payments in the [weekly review](docs/weekly_launch_review.md).** If more than 10% of a group misses theirs two weeks in a row, that group is likely losing money

## Why it matters

At 10,000 applications a month, the middle rule makes about \$268K more a year than the strict one (likely \$122K to \$420K). If you wait a year for losses to show up, you've spent that year lending to groups that lose money.

## Words used here

- **Default:** the customer stops paying and the loan is written off
- **Risk score:** the estimated chance a customer defaults, built on Canadian customers
- **Newcomer:** someone with few records at Australian credit bureaus
- **Profit:** fees and interest, minus funding, servicing, credit checks and losses, before marketing and overheads

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/generate_data.py` (seed 2026) writes 60,000 synthetic applications from July to December 2026 and 39,623 loans, all in Australian dollars. Each applicant has a home-market risk score (a predicted 12-month default rate, lognormal around 4.5%), a thin-file flag (40% of applicants) and a randomly assigned approval rule:

| Rule | Approves when the score is under |
|---|---|
| Strict | 4% |
| Middle | 7% |
| Loose | 12% |

Two products: Pay in 4 (62% of loans, interest-free over six weeks, 5.5% merchant fee) and monthly instalments (6 or 12 months, 19% APR, 3% merchant fee). Funding costs 7.5% a year on the average balance, servicing \$1.40 per loan, credit checks \$1.10 per application, and collections recover 12% of a defaulted balance.

**Planted effects:**
- True default rate = score x 2.0 for thin-file applicants and x 1.1 for everyone else
- 70% of customers who default miss their first payment, against 4% of customers who repay

### Method

1. `sql/00_views.sql` joins applications to loans and computes profit per loan (fees plus interest minus funding, servicing and loss)
2. `sql/01_rule_test.sql` compares the three randomized arms per 1,000 applications, so credit check costs on declined applicants count
3. `src/run_analysis.py` bootstraps the gap between arms (2,000 resamples, 90% range) and checks the winner in both halves of the test (`sql/04_rule_by_period.sql`)
4. `sql/02_band_economics.sql` and `sql/05_calibration_by_history.sql` compare predicted and actual default rates by risk band and credit history
5. The early-warning trigger fits default rate on first-payment miss rate across the eight band and history groups (linear fit), then inverts it at each group's break-even default rate (profit before losses divided by loss per default)

### Results

| Rule | Approval rate | Loss rate | Profit per 1,000 applications |
|---|---|---|---|
| Strict | 40.7% | 2.3% | \$7,724 |
| Middle | 69.1% | 3.3% | \$9,958 |
| Loose | 88.6% | 4.4% | \$7,952 |

| Comparison | Gap per 1,000 applications | 90% range |
|---|---|---|
| Middle minus Strict | \$2,234 | \$1,013 to \$3,503 |
| Middle minus Loose | \$2,006 | \$350 to \$3,876 |

| Launch period | Strict | Middle | Loose |
|---|---|---|---|
| Months 1 to 3 | \$8,211 | \$10,247 | \$7,790 |
| Months 4 to 6 | \$7,226 | \$9,657 | \$8,115 |

| Credit history | Loans | Score said | Actual | Actual vs score |
|---|---|---|---|---|
| Established | 24,610 | 3.9% | 4.4% | 1.14x |
| Little local history | 15,013 | 4.2% | 8.4% | 2.02x |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_score_vs_actual_thin_file_dark.png">
  <img alt="For newcomers to credit, defaults ran about twice what the score said" src="charts/02_score_vs_actual_thin_file.png">
</picture>

Profit per loan by group (`results/band_triggers.csv`): established customers stay profitable through band C (\$13.75 per loan) and break even in band D (\$0.95). Thin-file customers break even in band C (-\$0.87) and lose \$24.60 a loan in band D. The break-even default rate for the middle-rule book is 11.2%, which maps to a first-payment miss rate of about 10.8%.

### What would change the answer

- **Higher funding costs** shrink the profit before losses and move break-even toward the strict rule
- **A recalibrated score** would let newcomers back in where they earn money, and could favour a looser rule overall
- **Longer loans** reveal losses later, so the first-payment signal should be checked against 30-day and 60-day delinquency once those loans age

### Limitations

- The data is synthetic, with the effects planted at known rates, so it shows the method works and not what Australian customers will do
- Profit is contribution before marketing, staff and overheads
- The thin-file restriction is estimated from groups inside the test, not tested on its own; a follow-up test would confirm it

### How to run it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/run_analysis.py
python src/make_charts.py && CHART_THEME=dark python src/make_charts.py
python -m pytest tests
```

To open the simulator locally, run `python -m http.server` inside `docs/` and visit http://localhost:8000.

### Repo contents

| Path | What it holds |
|---|---|
| `src/generate_data.py` | Seeded synthetic applications and loans |
| `sql/` | DuckDB queries, numbered in order |
| `src/run_analysis.py` | Runs the queries, bootstrap ranges and the early-warning trigger |
| `src/make_charts.py`, `src/brand_style.py` | Charts in light and dark |
| `results/` | Every number in this README |
| `docs/index.html`, `docs/page.js`, `docs/model.js` | The live simulator (GitHub Pages), which works out average results directly from the same assumptions |
| `index.html` | Sends visitors from the site root to the simulator |
| `docs/weekly_launch_review.md` | The weekly metric review for a new market |
| `tests/` | Checks that the pipeline reproduces the headline numbers |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest, and plain HTML, CSS and JavaScript for the simulator

</details>

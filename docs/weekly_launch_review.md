# Weekly launch review: what to look at in a new market

A 30-minute weekly review for the first year in a new country, with the Growth, Risk, Finance and Operations leads. Losses take up to a year to show in full, so this review leans on early signals that show up in weeks.

## The scorecard (one page, same order every week)

| Question | Metric | Why it is here |
|---|---|---|
| Are people applying? | Applications, and the share with little local credit history | Newcomers to credit are where the home-market score misses most |
| Are we saying yes to the right people? | Approval rate by risk band and credit history | Shows whether the mix is drifting toward groups that earn less |
| Is the money working? | Amount lent, revenue per loan (merchant fee plus interest) | Growth that earns less per loan can hide behind a rising total |
| Are early payments landing? | First-payment miss rate by risk band and credit history | The earliest warning of future losses (see trigger below) |
| Are losses where we expected? | Loss rate on loans old enough to judge, actual against predicted | Confirms or corrects the early signal as loans age |
| Is each group paying its way? | Profit per loan by risk band and credit history | The number the approval rule is set on |

## The trigger

In the launch test, a group of loans stopped making money once its default rate passed about **11%**. Across risk bands, the default rate rose in step with the first-payment miss rate, which puts the break-even miss rate at about **10% to 11%** for most groups (see `results/band_triggers.csv`).

**Rule of thumb:** if any risk band and credit-history group misses its first payment more than **10%** of the time for **two weeks running**, raise it in the review. Then either tighten the approval rule for that group or test a lower spending limit.

| Group in the test | First-payment miss rate | Profit per loan | Status |
|---|---|---|---|
| Lowest risk, established history | 4.7% | $28.88 | Clear |
| Middle risk, established history | 8.5% | $13.75 | Clear |
| Middle risk, little local history | 10.2% | -$0.87 | At the line |
| Higher risk, little local history | 15.0% | -$24.60 | Over the line |

## How the review runs

1. **Five minutes:** scorecard, read the same way every week. Anything that moved more than usual gets a name next to it
2. **Fifteen minutes:** one deep dive on the biggest change, with the owner bringing the cut of data that explains it
3. **Ten minutes:** decisions and owners (for example, tighten a group, start a test, or rebuild part of the score), logged with a date to check back

## What would change this trigger

- **New products or prices:** break-even moves with fees, interest and funding cost, so recompute it when any of them change
- **Collections changes:** better recovery raises the break-even default rate
- **A rebuilt local score:** once the score is calibrated on Australian loans, the actual against predicted check matters less and the trigger can be set per band

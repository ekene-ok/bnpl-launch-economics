// Expected-value version of the launch simulation in src/generate_data.py.
// The data script draws 60,000 applicants at random; this works out the average result directly,
// so the page can recalculate instantly as the settings change. tests/test_app_model.py checks
// that it lands close to the simulated test.

export const DEFAULTS = {
  cutoff: 0.07,            // highest predicted risk the lender approves
  newcomerRule: "same",    // "same", "strict" (4% cutoff) or "corrected" (adjust their score first)
  newcomerFactor: 2.0,     // actual default rate / score, for newcomers to local credit
  establishedFactor: 1.1,  // the same for customers with local credit history
  newcomerShare: 0.40,
  fundingRate: 0.075,      // yearly cost of the money lent
  recovery: 0.12,          // share of a defaulted balance collections get back
  appsPerMonth: 10000,
};

const P4 = { share: 0.62, amount: 190, fee: 0.055, months: 1.5, owedAtDefault: 0.6875 };
const MONTHLY = { amount: 950, fee: 0.03, apr: 0.19, months: 0.45 * 6 + 0.55 * 12, owedAtDefault: 0.70 };
const PROCESSING = 1.4, CREDIT_CHECK = 1.1, AVG_BALANCE = 0.55;
const MISS_IF_DEFAULT = 0.70, MISS_IF_REPAID = 0.04;
export const BANDS = [["Lowest risk", 0, 0.02], ["Low risk", 0.02, 0.04], ["Middle risk", 0.04, 0.07], ["Higher risk", 0.07, 0.12]];
export const STRICT = 0.04;
export const TRIGGER = 0.10;

// Normal CDF (Abramowitz and Stegun 7.1.26), accurate to about 1e-7
function phi(x) {
  const t = 1 / (1 + 0.3275911 * Math.abs(x) / Math.SQRT2);
  const y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t
    * Math.exp(-x * x / 2);
  return x >= 0 ? (1 + y) / 2 : (1 - y) / 2;
}

// Score distribution: lognormal, clipped to 0.3% to 60%, as in the data script
const LO = Math.log(0.003), HI = Math.log(0.6), N = 800;
function scoreBins(newcomer) {
  const mu = Math.log(0.045) + (newcomer ? 0.15 : 0), sd = 0.75, bins = [];
  for (let i = 0; i < N; i++) {
    const a = LO + (HI - LO) * i / N, b = LO + (HI - LO) * (i + 1) / N;
    let w = phi((b - mu) / sd) - phi((a - mu) / sd);
    if (i === 0) w += phi((LO - mu) / sd);
    if (i === N - 1) w += 1 - phi((HI - mu) / sd);
    bins.push([Math.exp((a + b) / 2), w]);
  }
  return bins;
}
const BINS = { true: scoreBins(true), false: scoreBins(false) };

// Expected profit and parts for one approved loan with true default rate p
export function loanEconomics(p, s) {
  const pay4 = {
    revenue: P4.fee * P4.amount,
    funding: P4.amount * AVG_BALANCE * s.fundingRate * P4.months / 12,
    loss: p * P4.amount * P4.owedAtDefault * (1 - s.recovery),
    amount: P4.amount,
  };
  const monthly = {
    revenue: MONTHLY.fee * MONTHLY.amount
      + MONTHLY.amount * MONTHLY.apr * AVG_BALANCE * MONTHLY.months / 12 * (1 - 0.7 * p),
    funding: MONTHLY.amount * AVG_BALANCE * s.fundingRate * MONTHLY.months / 12,
    loss: p * MONTHLY.amount * MONTHLY.owedAtDefault * (1 - s.recovery),
    amount: MONTHLY.amount,
  };
  const mix = (k) => P4.share * pay4[k] + (1 - P4.share) * monthly[k];
  const revenue = mix("revenue"), funding = mix("funding"), loss = mix("loss");
  return { revenue, funding, loss, amount: mix("amount"), profit: revenue - funding - PROCESSING - loss };
}

function cutoffFor(newcomer, s) {
  if (!newcomer || s.newcomerRule === "same") return s.cutoff;
  if (s.newcomerRule === "strict") return Math.min(s.cutoff, STRICT);
  return s.cutoff * s.establishedFactor / s.newcomerFactor;   // "corrected": judge them on their adjusted risk
}

// Results per 1,000 applications for a full set of settings
export function simulate(settings) {
  const s = { ...DEFAULTS, ...settings };
  const out = { approved: 0, defaults: 0, lent: 0, losses: 0, profit: -1000 * CREDIT_CHECK, newcomerMiss: 0, newcomerLoans: 0 };
  for (const newcomer of [true, false]) {
    const share = newcomer ? s.newcomerShare : 1 - s.newcomerShare;
    const factor = newcomer ? s.newcomerFactor : s.establishedFactor;
    const cut = cutoffFor(newcomer, s);
    for (const [score, w] of BINS[newcomer]) {
      if (score >= cut) continue;
      const p = Math.min(score * factor, 0.95), e = loanEconomics(p, s), n = 1000 * share * w;
      out.approved += n; out.defaults += n * p; out.lent += n * e.amount; out.losses += n * e.loss; out.profit += n * e.profit;
      if (newcomer) { out.newcomerLoans += n; out.newcomerMiss += n * (MISS_IF_DEFAULT * p + MISS_IF_REPAID * (1 - p)); }
    }
  }
  out.approvalRate = out.approved / 1000;
  out.lossRate = out.lent ? out.losses / out.lent : 0;
  out.newcomerMissRate = out.newcomerLoans ? out.newcomerMiss / out.newcomerLoans : 0;
  out.yearlyProfit = out.profit / 1000 * s.appsPerMonth * 12;
  return out;
}

// Average profit per loan for each risk band and credit history, plus whether the rule approves it
export function groups(settings) {
  const s = { ...DEFAULTS, ...settings }, rows = [];
  for (const newcomer of [false, true]) {
    const factor = newcomer ? s.newcomerFactor : s.establishedFactor, cut = cutoffFor(newcomer, s);
    for (const [name, lo, hi] of BANDS) {
      let w = 0, profit = 0, miss = 0, approvedW = 0;
      for (const [score, wt] of BINS[newcomer]) {
        if (score < lo || score >= hi) continue;
        const p = Math.min(score * factor, 0.95);
        w += wt; profit += wt * loanEconomics(p, s).profit; miss += wt * (MISS_IF_DEFAULT * p + MISS_IF_REPAID * (1 - p));
        if (score < cut) approvedW += wt;
      }
      rows.push({ name, newcomer, profitPerLoan: profit / w, missRate: miss / w, approvedShare: approvedW / w });
    }
  }
  return rows;
}

// Profit per 1,000 applications across cutoffs from 1% to 15%, and the best one
export function sweep(settings) {
  const pts = [];
  for (let c = 0.01; c <= 0.1501; c += 0.005) pts.push({ cutoff: +c.toFixed(4), profit: simulate({ ...settings, cutoff: c }).profit });
  const best = pts.reduce((a, b) => (b.profit > a.profit ? b : a));
  return { pts, best };
}

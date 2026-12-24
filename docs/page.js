import { DEFAULTS, simulate, groups, sweep, TRIGGER } from "./model.js";

const $ = id => document.getElementById(id);
const money = v => (v < 0 ? "-$" : "$") + Math.abs(Math.round(v)).toLocaleString("en-US");
const short = v => { const a = Math.abs(v), s = v < 0 ? "-$" : "$"; return a >= 1e6 ? `${s}${(a / 1e6).toFixed(2)}M` : a >= 1e3 ? `${s}${Math.round(a / 1e3)}K` : `${s}${Math.round(a)}`; };
const pct = (v, d = 0) => (v * 100).toFixed(d).replace(/\.0$/, "") + "%";
// Sliders show percentages, and the model takes shares: [multiplier, format]
const SLIDERS = {
  cutoff: [100, v => pct(v, 1)], newcomerFactor: [1, v => v.toFixed(1) + " times"], newcomerShare: [100, v => pct(v)],
  fundingRate: [100, v => pct(v, 1)], recovery: [100, v => pct(v)], appsPerMonth: [1, v => Math.round(v).toLocaleString("en-US")],
};
const SCENARIOS = {
  "As tested": {},
  "Lending costs more": { fundingRate: 0.11 },
  "Score rebuilt for Australia": { newcomerFactor: 1.1 },
  "Tougher market": { newcomerFactor: 2.5, newcomerShare: 0.55, recovery: 0.08 },
};
const RULES = { "Same as everyone": "same", "Stricter (under 4%)": "strict", "Correct their score first": "corrected" };
const radios = (id, list) => $(id).innerHTML = Object.keys(list).map((t, i) => `<label><input type="radio" name="${id}" value="${t}"${i ? "" : " checked"}><span>${t}</span></label>`).join("");
radios("scen", SCENARIOS); radios("rule", RULES);
$("crowd").innerHTML = '<svg viewBox="0 0 24 30" aria-hidden="true"><use href="#pe"/></svg>'.repeat(100);
let state = { ...DEFAULTS };

function draw() {
  for (const [k, [mult, show]] of Object.entries(SLIDERS)) { $(k).value = state[k] * mult; $("o-" + k).textContent = show(state[k]); }
  const same = (a, b) => a === b || (typeof a === "number" && Math.abs(a - b) < 1e-9);
  document.querySelectorAll("[name=scen]").forEach(e => { const s = { ...DEFAULTS, ...SCENARIOS[e.value] }; e.checked = Object.keys(DEFAULTS).every(k => same(state[k], s[k])); });
  document.querySelectorAll("[name=rule]").forEach(e => e.checked = RULES[e.value] === state.newcomerRule);

  const r = simulate(state), { pts, best } = sweep(state), g = groups(state), gain = best.profit - r.profit, atBest = gain < 20, you = pct(state.cutoff, 1);
  $("big").textContent = r.profit < 0 ? "This setup loses money." : atBest ? `${you} is the best cutoff here.` : `Move the cutoff to ${pct(best.cutoff, 1)}.`;
  $("why").textContent = (r.profit < 0 ? `You lose ${money(-r.profit)}` : `You earn ${money(r.profit)}`) + ` for every 1,000 applications, or ${short(Math.abs(r.yearlyProfit))} a year.` +
    (atBest ? "" : best.profit <= 0 ? " No cutoff makes money with these assumptions." : ` A ${pct(best.cutoff, 1)} cutoff would earn ${money(gain)} more.`);

  const yes = Math.round(r.approvalRate * 100), bad = r.defaults / 10, badN = Math.min(yes, Math.round(bad));
  $("crowd").querySelectorAll("svg").forEach((s, i) => s.setAttribute("class", i < yes - badN ? "y" : i < yes ? "d" : ""));
  $("key").innerHTML = yes ? `Of every 100 people who apply, you approve ${yes}. ${badN ? `<b class="d">About ${badN} stop${badN === 1 ? "s" : ""} paying</b>` : "Fewer than 1 stops paying"}, which costs ${pct(r.lossRate, 1)} of every dollar you lend.` : "You approve almost nobody.";
  $("crowd").setAttribute("aria-label", `${yes} of 100 people approved, about ${badN} of them stop paying`);

  const losers = g.filter(x => x.approvedShare > 0.01 && x.profitPerLoan < 0), name = x => `${x.name.toLowerCase()} ${x.newcomer ? "newcomers" : "established customers"}`, notes = [];
  if (losers.length) notes.push(`you're losing money on ${losers.map(name).join(losers.length === 2 ? " and " : ", ").replace(/, ([^,]*)$/, " and $1")}`);
  if (r.newcomerMissRate > TRIGGER) notes.push(`newcomers will miss ${pct(r.newcomerMissRate, 1)} of first payments, over the 10% warning line`);
  $("watch").hidden = !notes.length;
  $("watch").innerHTML = notes.length ? `<b>Watch out:</b> ${notes.join(". Also, ")}.` : "";
  $("miss").textContent = r.newcomerLoans ? `With your settings, newcomers would miss about ${pct(r.newcomerMissRate, 1)} of first payments` : "With your settings, no newcomers are approved";

  $("c1t").textContent = Math.abs(best.cutoff - state.cutoff) < 0.003 ? `Profit peaks right at your ${you} cutoff` : atBest ? `Your ${you} cutoff is almost at the peak` : `Profit peaks at ${pct(best.cutoff, 1)}, and you're at ${you}`;
  chart(pts, best, r);
  $("c2t").textContent = losers.length === 0 ? "Every group you approve makes money" : losers.length === 1 ? "One group you approve loses money" : `${losers.length} groups you approve lose money`;
  const lo = Math.min(0, ...g.map(x => x.profitPerLoan)), hi = Math.max(0, ...g.map(x => x.profitPerLoan)), span = hi - lo || 1;
  for (const nc of [0, 1]) $("g" + nc).innerHTML = g.filter(x => +x.newcomer === nc).map(x => {
    const v = x.profitPerLoan, on = x.approvedShare > 0.01, w = Math.abs(v) / span * 100, left = (v < 0 ? v - lo : -lo) / span * 100;
    return `<div class="row${on ? v < 0 ? " lose" : "" : " no"}"><span class="n">${x.name}</span><span class="v">${on ? "" : "Declined, "}${v < 0 ? (on ? "Loses " : "would lose ") + money(-v) : (on ? "" : "would earn ") + money(v)}</span><span class="bar"><i style="left:${left}%;width:${w}%"></i></span></div>`;
  }).join("");
}
function chart(pts, best, r) {
  const W = $("chart").clientWidth, H = 320, L = 0, R = W - 6, T = 44, B = H - 52, ys = pts.map(p => p.profit), lo = Math.min(0, ...ys), hi = Math.max(1, ...ys) * 1.04;
  const X = c => L + (c - 0.01) / 0.14 * (R - L), Y = v => T + (hi - v) / (hi - lo) * (B - T), cx = X(state.cutoff), cy = Y(r.profit), bx = X(best.cutoff), by = Y(best.profit), far = best.profit - r.profit >= 20;
  const side = x => x < 130 ? "start" : x > W - 130 ? "end" : "middle", ticks = W < 500 ? [0.01, 0.05, 0.1, 0.15] : [0.01, 0.03, 0.05, 0.07, 0.1, 0.12, 0.15];
  const left = cx < bx || cx < 130, close = far && Math.abs(bx - cx) < 230, dir = bx < cx ? 1 : -1;
  $("chart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Profit for every 1,000 applications is highest at a ${pct(best.cutoff, 1)} cutoff">
<path d="M${L} ${Y(0)}H${R}" stroke="#cfc7b6" stroke-width="1.5"/>${lo < 0 ? `<text x="${R}" y="${Y(0) - 8}" text-anchor="end">Break even</text>` : ""}
<path d="${pts.map((p, i) => (i ? "L" : "M") + X(p.cutoff).toFixed(1) + " " + Y(p.profit).toFixed(1)).join("")}" fill="none" stroke="#a99f8b" stroke-width="4" stroke-linejoin="round"/>
<path d="M${cx} ${cy}V${B}" stroke="var(--accent)" stroke-width="2" stroke-dasharray="4 4"/>
${far ? `<circle cx="${bx}" cy="${by}" r="7" fill="#fff" stroke="#645d50" stroke-width="3"/><text x="${bx}" y="${by - 18}" text-anchor="${close ? (dir > 0 ? (bx < 130 ? "start" : "end") : (bx > W - 130 ? "end" : "start")) : side(bx)}">Best: ${money(best.profit)}</text>` : ""}
<circle cx="${cx}" cy="${cy}" r="10" fill="var(--accent)" stroke="#fff" stroke-width="3"/>
<text class="y" x="${far ? cx + (left ? 18 : -18) : cx}" y="${far && cy + 32 < B - 8 ? cy + 32 : cy - 22}" text-anchor="${far ? (left ? "start" : "end") : side(cx)}">You: ${money(r.profit)}</text>
${ticks.map((t, i) => `<text x="${X(t)}" y="${B + 24}" text-anchor="${i === 0 ? "start" : i === ticks.length - 1 ? "end" : "middle"}">${pct(t)}</text>`).join("")}<text x="${W / 2}" y="${H - 4}" text-anchor="middle">Approve anyone under this risk</text></svg>`;
}
document.addEventListener("input", e => {
  if (e.target.name === "scen") state = { ...DEFAULTS, ...SCENARIOS[e.target.value] };
  else if (e.target.name === "rule") state.newcomerRule = RULES[e.target.value];
  else state[e.target.id] = +e.target.value / SLIDERS[e.target.id][0];
  draw();
});
addEventListener("resize", draw);
draw();
document.documentElement.classList.remove("wait");

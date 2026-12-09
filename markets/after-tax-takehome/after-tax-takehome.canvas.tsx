import {
  Page, Section, Text, Grid, Metrics, Segmented, Select, Button, Table, Bars, LineChart, StackedBars,
  BulletList, Callout, LinkCards, TableOfContents, Equation, useGrokTheme, useState, useMemo, useRef,
  type MouseEvent, type ChangeEvent, type CSSProperties,
} from "grok/canvas";

type Br = number[][];
interface St {
  n: string; bs?: Br; bm?: Br; sd?: number[]; ex?: number[]; cr?: number[]; crMax?: number[];
  pr: number; st: number; la?: number; lc?: [string, number, number?]; pay?: [number, number, string][];
}
const S = (...a: number[]): Br => { const r: Br = []; for (let i = 0; i < a.length; i += 2) r.push([a[i], a[i + 1]]); return r; };

// State data: brackets [threshold, rate%], std deduction [single, MFJ], exemption, credits, property tax %, sales tax %,
// local income tax (state avg % of AGI; largest city), employee payroll programs [rate%, wage cap (0 = none), name].
const D: Record<string, St> = {
  AL: { n: "Alabama", bs: S(0, 2, 500, 4, 3000, 5), bm: S(0, 2, 1000, 4, 6000, 5), sd: [3000, 8500], ex: [1500, 3000], pr: 0.37, st: 9.46, la: 0.07, lc: ["Birmingham", 1] },
  AK: { n: "Alaska", pr: 0.94, st: 1.82, pay: [[0.5, 51700, "UI"]] },
  AZ: { n: "Arizona", bs: S(0, 2.5), sd: [8350, 16700], pr: 0.48, st: 8.52 },
  AR: { n: "Arkansas", bs: S(0, 2, 4600, 3.9), sd: [2470, 4940], cr: [29, 58], pr: 0.56, st: 9.46 },
  CA: { n: "California", bs: S(0, 1, 11079, 2, 26264, 4, 41452, 6, 57542, 8, 72724, 9.3, 371479, 10.3, 445771, 11.3, 742953, 12.3, 1000000, 13.3), bm: S(0, 1, 22158, 2, 52528, 4, 82904, 6, 115084, 8, 145448, 9.3, 742958, 10.3, 891542, 11.3, 1000000, 12.3, 1485906, 13.3), sd: [5540, 11080], cr: [153, 306], pr: 0.70, st: 8.99, pay: [[1.3, 0, "SDI"]] },
  CO: { n: "Colorado", bs: S(0, 4.4), sd: [16100, 32200], pr: 0.50, st: 7.89, pay: [[0.44, 184500, "FAMLI"]], lc: ["Denver", 0, 69] },
  CT: { n: "Connecticut", bs: S(0, 2, 10000, 4.5, 50000, 5.5, 100000, 6, 200000, 6.5, 250000, 6.9, 500000, 6.99), bm: S(0, 2, 20000, 4.5, 100000, 5.5, 200000, 6, 400000, 6.5, 500000, 6.9, 1000000, 6.99), ex: [15000, 24000], pr: 1.54, st: 6.35, pay: [[0.5, 184500, "PFML"]] },
  DE: { n: "Delaware", bs: S(0, 0, 2000, 2.2, 5000, 3.9, 10000, 4.8, 20000, 5.2, 25000, 5.55, 60000, 6.6), sd: [3250, 6500], cr: [110, 220], pr: 0.54, st: 0, pay: [[0.4, 184500, "PFML"]], lc: ["Wilmington", 1.25] },
  DC: { n: "District of Columbia", bs: S(0, 4, 10000, 6, 40000, 6.5, 60000, 8.5, 250000, 9.25, 500000, 9.75, 1000000, 10.75), sd: [16100, 32200], pr: 0.60, st: 6.0 },
  FL: { n: "Florida", pr: 0.78, st: 6.98 },
  GA: { n: "Georgia", bs: S(0, 5.19), sd: [12000, 24000], pr: 0.79, st: 7.49 },
  HI: { n: "Hawaii", bs: S(0, 1.4, 9600, 3.2, 14400, 5.5, 19200, 6.4, 24000, 6.8, 36000, 7.2, 48000, 7.6, 125000, 7.9, 175000, 8.25, 225000, 9, 275000, 10, 325000, 11), bm: S(0, 1.4, 19200, 3.2, 28800, 5.5, 38400, 6.4, 48000, 6.8, 72000, 7.2, 96000, 7.6, 250000, 7.9, 350000, 8.25, 450000, 9, 550000, 10, 650000, 11), sd: [4400, 8800], ex: [1144, 2288], pr: 0.29, st: 4.5, pay: [[0.5, 78000, "TDI"]] },
  ID: { n: "Idaho", bs: S(0, 0, 4811, 5.3), bm: S(0, 0, 9622, 5.3), sd: [16100, 32200], pr: 0.50, st: 6.03 },
  IL: { n: "Illinois", bs: S(0, 4.95), ex: [2925, 5850], pr: 1.88, st: 8.96 },
  IN: { n: "Indiana", bs: S(0, 2.95), ex: [1000, 2000], pr: 0.76, st: 7.0, la: 0.35, lc: ["Indianapolis", 2.02] },
  IA: { n: "Iowa", bs: S(0, 3.8), sd: [16100, 32200], cr: [40, 80], pr: 1.33, st: 6.94, la: 0.08 },
  KS: { n: "Kansas", bs: S(0, 5.2, 23000, 5.58), bm: S(0, 5.2, 46000, 5.58), sd: [3605, 8240], ex: [9160, 18320], pr: 1.21, st: 8.69 },
  KY: { n: "Kentucky", bs: S(0, 3.5), sd: [3360, 6720], pr: 0.74, st: 6.0, la: 0.93, lc: ["Louisville", 2.2] },
  LA: { n: "Louisiana", bs: S(0, 3), sd: [12875, 25750], pr: 0.55, st: 10.11 },
  ME: { n: "Maine", bs: S(0, 5.8, 27399, 6.75, 64849, 7.15), bm: S(0, 5.8, 54849, 6.75, 129749, 7.15), sd: [8350, 16700], ex: [5300, 10600], pr: 0.98, st: 5.5, pay: [[0.5, 184500, "PFML"]] },
  MD: { n: "Maryland", bs: S(0, 2, 1000, 3, 2000, 4, 3000, 4.75, 100000, 5, 125000, 5.25, 150000, 5.5, 250000, 5.75, 500000, 6.25, 1000000, 6.5), bm: S(0, 2, 1000, 3, 2000, 4, 3000, 4.75, 150000, 5, 175000, 5.25, 225000, 5.5, 300000, 5.75, 600000, 6.25, 1200000, 6.5), sd: [3350, 6700], ex: [3200, 6400], pr: 0.92, st: 6.0, la: 2.4, lc: ["Baltimore City", 3.2] },
  MA: { n: "Massachusetts", bs: S(0, 5, 1083150, 9), ex: [4400, 8800], pr: 1.00, st: 6.25, pay: [[0.46, 184500, "PFML"]] },
  MI: { n: "Michigan", bs: S(0, 4.25), ex: [5900, 11800], pr: 1.19, st: 6.0, la: 0.16, lc: ["Detroit", 2.4] },
  MN: { n: "Minnesota", bs: S(0, 5.35, 33310, 6.8, 109430, 7.85, 203150, 9.85), bm: S(0, 5.35, 48700, 6.8, 193480, 7.85, 337930, 9.85), sd: [15300, 30600], pr: 1.00, st: 8.14, pay: [[0.44, 184500, "PFML"]] },
  MS: { n: "Mississippi", bs: S(0, 0, 10000, 4), sd: [2300, 4600], ex: [6000, 12000], pr: 0.58, st: 7.06 },
  MO: { n: "Missouri", bs: S(0, 0, 1348, 2, 2696, 2.5, 4044, 3, 5392, 3.5, 6740, 4, 8088, 4.5, 9436, 4.7), sd: [16100, 32200], pr: 0.89, st: 8.44, la: 0.18, lc: ["Kansas City", 1] },
  MT: { n: "Montana", bs: S(0, 4.7, 47500, 5.65), bm: S(0, 4.7, 95000, 5.65), sd: [16100, 32200], pr: 0.61, st: 0 },
  NE: { n: "Nebraska", bs: S(0, 2.46, 4130, 3.51, 24760, 4.55), bm: S(0, 2.46, 8250, 3.51, 49530, 4.55), sd: [8850, 17700], cr: [176, 352], pr: 1.44, st: 6.98 },
  NV: { n: "Nevada", pr: 0.50, st: 8.24 },
  NH: { n: "New Hampshire", pr: 1.50, st: 0 },
  NJ: { n: "New Jersey", bs: S(0, 1.4, 20000, 1.75, 35000, 3.5, 40000, 5.53, 75000, 6.37, 500000, 8.97, 1000000, 10.75), bm: S(0, 1.4, 20000, 1.75, 50000, 2.45, 70000, 3.5, 80000, 5.53, 150000, 6.37, 500000, 8.97, 1000000, 10.75), ex: [1000, 2000], pr: 1.88, st: 6.6, pay: [[0.42, 171100, "TDI+FLI"], [0.425, 44800, "UI/WF"]] },
  NM: { n: "New Mexico", bs: S(0, 1.5, 5500, 3.2, 16500, 4.3, 33500, 4.7, 66500, 4.9, 210000, 5.9), bm: S(0, 1.5, 8000, 3.2, 25000, 4.3, 50000, 4.7, 100000, 4.9, 315000, 5.9), sd: [16100, 32200], pr: 0.63, st: 7.67 },
  NY: { n: "New York", bs: S(0, 3.9, 8500, 4.4, 11700, 5.15, 13900, 5.4, 80650, 5.9, 215400, 6.85, 1077550, 9.65, 5000000, 10.3, 25000000, 10.9), bm: S(0, 3.9, 17150, 4.4, 23600, 5.15, 27900, 5.4, 161550, 5.9, 323200, 6.85, 2155350, 9.65, 5000000, 10.3, 25000000, 10.9), sd: [8000, 16050], pr: 1.30, st: 8.54, la: 1.60, lc: ["New York City", 0] },
  NC: { n: "North Carolina", bs: S(0, 3.99), sd: [12750, 25500], pr: 0.66, st: 7.0 },
  ND: { n: "North Dakota", bs: S(0, 0, 48475, 1.95, 244825, 2.5), bm: S(0, 0, 80975, 1.95, 298075, 2.5), sd: [16100, 32200], pr: 0.92, st: 7.09 },
  OH: { n: "Ohio", bs: S(0, 0, 26050, 2.75), ex: [2400, 4800], pr: 1.36, st: 7.29, la: 1.2, lc: ["Columbus", 2.5] },
  OK: { n: "Oklahoma", bs: S(0, 0, 3750, 2.5, 4900, 3.5, 7200, 4.5), bm: S(0, 0, 7500, 2.5, 9800, 3.5, 14400, 4.5), sd: [6350, 12700], ex: [1000, 2000], pr: 0.79, st: 9.06 },
  OR: { n: "Oregon", bs: S(0, 4.75, 4550, 6.75, 11400, 8.75, 125000, 9.9), bm: S(0, 4.75, 9100, 6.75, 22800, 8.75, 250000, 9.9), sd: [2910, 5820], cr: [256, 512], crMax: [100000, 200000], pr: 0.81, st: 0, pay: [[0.6, 184500, "Paid Leave"], [0.1, 0, "Transit"]], la: 0.18, lc: ["Portland", 0] },
  PA: { n: "Pennsylvania", bs: S(0, 3.07), pr: 1.26, st: 6.34, pay: [[0.07, 0, "UC"]], la: 0.99, lc: ["Philadelphia", 3.74] },
  RI: { n: "Rhode Island", bs: S(0, 3.75, 82050, 4.75, 186450, 5.99), sd: [11200, 22400], ex: [5250, 10500], pr: 1.12, st: 7.0, pay: [[1.1, 100000, "TDI"]] },
  SC: { n: "South Carolina", bs: S(0, 0, 3640, 3, 18230, 6), sd: [8350, 16700], pr: 0.49, st: 7.49 },
  SD: { n: "South Dakota", pr: 1.00, st: 6.11 },
  TN: { n: "Tennessee", pr: 0.52, st: 9.61 },
  TX: { n: "Texas", pr: 1.40, st: 8.20 },
  UT: { n: "Utah", bs: S(0, 4.5), pr: 0.48, st: 7.42 },
  VT: { n: "Vermont", bs: S(0, 3.35, 49400, 6.6, 119700, 7.6, 249700, 8.75), bm: S(0, 3.35, 82500, 6.6, 199450, 7.6, 304000, 8.75), sd: [7650, 15300], ex: [5300, 10600], pr: 1.51, st: 6.39 },
  VA: { n: "Virginia", bs: S(0, 2, 3000, 3, 5000, 5, 17000, 5.75), sd: [8750, 17500], ex: [930, 1860], pr: 0.78, st: 5.77 },
  WA: { n: "Washington", pr: 0.75, st: 9.51, pay: [[0.807, 184500, "PFML"], [0.58, 0, "WA Cares"]] },
  WV: { n: "West Virginia", bs: S(0, 2.22, 10000, 2.96, 25000, 3.33, 40000, 4.44, 60000, 4.82), ex: [2000, 4000], pr: 0.51, st: 6.59 },
  WI: { n: "Wisconsin", bs: S(0, 3.5, 15110, 4.4, 51950, 5.3, 332720, 7.65), bm: S(0, 3.5, 20150, 4.4, 69260, 5.3, 443630, 7.65), sd: [13960, 25840], ex: [700, 1400], pr: 1.32, st: 5.72 },
  WY: { n: "Wyoming", pr: 0.53, st: 5.56 },
};

const NOTE: Record<string, string> = {
  AK: "No income or state sales tax; local sales taxes average 1.82%. Employees pay 0.5% unemployment insurance.",
  AL: "Lets you deduct federal income tax paid from state taxable income (modeled).",
  CA: "SDI is 1.3% of all wages with no cap. The 13.3% top rate includes the 1% mental health surcharge over $1M.",
  CO: "FAMLI premium 0.88% split with the employer. Denver's occupational privilege tax is in Largest city mode.",
  CT: "Personal exemption phases out by $45k (single). Tax-benefit recapture at higher incomes is approximated.",
  DE: "No sales tax. Wilmington's 1.25% wage tax is in Largest city mode.",
  FL: "No income tax.",
  HI: "Lowest property tax rate in the country. Hawaii TDI is capped at $7.50 a week.",
  IL: "Highest effective property tax rate (tied with NJ) and a flat 4.95% income tax.",
  MA: "4% surtax on income over $1,083,150 (9% top rate). PFML 0.46%.",
  MD: "County income taxes average 2.4% of AGI; Baltimore City is 3.2%. New 6.25% and 6.5% brackets since 2025.",
  MN: "Paid leave premiums started January 2026 (0.88%, employee up to half).",
  MO: "Allows a partial federal tax deduction at lower incomes (not modeled).",
  MS: "Rate falls to 4% in 2026 and is scheduled down to 3% by 2030.",
  MT: "No sales tax. Top rate cut to 5.65% in 2026.",
  NC: "Flat rate reaches 3.99% in 2026, the final scheduled step.",
  NH: "No wage income tax; the interest and dividends tax was repealed starting 2025. High property tax.",
  NJ: "Ties IL for the highest property tax rate. Employees also pay TDI, FLI and unemployment contributions.",
  NV: "No income tax.",
  NY: "Benefit recapture above $107,650 AGI is modeled. New York City residents add 3.078%–3.876% (Largest city mode).",
  OH: "Flat 2.75% above $26,050 from 2026. Most cities levy 1%–2.5% municipal income tax.",
  OK: "Brackets collapsed to three with a 4.5% top rate in 2026.",
  OR: "No sales tax. Deducts federal tax up to a cap; statewide 0.1% transit tax; Portland-area taxes on high earners.",
  PA: "Flat 3.07% with no deduction. Most localities levy a 1% earned income tax; Philadelphia is 3.74%.",
  RI: "TDI is 1.1% of the first $100,000 of wages.",
  SC: "Top rate cut to 6% through June 2026, then scheduled back to 6.2%.",
  SD: "No income tax.",
  TN: "No wage income tax; the Hall tax on interest and dividends ended in 2021. Highest combined sales tax after LA.",
  TX: "No income tax, but the seventh-highest property tax rate.",
  UT: "Taxpayer credit phases out quickly with income.",
  WA: "No wage income tax, but 7% capital gains tax (9% over $1M) on gains above $278,000, plus PFML and WA Cares payroll premiums.",
  WI: "The standard deduction phases out with income.",
  WY: "No income tax and low property and sales taxes.",
  DC: "Taxes like a state; top rate 10.75% over $1M.",
  LA: "Highest combined sales tax rate (10.11%); flat 3% income tax since 2025.",
};

const FED = { s: S(0, 10, 12400, 12, 50400, 22, 105700, 24, 201775, 32, 256225, 35, 640600, 37), m: S(0, 10, 24800, 12, 100800, 22, 211400, 24, 403550, 32, 512450, 35, 768700, 37), sd: [16100, 32200] };
const NYC = { s: S(0, 3.078, 12000, 3.762, 25000, 3.819, 50000, 3.876), m: S(0, 3.078, 21600, 3.762, 45000, 3.819, 90000, 3.876) };
const NO_WAGE_TAX = ["AK", "FL", "NV", "NH", "SD", "TN", "TX", "WA", "WY"];

function bt(b: Br, x: number): number {
  if (x <= 0) return 0;
  let t = 0;
  for (let i = 0; i < b.length; i++) {
    const lo = b[i][0], hi = i + 1 < b.length ? b[i + 1][0] : Infinity;
    if (x > lo) t += (Math.min(x, hi) - lo) * b[i][1] / 100;
  }
  return t;
}
function marg(b: Br, x: number): number { let k = 0; for (let i = 0; i < b.length; i++) if (x > b[i][0]) k = i; return k; }

type Loc = "off" | "avg" | "city";
interface Opt { inc: number; mfj: boolean; own: boolean; home: number; spend: number; loc: Loc }
interface Res { ab: string; n: string; fed: number; fica: number; st: number; loc: number; pay: number; prop: number; sales: number; sl: number; total: number; take: number; eff: number; rank: number }

function calc(ab: string, o: Opt): Res {
  const s = D[ab], w = o.inc, j = o.mfj ? 1 : 0;
  const fed = bt(o.mfj ? FED.m : FED.s, Math.max(0, w - FED.sd[j]));
  const fica = Math.min(w, 184500) * 0.062 + w * 0.0145 + Math.max(0, w - (o.mfj ? 250000 : 200000)) * 0.009;
  let st = 0;
  if (s.bs) {
    const b = o.mfj && s.bm ? s.bm : s.bs;
    let sd = s.sd ? s.sd[j] : 0, ex = s.ex ? s.ex[j] : 0, ded = 0;
    if (ab === "AL") {
      sd = j ? Math.max(5000, 8500 - 175 * Math.ceil(Math.max(0, w - 25999) / 500)) : Math.max(2500, 3000 - 25 * Math.ceil(Math.max(0, w - 25499) / 500));
      ded = fed;
    }
    if (ab === "IL" && w > (j ? 500000 : 250000)) ex = 0;
    if (ab === "CT") ex = Math.max(0, ex - 1000 * Math.ceil(Math.max(0, w - (j ? 48000 : 30000)) / 1000));
    if (ab === "MD") { const t = j ? [150000, 175000, 200000] : [100000, 125000, 150000]; ex = w <= t[0] ? ex : w <= t[1] ? ex / 2 : w <= t[2] ? ex / 4 : 0; }
    if (ab === "OH") ex = w > 500000 ? 0 : (w <= 40000 ? 2400 : w <= 80000 ? 2150 : 1900) * (j ? 2 : 1);
    if (ab === "WI") sd = j ? Math.max(0, 25840 - 0.19778 * Math.max(0, w - 29040)) : Math.max(0, 13960 - 0.12 * Math.max(0, w - 20130));
    if (ab === "OR") { const lo = j ? 250000 : 125000, hi = j ? 290000 : 145000; ded = Math.min(fed, 8500) * Math.max(0, Math.min(1, (hi - w) / (hi - lo))); }
    const ti = Math.max(0, w - sd - ex - ded);
    st = bt(b, ti);
    if (ab === "NY") {
      const thr = 107650;
      if (w > thr) {
        const k = marg(b, ti);
        if (k >= 4) {
          const rk = b[k][1] / 100, sk = b[k][0];
          const prev = k === 4 ? st : b[k - 1][1] / 100 * sk + rk * (ti - sk);
          const f = Math.min(1, (w - Math.max(sk, thr)) / 50000);
          st = prev + f * (rk * ti - prev);
        }
      }
    }
    if (ab === "CT") {
      const m = j ? 2 : 1;
      st += Math.min(200 * m, 20 * m * Math.ceil(Math.max(0, w - 56500 * m) / (5000 * m)))
        + Math.min(3150 * m, 90 * m * Math.ceil(Math.max(0, w - 200000 * m) / (5000 * m)))
        + Math.min(350 * m, 50 * m * Math.ceil(Math.max(0, w - 500000 * m) / (5000 * m)));
    }
    let cr = s.cr ? s.cr[j] : 0;
    if (s.crMax && w > s.crMax[j]) cr = 0;
    if (ab === "UT") cr = Math.max(0, 0.06 * FED.sd[j] - 0.013 * Math.max(0, w - (j ? 36426 : 18213)));
    st = Math.max(0, st - cr);
  }
  let loc = 0;
  if (o.loc === "avg" && s.la) loc = w * s.la / 100;
  if (o.loc === "city" && s.lc) {
    if (ab === "NY") loc = bt(o.mfj ? NYC.m : NYC.s, Math.max(0, w - (s.sd ? s.sd[j] : 0)));
    else if (ab === "OR") { const ti = Math.max(0, w - (s.sd ? s.sd[j] : 0)); loc = 0.025 * Math.max(0, ti - (j ? 200000 : 125000)) + 0.015 * Math.max(0, ti - (j ? 400000 : 250000)) + 35; }
    else loc = w * s.lc[1] / 100 + (s.lc[2] ?? 0);
  }
  let pay = 0;
  for (const p of s.pay ?? []) pay += (p[1] ? Math.min(w, p[1]) : w) * p[0] / 100;
  if (ab === "NY") pay = Math.min(411.91, w * 0.00432) + Math.min(31.2, w * 0.005);
  if (ab === "HI") pay = Math.min(390, w * 0.005);
  const prop = o.own ? o.home * s.pr / 100 : 0;
  const sales = w * o.spend / 100 * s.st / 100;
  const sl = st + loc + pay + prop + sales;
  const total = fed + fica + sl;
  return { ab, n: s.n, fed, fica, st, loc, pay, prop, sales, sl, total, take: w - total, eff: total / w, rank: 0 };
}
function calcAll(o: Opt): Res[] {
  const rows = Object.keys(D).map((ab: string) => calc(ab, o));
  const sorted = [...rows].sort((a: Res, b: Res) => b.take - a.take);
  sorted.forEach((r: Res, i: number) => { r.rank = i + 1; });
  return sorted;
}

const usd = (v: number): string => "$" + Math.round(v).toLocaleString("en-US");
const kusd = (v: number): string => v >= 1000000 ? "$" + (v / 1000000).toFixed(v % 1000000 === 0 ? 0 : 2) + "M" : "$" + Math.round(v / 1000) + "k";
const pct = (v: number, d = 1): string => (v * 100).toFixed(d) + "%";

function hx(c: string): number[] | null {
  const m = /^#([0-9a-f]{6})$/i.exec(c.trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
function ramp(stops: readonly string[], t: number): string {
  const tt = Math.max(0, Math.min(1, t)), p = tt * (stops.length - 1), i = Math.floor(p), f = p - i;
  const a = hx(stops[i]), b = hx(stops[Math.min(i + 1, stops.length - 1)]);
  if (!a || !b) return stops[Math.round(p)];
  const m = a.map((v: number, k: number) => Math.round(v + (b[k] - v) * f));
  return `rgb(${m[0]},${m[1]},${m[2]})`;
}
function inkOn(c: string): string {
  const m = /rgb\((\d+),(\d+),(\d+)\)/.exec(c);
  const v = m ? [+m[1], +m[2], +m[3]] : hx(c);
  if (!v) return "#111111";
  return (0.299 * v[0] + 0.587 * v[1] + 0.114 * v[2]) / 255 > 0.6 ? "#111111" : "#ffffff";
}

const PATHS: Record<string, string> = {
  DE: "M845,245L851,241L850,244L849,249L855,258L861,263L864,270L853,273Z",
  FL: "M794,604L800,598L805,600ZM711,469L714,475L766,471L770,476L769,466L780,466L787,486L795,500L806,514L807,522L820,544L823,554L824,575L822,574L822,583L820,586L807,590L801,578L792,575L785,563L778,557L766,543L771,533L765,530L767,534L765,537L762,533L764,517L759,505L755,505L746,498L740,491L732,487L727,487L726,492L723,492L714,501L707,500L706,494L696,488L689,486L681,486L664,490L666,486L665,481L660,477L661,474L694,471Z",
  GA: "M689,380L713,377L735,374L732,382L741,385L748,396L762,406L766,412L771,414L774,423L781,430L781,433L786,435L783,442L781,454L778,460L780,466L769,466L770,476L766,471L714,475L711,469L708,465L709,457L706,450L707,443L710,440L702,427Z",
  HI: "M305,584L310,578L310,573L322,578L326,584L332,589L329,593L317,598L314,603L309,600L309,594ZM292,558L294,555L306,561L305,564L299,566L297,561ZM284,558L289,560L286,562ZM279,554L280,551L291,553L288,555ZM258,543L265,540L271,549L262,549ZM226,533L231,528L235,529L236,534L230,536Z",
  ID: "M171,102L171,92L184,36L198,39L193,62L197,69L195,74L201,80L209,96L213,96L208,109L209,114L205,120L208,123L215,118L219,139L224,142L225,149L235,151L237,148L250,151L253,148L256,154L247,210L198,201L149,191L158,150L162,143L157,137L176,112Z",
  IL: "M576,265L577,259L581,258L584,248L581,245L582,241L593,236L596,231L596,224L592,222L587,215L634,212L634,217L640,230L645,284L643,288L647,298L638,317L639,320L637,323L639,327L632,330L632,337L624,334L621,340L619,340L614,333L614,326L598,313L601,298L595,296L591,297L590,290L578,280L576,273Z",
  IN: "M640,230L647,231L652,228L686,224L686,225L693,284L694,292L683,295L684,298L677,305L674,313L669,309L666,314L661,313L655,319L647,315L639,320L638,317L647,298L643,288L645,284Z",
  IA: "M491,195L516,195L549,194L576,193L579,199L577,202L580,211L587,215L592,222L596,224L596,231L593,236L582,241L581,245L584,248L581,258L577,259L576,265L571,260L545,261L521,262L502,262L499,245L496,240L497,234L494,230L491,218L488,212L491,204L488,195Z",
  KS: "M394,272L422,273L465,275L510,275L516,278L514,286L519,293L522,295L523,344L489,344L459,344L433,343L390,341Z",
  KY: "M621,340L624,334L632,337L632,330L639,327L637,323L639,320L647,315L655,319L661,313L666,314L669,309L674,313L677,305L684,298L683,295L694,292L693,284L699,283L704,290L710,290L714,293L721,292L727,288L733,295L734,302L741,311L747,313L741,320L735,325L733,330L729,334L720,339L704,341L672,343L645,346L641,345L641,350L617,351L620,349Z",
  LA: "M535,435L589,433L591,436L591,445L595,448L590,451L593,453L584,467L582,473L583,479L619,477L618,485L625,495L619,499L624,502L626,498L628,501L627,507L623,508L626,513L632,514L634,522L624,516L620,515L613,521L608,515L601,523L598,520L590,517L584,508L579,509L579,506L571,513L554,508L541,510L539,507L543,502L542,490L546,484L545,476L540,467L540,463L535,458Z",
  ME: "M910,150L905,145L891,102L895,103L894,99L900,86L898,83L900,74L899,67L906,48L909,48L912,52L923,46L930,50L939,80L945,80L946,87L952,88L957,95L953,99L950,106L947,104L944,110L939,114L937,110L936,118L931,110L930,123L918,131L913,138Z",
  MD: "M782,257L816,251L845,245L853,273L864,270L863,280L855,284L852,285L848,276L846,279L841,274L846,271L839,266L842,252L837,254L838,263L836,269L840,279L844,284L835,282L830,278L827,280L827,274L828,270L826,267L818,264L814,260L805,253L800,258L794,257L784,269Z",
  MA: "M918,188L921,184L925,187ZM871,168L884,165L903,161L909,155L914,158L909,166L917,171L922,178L929,175L931,177L920,183L918,179L913,186L911,183L910,182L905,176L899,178L871,184Z",
  MI: "M652,228L655,224L659,216L660,205L659,198L652,184L654,180L652,175L655,168L655,160L657,155L661,154L664,148L664,156L668,153L667,146L674,142L670,138L675,133L685,135L687,138L697,140L701,147L699,149L702,154L702,162L699,169L695,171L694,177L699,180L705,171L710,168L715,172L719,186L722,191L721,200L716,199L715,207L708,222L686,225L686,224ZM601,92L610,86L610,89L603,93ZM585,123L594,117L601,116L619,101L624,100L615,112L616,117L619,112L628,114L633,121L644,121L652,115L662,114L670,111L670,118L676,118L683,115L684,121L690,126L693,124L694,128L685,127L681,129L676,127L674,131L671,128L663,127L661,130L653,131L645,139L648,134L638,140L632,153L631,148L627,147L628,140L622,137L623,135L612,134L607,131L590,128Z",
  MN: "M479,71L511,71L511,62L516,64L520,77L531,79L532,81L540,78L551,82L553,87L555,84L563,87L566,91L577,86L578,89L588,88L596,91L582,98L559,119L560,121L556,122L556,136L551,139L548,147L551,150L550,154L549,166L564,175L565,178L572,182L576,187L576,193L549,194L516,195L491,195L491,154L484,147L489,140L489,131L486,123L485,102L481,89L481,78Z",
  MS: "M589,433L591,430L588,420L592,415L590,411L593,409L595,402L599,400L598,393L604,389L603,387L642,384L644,386L642,455L646,489L636,490L625,495L618,485L619,477L583,479L582,473L584,467L593,453L590,451L595,448L591,445L591,436Z",
  MO: "M502,262L521,262L545,261L571,260L576,265L576,273L578,280L590,290L591,297L595,296L601,298L598,313L614,326L614,333L619,340L621,340L620,349L617,351L616,351L615,352L612,363L600,364L605,357L604,352L550,355L523,355L523,344L522,295L519,293L514,286L516,278L510,275Z",
  MT: "M198,39L233,46L265,52L303,57L340,62L377,66L371,134L369,156L339,153L298,148L258,142L256,154L253,148L250,151L237,148L235,151L225,149L224,142L219,139L215,118L208,123L205,120L209,114L208,109L213,96L209,96L201,80L195,74L197,69L193,62Z",
  NE: "M365,201L404,204L457,206L466,212L467,210L476,210L487,215L491,218L494,230L497,234L496,240L499,245L502,262L510,275L465,275L422,273L394,272L395,249L361,247Z",
  NV: "M100,179L122,185L149,191L198,201L176,313L173,331L170,335L167,331L160,331L158,345L159,353L157,356L83,246Z",
  NH: "M886,111L887,105L891,102L905,145L910,150L909,155L903,161L884,165L882,163L881,146L883,133L882,128L888,122L886,117Z",
  NJ: "M849,246L850,244L851,241L861,231L854,226L850,221L850,214L855,204L870,209L869,216L869,217L867,221L871,222L873,237L870,247L865,257L863,254L859,254L849,246Z",
  NM: "M265,328L315,334L349,338L372,339L372,351L371,351L367,408L363,453L339,451L295,447L296,452L264,448L263,458L247,456Z",
  NY: "M768,200L776,192L780,186L775,176L784,172L796,170L800,172L809,169L817,162L819,161L815,150L815,146L820,141L829,128L832,124L858,118L859,127L862,134L861,140L864,149L867,150L871,168L871,184L874,201L874,208L877,208L891,204L895,200L900,202L886,213L872,219L869,216L870,209L855,204L850,202L847,197L841,192L800,201L769,206Z",
  NC: "M756,334L780,331L812,326L859,316L856,317L859,323L847,333L856,330L863,329L866,335L860,344L843,343L854,347L850,356L855,353L859,354L863,350L856,361L851,361L844,365L838,370L834,377L833,384L829,383L823,386L798,368L778,371L777,369L772,365L749,367L735,374L713,377L713,371L717,369L721,363L726,362L738,350L741,351L747,345L751,346L755,338Z",
  ND: "M377,66L404,68L445,70L479,71L481,78L481,89L485,102L486,123L489,131L489,140L460,139L412,137L371,134Z",
  OH: "M686,225L708,222L718,225L719,224L726,227L733,223L738,223L748,213L756,209L761,239L759,241L761,247L758,263L754,269L750,269L746,273L744,283L741,280L739,285L738,293L733,295L727,288L721,292L714,293L710,290L704,290L699,283L693,284Z",
  OK: "M372,339L390,341L433,343L459,344L489,344L523,344L523,355L527,381L526,421L520,418L512,413L499,415L492,420L485,415L481,414L476,419L467,413L463,416L462,413L454,409L452,411L438,404L429,403L424,398L426,354L372,351Z",
  OR: "M71,70L77,74L80,80L79,87L86,91L98,91L103,95L112,94L118,96L123,95L136,96L139,95L171,102L176,112L157,137L162,143L158,150L149,191L122,185L100,179L84,175L33,160L31,157L34,146L33,140L45,121L57,92L65,71Z",
  PA: "M756,209L768,200L769,206L800,201L841,192L847,197L850,202L855,204L850,214L850,221L854,226L861,231L851,241L845,245L816,251L782,257L765,260L761,239Z",
  RI: "M911,183L913,186L909,188ZM902,193L902,191L899,178L905,176L910,182L907,181L908,191Z",
  SC: "M735,374L749,367L772,365L777,369L778,371L798,368L823,386L816,392L814,404L801,419L792,424L793,427L786,435L781,433L781,430L774,423L771,414L766,412L762,406L748,396L741,385L732,382Z",
  SD: "M369,156L371,134L412,137L460,139L489,140L484,147L491,154L491,195L488,195L491,204L488,212L491,218L487,215L476,210L467,210L466,212L457,206L404,204L365,201Z",
  TN: "M612,363L615,352L616,351L617,351L641,350L641,345L645,346L672,343L704,341L720,339L756,334L755,338L751,346L747,345L741,351L738,350L726,362L721,363L717,369L713,371L713,377L689,380L642,384L603,387L607,383L605,378L613,367Z",
  TX: "M372,351L426,354L424,398L429,403L438,404L452,411L454,409L462,413L463,416L467,413L476,419L481,414L485,415L492,420L499,415L512,413L520,418L526,421L535,423L535,435L535,458L540,463L540,467L545,476L546,484L542,490L543,502L539,507L541,510L535,511L522,517L527,513L522,514L524,509L518,511L520,519L523,519L510,530L492,539L480,548L475,555L470,566L472,560L480,546L489,541L484,542L477,547L474,553L469,552L473,556L469,564L468,576L471,592L474,595L467,597L464,593L452,592L440,585L434,584L431,574L428,570L428,559L420,552L419,548L412,541L410,534L406,526L405,522L398,513L394,511L390,506L378,505L366,505L361,517L357,522L337,511L330,504L328,498L328,492L323,480L316,475L306,463L302,460L296,452L295,447L339,451L363,453L367,408L371,351Z",
  UT: "M198,201L247,210L244,232L277,237L268,299L265,328L239,324L203,318L176,313Z",
  VT: "M858,118L886,111L886,117L888,122L882,128L883,133L881,146L882,163L884,165L871,168L867,150L864,149L861,140L862,134L859,127Z",
  VA: "M855,284L863,280L858,288L857,301L853,301L853,292ZM747,313L750,319L755,320L758,316L761,318L777,309L776,305L780,297L784,283L790,286L794,275L797,277L803,266L803,259L813,265L814,260L818,264L826,267L828,270L827,274L825,279L830,279L832,283L838,283L846,287L849,305L847,309L840,305L846,310L855,308L859,316L812,326L780,331L756,334L720,339L729,334L733,330L735,325L741,320Z",
  WA: "M91,21L98,22L96,27ZM184,36L171,92L171,102L139,95L136,96L123,95L118,96L112,94L103,95L98,91L86,91L79,87L80,80L77,74L71,70L66,69L64,65L66,57L71,54L67,51L68,34L66,30L66,23L70,20L77,27L90,33L95,33L97,39L92,52L96,52L98,42L102,38L101,27L102,21L99,19L100,14L140,25Z",
  WV: "M733,295L738,293L739,285L741,280L744,283L746,273L750,269L754,269L758,263L761,247L759,241L761,239L765,260L782,257L784,269L794,257L800,258L805,253L814,260L813,265L803,259L803,266L797,277L794,275L790,286L784,283L780,297L776,305L777,309L761,318L758,316L755,320L750,319L747,313L741,311L734,302Z",
  WI: "M560,121L568,120L576,115L580,116L577,123L580,120L585,123L590,128L607,131L612,134L623,135L622,137L628,140L627,147L631,148L632,153L629,157L626,166L628,166L633,159L636,157L638,151L642,148L635,165L635,174L632,181L633,185L631,195L634,206L634,212L587,215L580,211L577,202L579,199L576,193L576,187L572,182L565,178L564,175L549,166L550,154L551,150L548,147L551,139L556,136L556,122Z",
  WY: "M369,156L365,201L361,247L333,244L277,237L244,232L247,210L256,154L258,142L298,148L339,153Z",
  AL: "M642,384L689,380L702,427L710,440L707,443L706,450L709,457L708,465L711,469L694,471L661,474L660,477L665,481L666,486L664,490L656,488L653,482L652,490L646,489L642,455L644,386Z",
  AK: "M99,570L103,565L105,569ZM93,575L99,571L105,573L95,580ZM44,547L50,547L48,552ZM31,601L38,596L37,601ZM51,505L59,501L66,500L65,504L74,504L71,500L73,498L67,496L66,492L59,484L62,481L67,481L75,471L87,468L89,465L95,469L101,469L104,472L109,471L123,474L126,472L133,474L147,547L155,547L164,555L169,546L181,554L193,565L200,567L203,573L201,578L193,574L188,565L183,563L178,557L171,551L173,557L168,559L160,554L151,551L141,550L135,552L126,547L119,547L121,553L114,554L109,560L105,560L106,546L100,557L96,560L100,564L96,569L90,572L82,579L77,586L47,595L49,592L57,590L62,585L66,585L81,573L84,563L76,566L71,561L65,564L66,557L64,551L58,553L53,547L54,545L51,538L61,526L64,528L73,523L73,514L68,517L59,516L55,514L56,509ZM34,518L39,518L45,522L41,524ZM185,573L187,570L194,576L196,580L190,578ZM180,567L185,564L189,567L184,569L183,572ZM175,556L178,557L181,563L180,566ZM174,565L177,563L181,573ZM169,561L172,558L177,563L174,565Z",
  AZ: "M145,407L149,407L150,401L147,400L148,392L152,389L154,380L163,374L160,370L156,359L157,356L159,353L158,345L160,331L167,331L170,335L173,331L176,313L203,318L239,324L265,328L247,456L208,450L172,429L142,412Z",
  CO: "M277,237L333,244L361,247L395,249L394,272L390,341L372,339L349,338L315,334L265,328L268,299Z",
  CT: "M871,184L899,178L902,191L902,193L893,197L885,198L882,203L874,208L874,201Z",
  AR: "M523,355L550,355L604,352L605,357L600,364L612,363L613,367L605,378L607,383L603,387L604,389L598,393L599,400L595,402L593,409L590,411L592,415L588,420L591,430L589,433L535,435L535,423L526,421L527,381Z",
  CA: "M33,160L84,175L100,179L83,246L157,356L156,359L160,370L163,374L154,380L152,389L148,392L147,400L150,401L149,407L145,407L99,402L98,398L99,388L97,382L86,370L82,369L82,362L76,362L70,357L65,349L55,345L49,344L46,340L50,328L46,325L47,321L42,313L37,300L35,296L36,289L40,286L31,274L33,261L38,270L39,265L36,257L33,260L29,255L27,243L20,229L24,209L18,197L19,193L27,184L31,173Z",
};
const CENT: Record<string, [number, number]> = { FL: [785, 520], GA: [736, 428], HI: [300, 574], ID: [205, 160], IL: [615, 270], IN: [665, 269], IA: [540, 227], KS: [456, 309], KY: [688, 321], LA: [568, 478], ME: [919, 93], MI: [690, 190], MN: [525, 132], MS: [618, 437], MO: [560, 312], MT: [287, 100], NE: [434, 239], NV: [142, 252], NM: [311, 393], NY: [834, 172], NC: [801, 351], ND: [429, 104], OH: [724, 253], OK: [471, 376], OR: [103, 134], PA: [806, 226], SC: [779, 392], SD: [430, 172], TN: [674, 361], TX: [434, 469], UT: [227, 269], VA: [803, 304], WA: [124, 59], WV: [767, 285], WI: [595, 167], WY: [308, 195], AL: [672, 432], AK: [103, 523], AZ: [208, 382], CO: [332, 290], AR: [564, 391], CA: [82, 288] };
const SMALL: [string, number, number, number, number][] = [
  ["VT", 873, 140, 952, 112], ["NH", 893, 145, 952, 132], ["MA", 895, 172, 952, 152], ["RI", 905, 186, 952, 172],
  ["CT", 886, 192, 952, 192], ["NJ", 862, 232, 952, 216], ["DE", 855, 260, 952, 238], ["MD", 832, 262, 952, 258], ["DC", 827, 268, 952, 278],
];

type Metric = "take" | "eff" | "sl";
function metricVal(r: Res, m: Metric): number { return m === "take" ? r.take : m === "eff" ? r.eff : r.sl; }
function metricFmt(v: number, m: Metric): string { return m === "eff" ? pct(v) : usd(v); }

function UsMap(props: { rows: Res[]; metric: Metric; sel: string; onSel: (ab: string) => void }) {
  const theme = useGrokTheme();
  const box = useRef<HTMLDivElement>(null);
  const [hov, setHov] = useState<string | null>(null);
  const [pos, setPos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const byAb: Record<string, Res> = {};
  props.rows.forEach((r: Res) => { byAb[r.ab] = r; });
  const vals = props.rows.map((r: Res) => metricVal(r, props.metric));
  const lo = Math.min(...vals), hi = Math.max(...vals);
  const stops = theme.dataviz.diverging;
  const color = (ab: string): string => {
    const v = metricVal(byAb[ab], props.metric);
    let t = hi > lo ? (v - lo) / (hi - lo) : 0.5;
    if (props.metric !== "take") t = 1 - t;
    return ramp(stops, t);
  };
  const onMove = (e: MouseEvent<HTMLDivElement>) => {
    const r = box.current?.getBoundingClientRect();
    if (r) setPos({ x: e.clientX - r.left, y: e.clientY - r.top });
  };
  const h = hov ? byAb[hov] : null;
  const lab: CSSProperties = { fontFamily: theme.font.family, fontSize: 11, fontWeight: 600, pointerEvents: "none" };
  const legendStops = [0, 0.25, 0.5, 0.75, 1].map((t: number) => ramp(stops, t));
  const loLabel = props.metric === "take" ? metricFmt(lo, props.metric) : metricFmt(hi, props.metric);
  const hiLabel = props.metric === "take" ? metricFmt(hi, props.metric) : metricFmt(lo, props.metric);
  return (
    <div ref={box} onMouseMove={onMove} onMouseLeave={() => setHov(null)} style={{ position: "relative", width: "100%" }}>
      <svg viewBox="0 0 1000 612" width="100%" style={{ display: "block" }} role="img" aria-label="US map colored by state">
        {Object.keys(PATHS).map((ab: string) => (
          <path key={ab} d={PATHS[ab]} fill={color(ab)} stroke={ab === props.sel ? theme.text.primary : theme.bg.base}
            strokeWidth={ab === props.sel ? 2.2 : 0.9} strokeLinejoin="round" style={{ cursor: "pointer" }}
            onMouseEnter={() => setHov(ab)} onClick={() => props.onSel(ab)} />
        ))}
        <circle cx={827} cy={268} r={4} fill={color("DC")} stroke={props.sel === "DC" ? theme.text.primary : theme.bg.base} strokeWidth={1.2}
          style={{ cursor: "pointer" }} onMouseEnter={() => setHov("DC")} onClick={() => props.onSel("DC")} />
        {Object.keys(CENT).map((ab: string) => (
          <text key={ab} x={CENT[ab][0]} y={CENT[ab][1] + 4} textAnchor="middle" fill={inkOn(color(ab))} style={lab}>{ab}</text>
        ))}
        {SMALL.map((s: [string, number, number, number, number]) => (
          <g key={s[0]} style={{ cursor: "pointer" }} onMouseEnter={() => setHov(s[0])} onClick={() => props.onSel(s[0])}>
            <line x1={s[1]} y1={s[2]} x2={s[3] - 4} y2={s[4]} stroke={theme.border.strong} strokeWidth={0.8} />
            <rect x={s[3] - 3} y={s[4] - 7} width={34} height={14} rx={3} fill={color(s[0])} stroke={props.sel === s[0] ? theme.text.primary : "none"} strokeWidth={1.5} />
            <text x={s[3] + 14} y={s[4] + 4} textAnchor="middle" fill={inkOn(color(s[0]))} style={lab}>{s[0]}</text>
          </g>
        ))}
      </svg>
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 10, marginTop: 8 }}>
        <span style={{ ...theme.font.label, color: theme.text.tertiary }}>{props.metric === "take" ? "Less take-home" : "Higher burden"} · {loLabel}</span>
        <div style={{ flex: "1 1 160px", maxWidth: 320, height: 8, borderRadius: 4, background: `linear-gradient(90deg, ${legendStops.join(", ")})` }} />
        <span style={{ ...theme.font.label, color: theme.text.tertiary }}>{hiLabel} · {props.metric === "take" ? "More take-home" : "Lower burden"}</span>
      </div>
      {h ? (
        <div style={{
          position: "absolute", left: Math.min(pos.x + 14, (box.current?.clientWidth ?? 600) - 230), top: Math.max(0, pos.y - 10),
          width: 216, padding: "10px 12px", borderRadius: 10, background: theme.bg.elevated, border: `1px solid ${theme.border.default}`,
          pointerEvents: "none", fontFamily: theme.font.family,
        }}>
          <div style={{ ...theme.font.body2, color: theme.text.primary, fontWeight: 600 }}>{h.n}</div>
          <div style={{ ...theme.font.label, color: theme.text.secondary, marginBottom: 6 }}>Rank {h.rank} of 51 · {pct(h.eff)} total tax</div>
          {([["Take-home", h.take], ["State income", h.st], ["Local + payroll", h.loc + h.pay], ["Property", h.prop], ["Sales", h.sales]] as [string, number][]).map((x: [string, number]) => (
            <div key={x[0]} style={{ display: "flex", justifyContent: "space-between", ...theme.font.label, color: x[0] === "Take-home" ? theme.text.primary : theme.text.secondary }}>
              <span>{x[0]}</span><span style={{ fontVariantNumeric: "tabular-nums" }}>{usd(x[1])}</span>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function Slider(props: { label: string; value: number; display: string; min: number; max: number; step: number; onChange: (v: number) => void }) {
  const theme = useGrokTheme();
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6, minWidth: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
        <span style={{ ...theme.font.label, color: theme.text.secondary }}>{props.label}</span>
        <span style={{ ...theme.font.body2, color: theme.text.primary, fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>{props.display}</span>
      </div>
      <input type="range" min={props.min} max={props.max} step={props.step} value={props.value}
        onChange={(e: ChangeEvent<HTMLInputElement>) => props.onChange(Number(e.target.value))}
        style={{ width: "100%", accentColor: theme.dataviz.categorical[0], cursor: "pointer" }} />
    </div>
  );
}

const INC_MIN = 30000, INC_MAX = 1000000;
const incToPos = (v: number): number => Math.round(1000 * Math.log(v / INC_MIN) / Math.log(INC_MAX / INC_MIN));
const posToInc = (p: number): number => { const v = INC_MIN * Math.pow(INC_MAX / INC_MIN, p / 1000); const step = v < 200000 ? 1000 : v < 500000 ? 5000 : 10000; return Math.round(v / step) * step; };
const CURVE = [30000, 40000, 50000, 60000, 75000, 100000, 125000, 150000, 200000, 250000, 300000, 400000, 500000, 750000, 1000000];
const CURVE_LABEL: Record<number, string> = { 30000: "$30k", 60000: "$60k", 100000: "$100k", 200000: "$200k", 500000: "$500k", 1000000: "$1M" };

export default function App() {
  const theme = useGrokTheme();
  const dv = theme.dataviz;
  const [inc, setInc] = useState<number>(100000);
  const [fs, setFs] = useState<string>("single");
  const [housing, setHousing] = useState<string>("own");
  const [home, setHome] = useState<number>(350000);
  const [spend, setSpend] = useState<number>(35);
  const [loc, setLoc] = useState<string>("avg");
  const [metric, setMetric] = useState<string>("take");
  const [sel, setSel] = useState<string>("TX");
  const [sortKey, setSortKey] = useState<string>("take");
  const [cmpA, setCmpA] = useState<string>("TX");
  const [cmpB, setCmpB] = useState<string>("CA");
  const [cmpC, setCmpC] = useState<string>("NY");

  const o: Opt = { inc, mfj: fs === "mfj", own: housing === "own", home, spend, loc: loc as Loc };
  const rows = useMemo(() => calcAll(o), [inc, fs, housing, home, spend, loc]);
  const byAb = useMemo(() => { const m: Record<string, Res> = {}; rows.forEach((r: Res) => { m[r.ab] = r; }); return m; }, [rows]);
  const best = rows[0], worst = rows[rows.length - 1];
  const median = rows[25];
  const fedFica = best.fed + best.fica;
  const sr = byAb[sel];

  // Rank shift from owning vs renting
  const rentRows = useMemo(() => calcAll({ ...o, own: false }), [inc, fs, spend, loc]);
  const ownRows = useMemo(() => calcAll({ ...o, own: true }), [inc, fs, home, spend, loc]);
  const shift = useMemo(() => {
    const rr: Record<string, number> = {}; rentRows.forEach((r: Res) => { rr[r.ab] = r.rank; });
    return ownRows.map((r: Res) => ({ ab: r.ab, n: r.n, d: rr[r.ab] - r.rank, rent: rr[r.ab], own: r.rank })).sort((a, b) => a.d - b.d);
  }, [rentRows, ownRows]);

  const levels = useMemo(() => [60000, 100000, 250000, 1000000].map((v: number) => {
    const r = calcAll({ ...o, inc: v });
    return { v, b: r[0], b2: r[1], w: r[r.length - 1], w2: r[r.length - 2] };
  }), [fs, housing, home, spend, loc]);

  const curves = useMemo(() => {
    const get = (ab: string) => CURVE.map((v: number) => Math.round(calc(ab, { ...o, inc: v }).eff * 1000) / 10);
    const med = CURVE.map((v: number) => { const r = calcAll({ ...o, inc: v }); return Math.round(r[25].eff * 1000) / 10; });
    return { a: get(cmpA), b: get(cmpB), c: get(cmpC), med };
  }, [cmpA, cmpB, cmpC, fs, housing, home, spend, loc]);
  const curveMax = Math.ceil(Math.max(...curves.a, ...curves.b, ...curves.c, ...curves.med) / 5) * 5;

  const sorted = useMemo(() => {
    const r = [...rows];
    if (sortKey === "st") r.sort((a: Res, b: Res) => (a.st + a.loc) - (b.st + b.loc));
    else if (sortKey === "prop") r.sort((a: Res, b: Res) => a.prop - b.prop);
    else if (sortKey === "sales") r.sort((a: Res, b: Res) => a.sales - b.sales);
    else if (sortKey === "name") r.sort((a: Res, b: Res) => a.n.localeCompare(b.n));
    return r;
  }, [rows, sortKey]);

  const stateOptions = Object.keys(D).sort((a: string, b: string) => D[a].n.localeCompare(D[b].n)).map((ab: string) => ({ value: ab, label: D[ab].n }));
  const COMP = [
    { k: "st", name: "State income tax", c: dv.categorical[0] },
    { k: "lp", name: "Local income + payroll", c: dv.singleSeriesRest },
    { k: "prop", name: "Property tax", c: dv.categorical[1] },
    { k: "sales", name: "Sales tax", c: dv.categorical[2] },
  ];
  const compVal = (r: Res, k: string): number => k === "st" ? r.st : k === "lp" ? r.loc + r.pay : k === "prop" ? r.prop : r.sales;
  const slSorted = [...rows].sort((a: Res, b: Res) => a.sl - b.sl);
  const slMax = Math.max(...rows.map((r: Res) => r.sl));
  const scen = `${kusd(inc)} ${fs === "mfj" ? "married filing jointly" : "single"}, ${housing === "own" ? `owning a ${kusd(home)} home` : "renting"}, ${spend}% of income on taxable goods, local income tax ${loc === "off" ? "excluded" : loc === "avg" ? "at the state average" : "for the largest city"}`;

  const label: CSSProperties = { ...theme.font.label, color: theme.text.secondary };
  const numCell: CSSProperties = { fontVariantNumeric: "tabular-nums" };

  const rankList = (list: Res[]) => {
    const tMin = worst.take, tMax = best.take;
    return list.map((r: Res) => (
      <div key={r.ab} onClick={() => setSel(r.ab)} style={{ display: "flex", alignItems: "center", gap: 10, padding: "7px 0", borderTop: `1px solid ${theme.border.subtle}`, cursor: "pointer" }}>
        <div style={{ flex: "0 0 26px", height: 26, borderRadius: 13, background: r.rank <= 3 ? dv.categorical[0] : theme.fill.secondary, color: r.rank <= 3 ? "#ffffff" : theme.text.secondary, display: "flex", alignItems: "center", justifyContent: "center", ...theme.font.label, fontWeight: 600 }}>{r.rank}</div>
        <div style={{ flex: "1 1 auto", minWidth: 0 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
            <span style={{ ...theme.font.body2, color: theme.text.primary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.n}</span>
            <span style={{ ...theme.font.body2, color: theme.text.primary, fontWeight: 600, ...numCell }}>{usd(r.take)}</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 4 }}>
            <div style={{ flex: 1, height: 4, borderRadius: 2, background: theme.fill.secondary }}>
              <div style={{ width: `${8 + 92 * (tMax > tMin ? (r.take - tMin) / (tMax - tMin) : 1)}%`, height: 4, borderRadius: 2, background: r.rank <= 25 ? dv.categorical[0] : dv.other }} />
            </div>
            <span style={{ ...theme.font.label, color: theme.text.tertiary, ...numCell, minWidth: 92, textAlign: "right" }}>{pct(r.eff)} · {r.take === best.take ? "best" : "−" + usd(best.take - r.take)}</span>
          </div>
        </div>
      </div>
    ));
  };

  const bigNum: CSSProperties = { ...theme.font.metric, color: theme.text.primary, fontWeight: 600 };

  return (
    <Page width="wide" title="After-tax take-home pay by state, 2026"
      summary="What a W-2 earner keeps in each state after federal income tax, FICA, state and local income tax, payroll programs, property tax and sales tax. Set your scenario once; the map, rankings, charts and table all recompute from the embedded 2026 data.">
      <TableOfContents items={[
        { label: "Your scenario", id: "scenario" }, { label: "Take-home map", id: "map" }, { label: "Top and bottom 10", id: "rankings" },
        { label: "Where the state and local money goes", id: "components" }, { label: "Take-home ranking, all states", id: "ranking-chart" },
        { label: "Compare states", id: "compare" }, { label: "Key takeaways", id: "takeaways" }, { label: "All states table", id: "table" },
        { label: "State notes", id: "notes" }, { label: "Method and simplifications", id: "method" }, { label: "Sources", id: "sources" },
      ]} />

      <Section id="scenario" heading="Your scenario">
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "20px 28px" }}>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <Slider label="Gross wage income" value={incToPos(inc)} display={usd(inc)} min={0} max={1000} step={1} onChange={(p: number) => setInc(posToInc(p))} />
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {[50000, 75000, 100000, 150000, 250000, 500000, 1000000].map((v: number) => (
                <Button key={v} label={kusd(v)} variant={v === inc ? "primary" : "quiet"} onClick={() => setInc(v)} />
              ))}
            </div>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <span style={label}>Filing status</span>
            <Segmented options={[{ value: "single", label: "Single" }, { value: "mfj", label: "Married jointly" }]} value={fs} onChange={(v: string) => setFs(v)} />
            <span style={{ ...label, marginTop: 6 }}>Housing</span>
            <Segmented options={[{ value: "own", label: "Own" }, { value: "rent", label: "Rent" }]} value={housing} onChange={(v: string) => setHousing(v)} />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ opacity: housing === "own" ? 1 : 0.4 }}>
              <Slider label="Home value" value={home} display={usd(home)} min={100000} max={2000000} step={10000} onChange={(v: number) => setHome(v)} />
            </div>
            <Slider label="Share of income spent on taxable goods" value={spend} display={spend + "%"} min={10} max={70} step={1} onChange={(v: number) => setSpend(v)} />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <span style={label}>Local income tax</span>
            <Segmented options={[{ value: "off", label: "Exclude" }, { value: "avg", label: "State avg" }, { value: "city", label: "Largest city" }]} value={loc} onChange={(v: string) => setLoc(v)} />
            <span style={{ ...theme.font.label, color: theme.text.tertiary }}>State avg spreads local taxes over all residents (MD 2.4%, NY 1.6%, OH 1.2%). Largest city applies NYC, Baltimore, Philadelphia, Detroit, Columbus, Portland and others in full.</span>
          </div>
        </div>
        <Text>{`At ${scen}: take-home runs from ${usd(worst.take)} in ${worst.n} to ${usd(best.take)} in ${best.n}, a ${usd(best.take - worst.take)} gap. Federal income tax and FICA are the same ${usd(fedFica)} everywhere; the whole spread is state and local.`}</Text>
        <Metrics metrics={[
          { value: usd(best.take), label: `Best: ${best.n}`, detail: `${pct(best.eff)} total tax` },
          { value: usd(worst.take), label: `Worst: ${worst.n}`, detail: `${pct(worst.eff)} total tax` },
          { value: usd(best.take - worst.take), label: "Best-to-worst gap", detail: `${pct((best.take - worst.take) / inc)} of gross` },
          { value: usd(fedFica), label: "Federal + FICA", detail: "Identical in every state" },
        ]} />
      </Section>

      <Section id="map" heading="Take-home map" actions={
        <Segmented options={[{ value: "take", label: "Take-home" }, { value: "eff", label: "Total tax rate" }, { value: "sl", label: "State + local $" }]} value={metric} onChange={(v: string) => setMetric(v)} />
      }>
        <UsMap rows={rows} metric={metric as Metric} sel={sel} onSel={(ab: string) => setSel(ab)} />
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "flex-end", justifyContent: "space-between", gap: 16, paddingTop: 8, borderTop: `1px solid ${theme.border.subtle}` }}>
          <div>
            <div style={{ ...theme.font.heading3, color: theme.text.primary, fontWeight: 600 }}>{sr.n}</div>
            <div style={label}>{`Rank ${sr.rank} of 51 · ${NO_WAGE_TAX.includes(sel) ? "no wage income tax" : "taxes wages"} · click any state to switch`}</div>
          </div>
          <div style={{ display: "flex", gap: 28, flexWrap: "wrap" }}>
            <div><div style={label}>Take-home</div><div style={bigNum}>{usd(sr.take)}</div></div>
            <div><div style={label}>Total tax</div><div style={bigNum}>{pct(sr.eff)}</div></div>
            <div><div style={label}>State + local</div><div style={bigNum}>{usd(sr.sl)}</div></div>
          </div>
        </div>
        <div>
          <div style={{ display: "flex", height: 22, borderRadius: 6, overflow: "hidden", gap: 2 }}>
            {([["Federal income", sr.fed, dv.other], ["FICA", sr.fica, dv.other], ["State income", sr.st, dv.categorical[0]], ["Local + payroll", sr.loc + sr.pay, dv.singleSeriesRest], ["Property", sr.prop, dv.categorical[1]], ["Sales", sr.sales, dv.categorical[2]], ["Take-home", sr.take, theme.fill.secondary]] as [string, number, string][]).filter((x: [string, number, string]) => x[1] > 0).map((x: [string, number, string], i: number) => (
              <div key={x[0]} title={`${x[0]}: ${usd(x[1])}`} style={{ flex: `${x[1]} 0 0`, background: x[2], opacity: i === 1 ? 0.6 : 1 }} />
            ))}
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 16px", marginTop: 8 }}>
            {([["Federal income + FICA", dv.other], ["State income", dv.categorical[0]], ["Local + payroll", dv.singleSeriesRest], ["Property", dv.categorical[1]], ["Sales", dv.categorical[2]], ["Take-home", theme.fill.secondary]] as [string, string][]).map((x: [string, string]) => (
              <span key={x[0]} style={{ display: "inline-flex", alignItems: "center", gap: 6, ...theme.font.label, color: theme.text.secondary }}>
                <span style={{ width: 10, height: 10, borderRadius: 3, background: x[1], display: "inline-block" }} />{x[0]}
              </span>
            ))}
          </div>
        </div>
        <Table columns={["Component", "Amount", "Share of gross"]} rows={[
          ["Federal income tax", usd(sr.fed), pct(sr.fed / inc)],
          ["FICA (Social Security + Medicare)", usd(sr.fica), pct(sr.fica / inc)],
          ["State income tax", usd(sr.st), pct(sr.st / inc)],
          [`Local income tax${loc === "city" && D[sel].lc ? ` (${D[sel].lc?.[0]})` : ""}`, usd(sr.loc), pct(sr.loc / inc)],
          [`Payroll programs${D[sel].pay ? ` (${(D[sel].pay ?? []).map((p: [number, number, string]) => p[2]).join(", ")})` : ""}`, usd(sr.pay), pct(sr.pay / inc)],
          [`Property tax (${D[sel].pr.toFixed(2)}% effective)`, usd(sr.prop), pct(sr.prop / inc)],
          [`Sales tax (${D[sel].st.toFixed(2)}% combined)`, usd(sr.sales), pct(sr.sales / inc)],
          [{ text: "Take-home" }, usd(sr.take), pct(sr.take / inc)],
        ]} />
        {NOTE[sel] ? <Text>{NOTE[sel]}</Text> : null}
      </Section>

      <Section id="rankings" heading="Top and bottom 10">
        <Grid columns={2}>
          <div>
            <div style={{ ...theme.font.body1, color: theme.text.primary, fontWeight: 600, marginBottom: 8 }}>Most take-home</div>
            {rankList(rows.slice(0, 10))}
          </div>
          <div>
            <div style={{ ...theme.font.body1, color: theme.text.primary, fontWeight: 600, marginBottom: 8 }}>Least take-home</div>
            {rankList(rows.slice(-10).reverse())}
          </div>
        </Grid>
      </Section>

      <Section id="components" heading="Where the state and local money goes" caption="Sorted from lightest to heaviest state and local burden. Federal income tax and FICA are left out because they are identical everywhere.">
        <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 16px" }}>
          {COMP.map((c: { k: string; name: string; c: string }) => (
            <span key={c.k} style={{ display: "inline-flex", alignItems: "center", gap: 6, ...theme.font.label, color: theme.text.secondary }}>
              <span style={{ width: 10, height: 10, borderRadius: 3, background: c.c, display: "inline-block" }} />{c.name}
            </span>
          ))}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
          {slSorted.map((r: Res) => (
            <div key={r.ab} onClick={() => setSel(r.ab)} style={{ display: "flex", alignItems: "center", gap: 10, cursor: "pointer" }} title={`${r.n}: state income ${usd(r.st)}, local + payroll ${usd(r.loc + r.pay)}, property ${usd(r.prop)}, sales ${usd(r.sales)}`}>
              <span style={{ flex: "0 0 128px", ...theme.font.label, color: r.ab === sel ? theme.text.primary : theme.text.secondary, fontWeight: r.ab === sel ? 600 : 400, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.n}</span>
              <div style={{ flex: "1 1 auto", display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                <div style={{ display: "flex", gap: 1, height: 12, width: `${Math.max(1, 100 * r.sl / slMax) * 0.86}%` }}>
                  {COMP.map((c: { k: string; name: string; c: string }) => {
                    const v = compVal(r, c.k);
                    return v > 0 ? <div key={c.k} style={{ flex: `${v} 0 0`, background: c.c, borderRadius: 2 }} /> : null;
                  })}
                </div>
                <span style={{ ...theme.font.label, color: theme.text.secondary, ...numCell, whiteSpace: "nowrap" }}>{usd(r.sl)}</span>
              </div>
            </div>
          ))}
        </div>
      </Section>

      <Section id="ranking-chart" heading="Take-home ranking, all states">
        <Bars bars={rows.map((r: Res) => ({ label: `${r.rank}. ${r.n}`, value: r.take, display: usd(r.take), meta: pct(r.eff) }))} emphasis={rows.findIndex((r: Res) => r.ab === sel)} />
      </Section>

      <Section id="compare" heading="Compare states" actions={
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Select options={stateOptions} value={cmpA} onChange={(v: string) => setCmpA(v)} />
          <Select options={stateOptions} value={cmpB} onChange={(v: string) => setCmpB(v)} />
          <Select options={stateOptions} value={cmpC} onChange={(v: string) => setCmpC(v)} />
        </div>
      }>
        <Section heading="Total effective tax rate by income">
          <LineChart
            points={CURVE.map((v: number, i: number) => ({ label: CURVE_LABEL[v] ?? "", value: curves.a[i] }))}
            lines={[{ label: D[cmpB].n, values: curves.b }, { label: D[cmpC].n, values: curves.c }]}
            secondary={{ label: "Median state", values: curves.med }}
            labels={[D[cmpA].n, "Median state"]}
            ceiling={curveMax} floor={0} format={(v: number) => v + "%"} />
          <Text>Income steps are not evenly spaced. The curve uses your filing status, housing, home value, spending share and local tax setting.</Text>
        </Section>
        <Section heading={`Side by side at ${usd(inc)}`}>
          <Grid columns={2}>
            <Table columns={["Component", D[cmpA].n, D[cmpB].n, D[cmpC].n]} rows={[
              ["State income", usd(byAb[cmpA].st), usd(byAb[cmpB].st), usd(byAb[cmpC].st)],
              ["Local + payroll", usd(byAb[cmpA].loc + byAb[cmpA].pay), usd(byAb[cmpB].loc + byAb[cmpB].pay), usd(byAb[cmpC].loc + byAb[cmpC].pay)],
              ["Property", usd(byAb[cmpA].prop), usd(byAb[cmpB].prop), usd(byAb[cmpC].prop)],
              ["Sales", usd(byAb[cmpA].sales), usd(byAb[cmpB].sales), usd(byAb[cmpC].sales)],
              ["Federal + FICA", usd(fedFica), usd(fedFica), usd(fedFica)],
              ["Total tax", usd(byAb[cmpA].total), usd(byAb[cmpB].total), usd(byAb[cmpC].total)],
              ["Effective rate", pct(byAb[cmpA].eff), pct(byAb[cmpB].eff), pct(byAb[cmpC].eff)],
              ["Take-home", usd(byAb[cmpA].take), usd(byAb[cmpB].take), usd(byAb[cmpC].take)],
              ["Rank", String(byAb[cmpA].rank), String(byAb[cmpB].rank), String(byAb[cmpC].rank)],
            ]} />
            <StackedBars series={["State income", "Property", "Sales", "Local + payroll"]} bars={[cmpA, cmpB, cmpC].map((ab: string) => ({
              label: D[ab].n, values: [byAb[ab].st, byAb[ab].prop, byAb[ab].sales, byAb[ab].loc + byAb[ab].pay], display: usd(byAb[ab].sl),
            }))} />
          </Grid>
        </Section>
      </Section>

      <Section id="takeaways" heading="Key takeaways">
        <Table columns={["Income", "Best", "Take-home", "Runner-up", "Worst", "Take-home", "Gap"]} rows={levels.map((l) => [
          kusd(l.v), l.b.n, usd(l.b.take), l.b2.n, l.w.n, usd(l.w.take), usd(l.b.take - l.w.take),
        ])} />
        <BulletList items={[
          `Federal tax and FICA dominate the bill, but they are identical in every state. At ${kusd(inc)} the full best-to-worst spread is ${usd(best.take - worst.take)}, or ${pct((best.take - worst.take) / inc)} of gross pay.`,
          `No-income-tax states are not automatically the winners for homeowners. Owning a ${kusd(home)} home, Texas ranks ${ownRows.find((r: Res) => r.ab === "TX")?.rank} and New Hampshire ${ownRows.find((r: Res) => r.ab === "NH")?.rank}; as renters they rank ${rentRows.find((r: Res) => r.ab === "TX")?.rank} and ${rentRows.find((r: Res) => r.ab === "NH")?.rank}.`,
          `Owning instead of renting drops ${shift.slice(0, 3).map((s) => `${s.n} (${s.rent} → ${s.own})`).join(", ")} the most, and lifts ${shift.slice(-3).reverse().map((s) => `${s.n} (${s.rent} → ${s.own})`).join(", ")}.`,
          "At high incomes the order flips toward states with no income tax at all (NH, AK, WY, FL, NV) and against progressive top rates in CA, NY, MN, NJ and Oregon.",
          "Sales tax is regressive in this model: it scales with spending, so states like LA, TN and WA take relatively more from lower earners who spend a larger share.",
          "Local income taxes matter most in Maryland, New York City, Philadelphia, Ohio cities, Detroit and Portland; switch the local setting to see them move.",
        ]} />
        <Callout lead="Bottom line">{`In this scenario ${best.n} leaves you ${usd(best.take - median.take)} more than the median state (${median.n}) and ${usd(best.take - worst.take)} more than ${worst.n}. For homeowners, the property tax rate is often the swing factor rather than the income tax.`}</Callout>
      </Section>

      <Section id="table" heading="All states table" actions={
        <Segmented options={[{ value: "take", label: "Take-home" }, { value: "st", label: "Income tax" }, { value: "prop", label: "Property" }, { value: "sales", label: "Sales" }, { value: "name", label: "A–Z" }]} value={sortKey} onChange={(v: string) => setSortKey(v)} />
      }>
        <Table columns={["#", "State", "State income", "Local + payroll", "Property", "Sales", "Total tax", "Effective", "Take-home"]}
          rows={sorted.map((r: Res) => [String(r.rank), r.n, usd(r.st), usd(r.loc + r.pay), usd(r.prop), usd(r.sales), usd(r.total), pct(r.eff), usd(r.take)])} />
      </Section>

      <Section id="notes" heading="State notes">
        <BulletList items={[
          "No tax on wage income: Alaska, Florida, Nevada, New Hampshire, South Dakota, Tennessee, Texas, Washington and Wyoming.",
          "Washington taxes only capital gains: 7% on long-term gains above a $278,000 deduction and 9% on gains over $1 million (since 2025). Not in this wage-only model.",
          "New Hampshire repealed its interest and dividends tax starting in 2025; Tennessee's Hall tax on interest and dividends ended in 2021.",
          "No general sales tax: Delaware, Montana, New Hampshire and Oregon. Alaska has local sales taxes only (1.82% average).",
          "Employee payroll programs modeled for 2026: CA SDI 1.3% (no cap); WA PFML 0.807% + WA Cares 0.58%; NJ TDI+FLI 0.42% + UI/WF 0.425%; NY PFL 0.432% (max $411.91) + DBL $31.20; RI TDI 1.1% to $100k; MA 0.46%; CT 0.5%; OR 0.6% + 0.1% transit; CO, MN 0.44%; ME 0.5%; DE 0.4%; HI TDI 0.5% (max $390); PA UC 0.07%; AK UI 0.5%.",
          "Maryland's paid leave contributions start in 2027 or later; DC's paid leave is employer-paid. Neither is charged to employees here.",
          "Phase-downs in 2026: NC 3.99%, KY 3.5%, MS 4%, IN 2.95%, NE 4.55% top, MT 5.65% top, OH flat 2.75%, OK 4.5% top. SC's 6% top rate reverts to 6.2% in July 2026.",
          "Several states (AZ, ME, MD, SC, and others) still conform to a pre-OBBBA federal standard deduction as of February 2026; later conformity bills could raise their deductions.",
        ]} />
      </Section>

      <Section id="method" heading="Method and simplifications">
        <Equation>{"Take-home = Gross − Federal income − FICA − State income − Local income − Payroll programs − Property − Sales"}</Equation>
        <BulletList items={[
          "Data year: 2026 for federal, state income tax, sales tax and payroll programs. Property tax rates are ACS 2024 values as published in Tax Foundation's 2026 edition. Local income tax averages are 2023 data (latest).",
          "Wage income only, no dependents, under 65. Everyone takes the standard deduction (federal $16,100 single, $32,200 joint), so SALT itemizing and the 2025–2029 $40,000 SALT cap are not modeled. High-tax homeowners who itemize would recover part of their state and property tax.",
          "Federal: 2026 brackets from IRS Rev. Proc. 2025-32; Social Security 6.2% to $184,500; Medicare 1.45% plus 0.9% over $200,000 single or $250,000 joint. OBBBA tip, overtime and senior deductions and all credits (EITC, child) are ignored.",
          "Married filing jointly treats the income as one combined wage. Two earners would each have their own Social Security and payroll caps.",
          "State income tax uses each state's brackets, standard deduction, personal exemption and personal credits. Approximations: NY benefit recapture, CT 2% phase-out and recapture, WI 2026 phase-out thresholds (estimated from 2025), Oregon's federal tax subtraction cap ($8,500), Utah credit thresholds (2025). Alabama's full federal tax deduction is included; Missouri's partial one is not.",
          "Property tax = home value × statewide effective rate on owner-occupied homes (median taxes paid ÷ median value). Renters pay none directly here, though some is passed through in rent. Rates vary a lot by county.",
          "Sales tax = gross income × taxable-spending share × combined state plus population-weighted average local rate. Grocery exemptions, excise taxes (fuel, tobacco, alcohol), and the broad bases in HI, NM and SD are not modeled. At high incomes a fixed share overstates real spending.",
          "Employer-side payroll taxes, state unemployment paid by employers, vehicle and other fees are excluded.",
        ]} />
      </Section>

      <Section id="sources" heading="Sources">
        <LinkCards links={[
          { title: "State Individual Income Tax Rates and Brackets, 2026", site: "Tax Foundation", date: "Feb 2026", href: "https://taxfoundation.org/data/all/state/state-income-tax-rates-2026/" },
          { title: "State and Local Sales Tax Rates, 2026", site: "Tax Foundation", date: "Jan 2026", href: "https://taxfoundation.org/data/all/state/sales-tax-rates/" },
          { title: "Property Taxes by State and County (ACS 2024 effective rates)", site: "Tax Foundation · US Census ACS", date: "2026", href: "https://taxfoundation.org/data/all/state/property-taxes-by-state-county/" },
          { title: "Local Income Taxes: A Primer", site: "Tax Foundation", href: "https://taxfoundation.org/research/all/state/local-income-taxes-2023/" },
          { title: "IRS tax inflation adjustments for tax year 2026", site: "IRS", date: "Oct 2025", href: "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2026-including-amendments-from-the-one-big-beautiful-bill" },
          { title: "Contribution and benefit base (Social Security wage cap)", site: "SSA", href: "https://www.ssa.gov/oact/cola/cbb.html" },
          { title: "State of the States: paid family and medical leave, Q1 2026", site: "Sun Life / FullscopeRMS", href: "https://www.fullscoperms.com/content/dam/sunlife/regional/usa/documents/state-of-the-states-pfml-q1-2026.final.pdf" },
          { title: "Paid Leave premiums 2026", site: "Washington ESD", href: "https://paidleave.wa.gov/estimate-your-paid-leave-payments/" },
          { title: "Paid Family Leave cost 2026", site: "New York State", href: "https://paidfamilyleave.ny.gov/cost" },
          { title: "Payroll tax rates and withholding (SDI)", site: "California EDD", href: "https://edd.ca.gov/en/payroll_taxes/rates_and_withholding/" },
        ]} />
      </Section>
    </Page>
  );
}

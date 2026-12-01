// JS port of j79/atmosphere.py + j79/cycle.py (real cycle). Keep in sync with the Python.
const RAIR = 287.05287, G0 = 9.80665, RE = 6356766;
const LAYERS = [[0, 288.15, -0.0065], [11000, 216.65, 0], [20000, 216.65, 0.001], [32000, 228.65, 0.0028], [47000, 270.65, 0], [51000, 270.65, -0.0028], [71000, 214.65, -0.002], [84852, 186.946, 0]];
const PB = [101325];
for (let i = 0; i < LAYERS.length - 1; i++) {
  const [hb, tb, lam] = LAYERS[i], ht = LAYERS[i + 1][0];
  PB.push(lam === 0 ? PB[i] * Math.exp((-G0 * (ht - hb)) / (RAIR * tb)) : PB[i] * ((tb + lam * (ht - hb)) / tb) ** (-G0 / (lam * RAIR)));
}
export function isa(alt) {
  const h = (RE * alt) / (RE + alt);
  let i = 0;
  while (i < LAYERS.length - 1 && h >= LAYERS[i + 1][0]) i++;
  const [hb, tb, lam] = LAYERS[i];
  const T = tb + lam * (h - hb);
  const p = lam === 0 ? PB[i] * Math.exp((-G0 * (h - hb)) / (RAIR * tb)) : PB[i] * (T / tb) ** (-G0 / (lam * RAIR));
  return { T, p };
}
export const J79 = {
  pic: 13.5, mdot: 170 * 0.45359237, Tt4: 1210, Q: 43.1e6,
  ga: 1.4, cpa: 1005, gg: 1.33, cpg: 1148, gab: 1.3, cpab: 1244,
  etad: 0.95, etac: 0.85, etab: 0.98, pib: 0.96, etam: 0.99, etat: 0.89, etaab: 0.96, piab: 0.94, piabDry: 1.0, etan: 0.97,
};
const recovery = (M) => (M <= 1 ? 1 : M < 5 ? 1 - 0.075 * (M - 1) ** 1.35 : 800 / (M ** 4 + 935));

// Real cycle. Tt7 = null means afterburner off.
export function realJ79(M0, alt, Tt7, e = J79) {
  const Ra = ((e.ga - 1) / e.ga) * e.cpa;
  const { T: T0, p: P0 } = isa(alt);
  const V0 = M0 * Math.sqrt(e.ga * Ra * T0);
  const ram = 0.5 * (e.ga - 1) * M0 * M0;
  const Tt2 = T0 * (1 + ram);
  const Pt2 = P0 * (1 + e.etad * ram) ** (e.ga / (e.ga - 1)) * recovery(M0);
  const Tt3 = Tt2 * (1 + (e.pic ** ((e.ga - 1) / e.ga) - 1) / e.etac);
  const Pt3 = e.pic * Pt2;
  const fb = (e.cpg * e.Tt4 - e.cpa * Tt3) / (e.etab * e.Q - e.cpg * e.Tt4);
  const Pt4 = e.pib * Pt3;
  const Tt5 = e.Tt4 - (e.cpa * (Tt3 - Tt2)) / (e.etam * (1 + fb) * e.cpg);
  const Pt5 = Pt4 * (1 - (1 - Tt5 / e.Tt4) / e.etat) ** (e.gg / (e.gg - 1));
  const lit = Tt7 != null && Tt7 > Tt5;
  const fab = lit ? ((1 + fb) * (e.cpab * Tt7 - e.cpg * Tt5)) / (e.etaab * e.Q - e.cpab * Tt7) : 0;
  const T7 = lit ? Tt7 : Tt5;
  const Pt7 = (lit ? e.piab : e.piabDry) * Pt5;
  const gn = lit ? e.gab : e.gg, cpn = lit ? e.cpab : e.cpg;
  const T9 = T7 * (1 - e.etan * (1 - (P0 / Pt7) ** ((gn - 1) / gn)));
  const V9 = Math.sqrt(2 * cpn * (T7 - T9));
  const f = fb + fab;
  const Fm = (1 + f) * V9 - V0;
  const dKE = (1 + f) * V9 * V9 - V0 * V0;
  const etaT = dKE / (2 * f * e.Q), etaP = (2 * Fm * V0) / dKE;
  const mdot = (e.mdot * (Pt2 / 101325)) / Math.sqrt(Tt2 / 288.15);
  // choked-throat area relative to the dry nozzle at the same flight condition:
  // A8 ~ mdot_9 sqrt(Tt7 R/gamma) / Pt7  (gas function differences neglected)
  const Pt7dry = e.piabDry * Pt5;
  const area = Math.sqrt(T7 / Tt5) * (Pt7dry / Pt7) * (1 + f) / (1 + fb);
  return { lit, Tt5, Tt7: T7, fb, fab, f, V9, Fm, S: f / Fm, etaT, etaP, etaO: etaT * etaP, thrust: Fm * mdot, mdot, area };
}

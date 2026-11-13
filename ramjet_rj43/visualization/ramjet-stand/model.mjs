// JS port of ramjet/atmosphere.py + ramjet/cycle.py (real cycle). Keep in sync.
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
  return { T, p, rho: p / (RAIR * T) };
}
export const RJ43 = { Tt4: 2000, hPR: 42.8e6, gc: 1.4, cpc: 1004, gt: 1.3, cpt: 1239, pidmax: 0.95, pib: 0.95, etab: 0.96, pin: 0.96, P0P9: 1 };
const recovery = (M) => (M <= 1 ? 1 : M < 5 ? 1 - 0.075 * (M - 1) ** 1.35 : 800 / (M ** 4 + 935));
export function realRamjet(M0, alt, e = RJ43) {
  const Rc = ((e.gc - 1) / e.gc) * e.cpc, Rt = ((e.gt - 1) / e.gt) * e.cpt;
  const { T: T0 } = isa(alt);
  const a0 = Math.sqrt(e.gc * Rc * T0), V0 = a0 * M0;
  const taur = 1 + 0.5 * (e.gc - 1) * M0 * M0, pir = taur ** (e.gc / (e.gc - 1));
  const taul = (e.cpt * e.Tt4) / (e.cpc * T0);
  if (taul <= taur) return { valid: false };
  const f = (taul - taur) / ((e.etab * e.hPR) / (e.cpc * T0) - taul);
  const x = (e.P0P9 * pir * e.pidmax * recovery(M0) * e.pib * e.pin) ** ((e.gt - 1) / e.gt);
  if (x <= 1) return { valid: false };
  const M9 = Math.sqrt((2 / (e.gt - 1)) * (x - 1));
  const T9T0 = e.Tt4 / T0 / x;
  const V9a0 = M9 * Math.sqrt((e.gt * Rt * T9T0) / (e.gc * Rc));
  const Fm = a0 * ((1 + f) * V9a0 - M0 + ((1 + f) * (Rt / Rc) * (T9T0 / V9a0) * (1 - e.P0P9)) / e.gc);
  if (Fm <= 0) return { valid: false };
  const V9 = V9a0 * a0, Pth = Fm * V0, Pw = 0.5 * (1 + f) * (V9 - V0) ** 2;
  const etaO = Pth / (f * e.hPR), etaP = Pth / (Pth + Pw);
  return { valid: true, f, Fm, S: f / Fm, etaO, etaP, etaT: etaO / etaP, M9, V9 };
}

// AE203 Group 8 - GE J79-GE-17 afterburning turbojet on a thrust stand, drawn
// with the Anatomy isometric kit (github.com/wheresryan22/anatomy, MIT; vendored
// in ramjet_rj43/visualization/anatomy).
//
//   node visualization/j79-stand/build.mjs            -> j79-stand.html (dark)
//   node visualization/j79-stand/build.mjs --light    -> j79-stand-light.html
//
// What moves and what it means: the afterburner exit temperature Tt7 sets how
// far the variable exhaust nozzle opens (the J79 opens its nozzle when the
// afterburner lights, so the turbine sees the same back-pressure) and the dial
// needle reads specific thrust. Every number comes from model.mjs, a
// line-for-line port of j79/cycle.py.
import { writeFileSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../../../ramjet_rj43/visualization/anatomy/kit/iso-kit.mjs";
import * as G from "../../../ramjet_rj43/visualization/anatomy/kit/lathe.mjs";
import { kitScript } from "../../../ramjet_rj43/visualization/anatomy/scripts/inline-kit.mjs";
import { realJ79 } from "./model.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const THEME = process.argv.includes("--light") ? "light" : "dark";
const DEG = Math.PI / 180;
const W = 660;
const H = 410;

// ---- world layout (1 unit ~ 1.93 cm of the real engine) ------------------------
const PLATE = { x: -198, y: -58, w: 380, d: 118, r: 8 };
const PLATE_H = 12;
const FOOT_H = 6;
const RAIL_Y = [-24, 19];
const RAIL_H = 4;
const BEARING_TOP = 10;
const CARRIAGE = { x: -132, y: -32, w: 262, d: 64, r: 3 };
const CARRIAGE_TOP = 16;
const LEN = 275;                 // 5.30 m
const NOSE_X = 150;              // inlet face
const STRAPS = [{ s: 58, w: 3 }, { s: 214, w: 3 }];
const ZA = CARRIAGE_TOP + 22 + 27.2;   // engine axis height
const ENGINE = G.frameAlong([NOSE_X, 0, ZA], [-1, 0, 0]);   // s = 0 inlet face, + toward the nozzle
const S_COMP = 96, S_COMB0 = 110, S_COMB1 = 148, S_TURB = 175, S_NOZ = 246;
const NOZ_R0 = 23.0;             // nozzle root radius
const EXIT_DRY = 16.2;           // nozzle exit radius, afterburner off

const POST = { x: -188, y: -16, w: 16, d: 32, r: 2 };
const POST_H = 32;
const CELL_Z = 11;
const DIAL = [-160, 42];
const DIAL_R = 17;
const DIAL_Z = 36;
const DIAL_H = 7;
const DIAL_TOP = DIAL_Z + DIAL_H;
const FS_MAX = 1400;             // dial full scale, N s/kg
const SWEEP_FROM = -135 * DEG, SWEEP = 270 * DEG;

// ---- casing profile -------------------------------------------------------------
const ease = (a, b, s0, s1, s) => { const t = Math.min(1, Math.max(0, (s - s0) / (s1 - s0))); return a + (b - a) * (1 - Math.cos(Math.PI * t)) / 2; };
const easeD = (a, b, s0, s1, s) => { if (s <= s0 || s >= s1) return 0; const t = (s - s0) / (s1 - s0); return (b - a) * Math.PI * Math.sin(Math.PI * t) / (2 * (s1 - s0)); };
const SEGS = [  // [s0, s1, r0, r1]
  [0, 10, 22.6, 24.6], [10, 96, 24.6, 23.4], [96, 112, 23.4, 27.4], [112, 146, 27.4, 27.4],
  [146, 162, 27.4, 24.8], [162, 176, 24.8, 23.4], [176, S_NOZ, 23.4, 23.4],
];
const seg = (s) => SEGS.find(([a, b]) => s >= a && s <= b) || SEGS[SEGS.length - 1];
const casing = (s) => { const [a, b, r0, r1] = seg(s); return a === 0 ? r0 + (r1 - r0) * Math.sin((s / 10) * Math.PI / 2) : ease(r0, r1, a, b, s); };
const casingSlope = (s) => { const [a, b, r0, r1] = seg(s); return a === 0 ? (r1 - r0) * (Math.PI / 20) * Math.cos((s / 10) * Math.PI / 2) : easeD(r0, r1, a, b, s); };
const knots = (a, b) => { const n = Math.max(2, Math.round((b - a) / 3)); return Array.from({ length: n + 1 }, (_, i) => { const s = a + ((b - a) * i) / n; return [s, casing(s), 1]; }); };
const SMOOTH = { smooth: { slope: casingSlope, radius: casing } };

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [NOSE_X, 0, ZA + 27], [NOSE_X - LEN, 0, ZA + 24], [NOSE_X - 120, 0, ZA + 30], [DIAL[0], DIAL[1], DIAL_TOP]],
  W, H, { pad: 24, azimuth: 40, elevation: 30 },
);
const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);
const byDepth = (pts) => [...pts].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));

// ---- base plate, feet, station ruler -----------------------------------------------
function plate() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 10);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // ruler: one minor tick per ~10 cm, major per 0.5 m; dots mark stations 2, 3, 4, 5, 7, 9
  const strip = { x: NOSE_X - LEN - 8, y: PLATE.y + PLATE.d - 15, w: LEN + 16, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(strip.x + 4, strip.x + strip.w - 4, 5.2, 5, strip.y + 0.8, 0.6, [2, 3.6], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  const stations = [0, S_COMP, S_COMB0, S_TURB, S_NOZ, LEN].map((s) => NOSE_X - s);
  out.push(D(stations.map((x) => at([x, strip.y + 4.6, 0.6])), { size: 1.1, tone: "hi" }));
  return out.join("");
}

function rails() {
  const out = [];
  for (const y of RAIL_Y) {
    out.push(S(k.slabOf({ x: -140, y, w: 278, d: 5, r: 1 }, 0, RAIL_H, P, 3, 0.4), { tone: "mid" }));
    out.push(D([-130, -65, 0, 65, 130].map((x) => at([x, y + 2.5, RAIL_H])), { size: 0.4 }));
  }
  for (const x of [-145, 138]) {
    out.push(S(k.slabOf({ x, y: -28, w: 5, d: 56, r: 1.2 }, 0, 8, P, 3, 0.5), { tone: "mid" }));
    out.push(D([at([x + 2.5, -23, 8]), at([x + 2.5, 23, 8])], { size: 0.45 }));
  }
  return out.join("");
}

function carriage() {
  const out = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(CARRIAGE, 3), BEARING_TOP, 0.1, P)}" style="filter:blur(4px)"/>`];
  const blocks = [];
  for (const x of [-120, 96]) for (const y of RAIL_Y) blocks.push({ x, y: y - 2, w: 22, d: 9, r: 1.2 });
  for (const b of byDepth(blocks.map((b) => [b.x + b.w / 2, b.y + b.d / 2, b]))) out.push(S(k.slabOf(b[2], RAIL_H, BEARING_TOP - RAIL_H, P, 3, 0.4), { tone: "lo" }));
  out.push(S(k.slabOf(CARRIAGE, BEARING_TOP, CARRIAGE_TOP - BEARING_TOP, P, 5, 0.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(CARRIAGE, 4), CARRIAGE_TOP, P, 5), { tone: "faint" }));
  const bolts = [];
  for (const x of [-110, -88, 86, 108]) for (const y of [-27, 27]) bolts.push(at([x, y, CARRIAGE_TOP]));
  out.push(D(bolts, { size: 0.45, tone: "lo" }));
  const tag = { x: -18, y: CARRIAGE.y + CARRIAGE.d - 11, w: 44, d: 8, r: 1 };
  out.push(S(k.slabOf(tag, CARRIAGE_TOP, 0.6, P, 3), { tone: "lo", crease: "none" }));
  out.push(D(k.corners(tag, 1.4).map(([x, y]) => at([x, y, CARRIAGE_TOP + 0.6])), { size: 0.35 }));
  out.push(k.faceTextSvg(k.topMatrix([tag.x + 22, tag.y + 5.6], CARRIAGE_TOP + 0.6, P, "x"), "J79-GE-17", { size: 3.6, tone: "mid", anchor: "middle" }));
  out.push(S(k.slabOf({ x: CARRIAGE.x - 6, y: -8, w: 8, d: 16, r: 1.2 }, BEARING_TOP - 2, 9, P, 3, 0.4), { tone: "mid" }));
  return out.join("");
}

// pillars stand on the carriage and meet each strap tangentially
const strapR = (st) => casing(st.s) + 2;
function pillars() {
  const out = [];
  for (const st of [...STRAPS].reverse()) {
    const x = NOSE_X - st.s;
    const top = ZA - strapR(st);
    const plan = { x: x - 6, y: -10, w: 12, d: 20, r: 1.5 };
    out.push(S(k.slabOf(plan, CARRIAGE_TOP, top - CARRIAGE_TOP, P, 3, 0.5), { tone: "mid" }));
    out.push(S(k.slabOf(k.insetPlan(plan, -2.5), CARRIAGE_TOP, 2.4, P, 3, 0.4), { tone: "lo" }));
  }
  return out.join("");
}

// ---- variable exhaust nozzle (rebuilt for each opening) -----------------------------
// Root band at S_NOZ, then 16 flaps forming a cone from NOZ_R0 down to the exit radius.
function nozzle(rExit) {
  const out = [];
  const s0 = S_NOZ + 5, s1 = LEN;
  const prof = [[s0, NOZ_R0], [s1, rExit]];
  out.push(S(G.lathe(prof, ENGINE, P, { rims: "last" }), { tone: "hi", lit: true }));
  const ribs = G.ribsOf(ENGINE, s0, s1, NOZ_R0, 16, P, { r1: rExit, fade: [0.04, 0.42], phase: 0.1 });
  out.push(k.fadedSvg(ribs, { tone: "lo" }));
  out.push(L(G.arcOf(ENGINE, s1 - 0.3, rExit, P, { slope: (rExit - NOZ_R0) / (s1 - s0) }), { tone: "mid" }));
  return out.join("");
}

// ---- the engine -------------------------------------------------------------------
function engine() {
  // One casing cut into bands at every sleeve, painted from the far end
  // (nozzle) to the near end (inlet), so each sleeve sits between its bands.
  const out = [];
  const band = (a, b, opts = {}) => S(G.lathe(knots(a, b), ENGINE, P, { ...SMOOTH, rims: "none", ...opts }), { tone: "hi" });
  const ring = (s0, s1, dr, tone = "mid") => S(G.ringBand(s0, s1, casing((s0 + s1) / 2), casing((s0 + s1) / 2) + dr, ENGINE, P), { tone });
  const seam = (s) => L(G.arcOf(ENGINE, s, casing(s), P, { slope: casingSlope(s) }), { tone: "faint" });
  const strap = (st) => {
    const R = strapR(st);
    out.push(S(G.ringBand(st.s - st.w, st.s + st.w, casing(st.s), R, ENGINE, P), { tone: "mid" }));
    const top = [NOSE_X - st.s, 0, ZA + R];
    for (const dy of [-4.2, 4.2]) out.push(S(k.slabOf({ x: top[0] - 3, y: dy - 1.2, w: 6, d: 2.4, r: 0.6 }, ZA + R - 1.2, 5, P, 2), { tone: "mid", crease: "none" }));
    out.push(S(G.disc(-5.4, 5.4, 1.0, G.frameAlong([top[0], 0, ZA + R + 2.6], [0, 1, 0]), P), { tone: "lo" }));
  };
  const [near, far] = STRAPS;   // near: compressor, far: afterburner duct

  // nozzle actuation ring at the root of the flaps (static); the flaps are a live group
  out.push(`<g data-part="nozzle">${nozzle(EXIT_DRY)}</g>`);
  out.push(S(G.ringBand(S_NOZ, S_NOZ + 5, NOZ_R0, 25.0, ENGINE, P), { tone: "mid" }));
  out.push(D(G.dotsOf(ENGINE, S_NOZ + 2.5, 25.0, 12, P, { fade: [0.04, 0.42] }), { size: 0.5, tone: "lo" }));
  // afterburner duct (liner seams, spray-bar ring with 12 bosses)
  out.push(band(far.s + far.w, S_NOZ, { rims: "last" }));
  out.push(seam(232));
  strap(far);
  out.push(band(196, far.s - far.w));
  out.push(seam(204));
  out.push(ring(190, 196, 1.5));
  out.push(D(G.dotsOf(ENGINE, 193, casing(193) + 1.5, 12, P, { fade: [0.04, 0.42] }), { size: 0.55, tone: "hi" }));
  out.push(band(S_TURB + 4, 190));
  out.push(seam(183));
  // turbine flange and casing
  out.push(ring(S_TURB, S_TURB + 4, 1.8));
  out.push(D(G.dotsOf(ENGINE, S_TURB + 2, casing(S_TURB + 2) + 1.8, 18, P, { fade: [0.04, 0.42] }), { size: 0.45 }));
  out.push(band(S_COMB1 + 3, S_TURB));
  out.push(seam(162));
  // combustor casing with ten fuel-nozzle bosses (cannular combustor) and its rear flange
  out.push(ring(S_COMB1, S_COMB1 + 3, 1.4));
  out.push(band(S_COMB0 + 3, S_COMB1));
  out.push(D(G.dotsOf(ENGINE, S_COMB0 + 12, casing(S_COMB0 + 12), 10, P, { fade: [0.04, 0.42] }), { size: 0.8, tone: "hi" }));
  out.push(L(G.arcOf(ENGINE, S_COMB0 + 24, casing(S_COMB0 + 24), P), { tone: "faint" }));
  out.push(ring(S_COMB0, S_COMB0 + 3, 1.6));
  out.push(D(G.dotsOf(ENGINE, S_COMB0 + 1.5, casing(S_COMB0 + 1.5) + 1.6, 20, P, { fade: [0.04, 0.42] }), { size: 0.45 }));
  // compressor rear frame
  out.push(band(S_COMP, S_COMB0, { rims: "none" }));
  out.push(ring(S_COMP - 3, S_COMP, 1.6));
  // compressor casing: variable-stator actuation rings over the front stages
  const vsv = [16, 24, 32, 40, 48];
  out.push(band(near.s + near.w, S_COMP - 3));
  for (const s of [70, 78, 86]) out.push(L(G.arcOf(ENGINE, s, casing(s), P, { slope: casingSlope(s) }), { tone: "faint" }));
  strap(near);
  out.push(band(vsv[vsv.length - 1] + 1.2, near.s - near.w));
  for (let i = vsv.length - 1; i >= 0; i--) {
    out.push(ring(vsv[i] - 1.2, vsv[i] + 1.2, 1.3));
    out.push(band(i ? vsv[i - 1] + 1.2 : 10, vsv[i] - 1.2));
  }
  // front frame: dark intake throat, bullet nose and struts seen through the bellmouth
  out.push(S(G.disc(7, 8, 20.6, ENGINE, P), { tone: "lo", crease: "none" }));
  out.push(L(G.spokesOf(ENGINE, 6.9, 6.0, 20.6, 4, P, { phase: 45 * DEG }), { tone: "mid" }));
  out.push(S(G.solidOf([[-1.5, 0.0], [1.5, 3.8, 1], [6.9, 6.0, 1]], ENGINE, P, { smooth: true }), { tone: "mid" }));
  out.push(S(G.lathe(knots(0, 10), ENGINE, P, { ...SMOOTH, hole: [0, 20.8], rims: "first" }), { tone: "hi" }));
  out.push(L(G.arcOf(ENGINE, 0.4, 20.8, P, { inward: true, least: -1 }), { tone: "mid" }));
  return out.join("");
}

// ---- thrust abutment, load cell, dial ------------------------------------------------
function abutment() {
  const out = [];
  out.push(S(k.slabOf(k.insetPlan(POST, -3), 0, 2.4, P, 3, 0.5), { tone: "lo" }));
  out.push(S(k.slabOf(POST, 2.4, POST_H - 2.4, P, 4, 0.6), { tone: "mid" }));
  out.push(D([[4, 4], [12, 28], [12, 4], [4, 28]].map(([dx, dy]) => at([POST.x + dx, POST.y + dy, POST_H])), { size: 0.45 }));
  const F = G.frameAlong([POST.x + POST.w, 0, CELL_Z], [1, 0, 0]);
  const gap = CARRIAGE.x - 6 - (POST.x + POST.w);
  out.push(S(G.disc(0, 3, 3.2, F, P), { tone: "mid" }));
  out.push(S(G.disc(3, gap - 3, 6.4, F, P, { bevel: 0.5 }), { tone: "hi" }));
  out.push(L(G.arcOf(F, gap / 2, 6.4, P), { tone: "faint" }));
  out.push(S(G.disc(gap - 3, gap, 3.2, F, P), { tone: "mid" }));
  return out.join("");
}

function dial() {
  const out = [];
  const [x, y] = DIAL;
  out.push(S(k.cylinder(x, y, 9, 0, 2.4, P, 32), { tone: "lo" }));
  out.push(S(k.cylinder(x, y, 3.4, 2.4, DIAL_Z - 2.4, P, 24), { tone: "mid" }));
  out.push(L(k.sideArc(x, y, 3.4, 14, P, 12), { tone: "lo" }));
  out.push(S(k.cylinder(x, y, DIAL_R, DIAL_Z, DIAL_H, P, 64, 0.8), { tone: "hi", crease: "lo" }));
  out.push(L(k.knurl(x, y, DIAL_R, DIAL_TOP - 3, DIAL_TOP, 80, P, 0.3), { tone: "lo" }));
  out.push(L(k.sideArc(x, y, DIAL_R, DIAL_TOP - 3, P, 40), { tone: "faint" }));
  out.push(L(k.ring(x, y, DIAL_R - 2, DIAL_TOP, P, 64), { tone: "lo" }));
  const t = k.radialTicks(x, y, DIAL_R - 2.6, 28, 2, DIAL_TOP, [1.2, 2.6], P, SWEEP_FROM, SWEEP);
  out.push(L(t.minor, { tone: "lo" }), L(t.major, { tone: "mid" }));
  out.push(L(k.ring(x, y, 1.5, DIAL_TOP, P, 16), { tone: "mid" }));
  out.push(k.faceTextSvg(k.topMatrix([x, y + 8.4], DIAL_TOP, P, "x"), "N·s/kg", { size: 2.2, tone: "lo", anchor: "middle" }));
  return out.join("");
}

const needleAt = (v) => {
  const a = SWEEP_FROM + SWEEP * Math.min(Math.max(v / FS_MAX, 0), 1);
  const [x, y] = DIAL;
  return k.lineOnTop([x - Math.sin(a) * 3, y + Math.cos(a) * 3], [x + Math.sin(a) * (DIAL_R - 3.6), y - Math.cos(a) * (DIAL_R - 3.6)], DIAL_TOP + 0.2, P);
};
const cableFrom = at([POST.x + POST.w + 8, 6.4, CELL_Z]);
const cableTo = at([DIAL[0] + 2, DIAL[1] - 8.6, 1.2]);

// ---- nozzle states: exit radius from the model's choked-throat area ratio -------------
const R_STATES = 40;
const R_MAX = EXIT_DRY * Math.sqrt(1.75);
const radii = Array.from({ length: R_STATES }, (_, i) => EXIT_DRY + ((R_MAX - EXIT_DRY) * i) / (R_STATES - 1));
const NOZZLES = radii.map((r) => nozzle(r));

const START = { T7: 1830, h: 11 };
const r0 = realJ79(0.9, START.h * 1000, START.T7);
const svg = k.figureSvg({
  width: W,
  height: H,
  label: "A General Electric J79 afterburning turbojet strapped to a carriage on rails. A load cell ties the carriage to a fixed abutment and a dial reads specific thrust. The bellmouth with its bullet nose and struts is at the front, variable-stator rings sit on the compressor, a bulged combustor casing with ten fuel bosses, the turbine flange, the long afterburner duct with its spray ring, and the variable exhaust nozzle at the back, which opens as the afterburner temperature rises.",
  body: [
    plate(),
    rails(),
    abutment(),
    carriage(),
    k.wireSvg(cableFrom, cableTo, { via: [at([POST.x + POST.w + 8, 30, 0.8]), at([DIAL[0] + 2, 30, 0.8])], tone: "lo" }),
    pillars(),
    engine(),
    dial(),
    `<path data-part="needle" class="iso-line" data-tone="lit" data-free="" d="${needleAt(r0.Fm)}" style="stroke-width:1.1"/>`,
  ],
});

const MODEL = readFileSync(join(HERE, "model.mjs"), "utf8").replace(/^export /gm, "");
const live = `
${MODEL}
const P = ${JSON.stringify(P)};
const DIAL = ${JSON.stringify(DIAL)}, DIAL_R = ${DIAL_R}, DIAL_TOP = ${DIAL_TOP}, FS_MAX = ${FS_MAX}, SWEEP_FROM = ${SWEEP_FROM}, SWEEP = ${SWEEP};
const NOZZLES = ${JSON.stringify(NOZZLES)};
const RADII = ${JSON.stringify(radii)}, EXIT_DRY = ${EXIT_DRY};
const needleAt = ${needleAt.toString().replace("k.lineOnTop", "lineOnTop")};
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const needle = svg.querySelector('[data-part="needle"]');
const noz = svg.querySelector('[data-part="nozzle"]');
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const OFF = 1100;   // below this the afterburner is unlit
const TOUR = [[OFF - 100, 11], [1400, 11], [1830, 11], [2200, 11], [1830, 0], [1830, 6], [1830, 17], [OFF - 100, 0]];
let T7 = ${START.T7}, h = ${START.h}, tT = T7, th = h, shownF = ${r0.Fm}, shownR = EXIT_DRY * Math.sqrt(${r0.area}), frame = 0, last = 0, clock = 0, touring = true, visible = false, idle = 0, nozIdx = -1;
function model() {
  return realJ79(0.9, h * 1000, T7 < OFF ? null : Math.max(T7, 1150));
}
function say(r) {
  const text = (r.lit ? r.Tt7.toFixed(0) + " K" : "dry") + " · " + h.toFixed(0) + " km · " + r.Fm.toFixed(0) + " N·s/kg · " + (r.S * 1e6).toFixed(1) + " mg/N·s · ηo " + r.etaO.toFixed(2);
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuetext", text);
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring) { clock += dt; const s = TOUR[Math.floor(clock / 2.8) % TOUR.length]; tT = s[0]; th = s[1]; }
  const e = calm ? 1 : 1 - Math.exp(-dt / 0.4);
  T7 += (tT - T7) * e; h += (th - h) * e;
  if (Math.abs(tT - T7) < 0.05) T7 = tT;
  if (Math.abs(th - h) < 1e-3) h = th;
  const r = model();
  say(r);
  const k2 = calm ? 1 : 1 - Math.exp(-dt / 0.25);
  shownF += (r.Fm - shownF) * k2;
  const wantR = EXIT_DRY * Math.sqrt(r.area);
  shownR += (wantR - shownR) * k2;
  if (Math.abs(r.Fm - shownF) < 0.05) shownF = r.Fm;
  if (Math.abs(wantR - shownR) < 1e-3) shownR = wantR;
  needle.setAttribute("d", needleAt(shownF));
  let best = 0;
  for (let i = 1; i < RADII.length; i++) if (Math.abs(RADII[i] - shownR) < Math.abs(RADII[best] - shownR)) best = i;
  if (best !== nozIdx) { noz.innerHTML = NOZZLES[best]; nozIdx = best; }
  const settled = !touring && T7 === tT && h === th && shownF === r.Fm && shownR === wantR;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (t, alt) => { touring = false; tT = clamp(t, OFF - 100, 2200); th = clamp(alt, 0, 17); clearTimeout(idle); idle = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 4000); run(); };
new IntersectionObserver((en) => { visible = en[en.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
if (still.matches) touring = false;
stage.addEventListener("pointermove", (ev) => {
  const b = svg.getBoundingClientRect();
  const x = clamp((ev.clientX - b.left) / b.width, 0, 1);
  steer(x < 0.12 ? OFF - 100 : 1300 + (900 * (x - 0.12)) / 0.88, 17 * clamp(1 - (ev.clientY - b.top) / b.height, 0, 1));
});
stage.addEventListener("keydown", (ev) => {
  const step = { ArrowRight: [50, 0], ArrowLeft: [-50, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[ev.key];
  if (!step) return;
  ev.preventDefault();
  let t = tT + step[0];
  if (step[0] > 0 && tT < OFF) t = 1300;
  if (step[0] < 0 && tT <= 1300) t = OFF - 100;
  steer(t, th + step[1]);
});
say(model());
`;

const body = k.plateHtml({
  fig: "Fig 2",
  title: "J79 on a thrust stand",
  hint: "Hover: across = Tt7, up = altitude",
  readout: `${START.T7} K · ${START.h.toFixed(0)} km · ${r0.Fm.toFixed(0)} N·s/kg · ${(r0.S * 1e6).toFixed(1)} mg/N·s · ηo ${r0.etaO.toFixed(2)}`,
  keys: [
    { mark: "lit", label: "Variable exhaust nozzle and dial needle: the nozzle opens as the afterburner gets hotter, the needle reads specific thrust" },
    { mark: "raised", label: "Casing from front to back: bellmouth, compressor with variable-stator rings, combustor, turbine, afterburner duct. Ruler dots mark stations 2, 3, 4, 5, 7 and 9" },
  ],
  caption:
    "General Electric J79-GE-17 (F-4E Phantom II): 17-stage compressor at pressure ratio 13.5, 77 kg/s of air, turbine inlet 1210 K, 52.9 kN dry and 79.3 kN with afterburner. The readout is computed live at Mach 0.9 by the same real-cycle model as the report. The nozzle opening follows the choked-throat area A8 ∝ ṁ√Tt7 / Pt7, relative to the dry setting.",
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="J79 thrust stand: left and right arrows change the afterburner temperature, up and down change altitude" aria-valuemin="0" aria-valuemax="2200" aria-valuenow="1830">${svg}</div>`,
});

const file = THEME === "light" ? "j79-stand-light.html" : "j79-stand.html";
writeFileSync(join(HERE, file), k.pageHtml({ title: "J79 afterburning turbojet thrust stand", theme: THEME, body, script: kitScript() + live, width: 720 }));
console.log("wrote", file);

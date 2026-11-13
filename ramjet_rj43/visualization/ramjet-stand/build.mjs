// AE203 Group 8 - Marquardt RJ43 ramjet on a thrust stand, drawn with the
// Anatomy isometric kit (github.com/wheresryan22/anatomy, MIT).
//
//   node visualization/ramjet-stand/build.mjs            -> ramjet-stand.html (dark)
//   node visualization/ramjet-stand/build.mjs --light    -> ramjet-stand-light.html
//
// Every number on the card comes from model.mjs, a line-for-line port of
// ramjet/cycle.py (real cycle, Mattingly sec. 7.3) and ramjet/atmosphere.py.
import { writeFileSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../anatomy/kit/iso-kit.mjs";
import * as G from "../anatomy/kit/lathe.mjs";
import { kitScript } from "../anatomy/scripts/inline-kit.mjs";
import { realRamjet } from "./model.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const THEME = process.argv.includes("--light") ? "light" : "dark";
const DEG = Math.PI / 180;

const W = 640;
const H = 400;

// ---- world layout (1 unit ~ 1.65 cm of the real engine) ------------------------
const PLATE = { x: -176, y: -62, w: 370, d: 124, r: 8 };
const PLATE_H = 12;
const FOOT_H = 6;
const RAIL_Y = [-22, 17];
const RAIL_H = 4;
const BEARING_TOP = 10;
const CARRIAGE = { x: -118, y: -30, w: 238, d: 60, r: 3 };
const CARRIAGE_TOP = 16;
const PILLAR_H = 22;
const R_ENG = 21.5;            // 0.711 m diameter
const STRAP_R = 23.5;
const ZA = CARRIAGE_TOP + PILLAR_H + STRAP_R;
const NOSE_X = 150;            // cowl lip
const LEN = 258;               // ~4.3 m
const SPIKE = 30;              // spike tip ahead of the lip
const ENGINE = G.frameAlong([NOSE_X, 0, ZA], [-1, 0, 0]);   // s = 0 at the lip, + toward the nozzle
const S_DIFF = 72, S_COMB = 200;   // section joints: inlet/diffuser | combustor | nozzle
const STRAPS = [48, 176];

const POST = { x: -168, y: -16, w: 16, d: 32, r: 2 };    // fixed thrust abutment
const POST_H = 32;
const CELL_Z = 11;
const DIAL = [-138, 40];
const DIAL_R = 17;
const DIAL_Z = 34;
const DIAL_H = 7;
const DIAL_TOP = DIAL_Z + DIAL_H;
const FS_MAX = 1000;            // dial full scale, N s/kg
const SWEEP_FROM = -135 * DEG, SWEEP = 270 * DEG;

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [NOSE_X + SPIKE, 0, ZA], [NOSE_X, 0, ZA + STRAP_R + 2], [NOSE_X - LEN, 0, ZA + R_ENG], [DIAL[0], DIAL[1], DIAL_TOP]],
  W, H, { pad: 26, azimuth: 40, elevation: 30 },
);

const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);
const byDepth = (pts) => [...pts].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));

// ---- base plate, feet, ruler with station marks -------------------------------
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
  // station ruler along the front edge: one major tick per 30 units (~0.5 m)
  const strip = { x: -116, y: PLATE.y + PLATE.d - 15, w: 304, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const ticks = k.topTicks(strip.x + 4, strip.x + strip.w - 4, 6, 5, strip.y + 0.8, 0.6, [2, 3.6], P);
  out.push(L(ticks.minor, { tone: "lo" }), L(ticks.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  // stations 1 (lip), 2 (diffuser exit), 4 (burner exit), 9 (nozzle exit)
  const stations = [NOSE_X, NOSE_X - S_DIFF, NOSE_X - S_COMB, NOSE_X - LEN];
  out.push(D(stations.map((x) => at([x, strip.y + 4.6, 0.6])), { size: 1.1, tone: "hi" }));
  return out.join("");
}

// ---- rails, bearing blocks, carriage --------------------------------------------
function rails() {
  const out = [];
  for (const y of RAIL_Y) {
    out.push(S(k.slabOf({ x: -126, y, w: 252, d: 5, r: 1 }, 0, RAIL_H, P, 3, 0.4), { tone: "mid" }));
    out.push(D([-120, -60, 0, 60, 120].map((x) => at([x, y + 2.5, RAIL_H])), { size: 0.4 }));
  }
  for (const x of [-131, 126]) {
    out.push(S(k.slabOf({ x, y: -26, w: 5, d: 52, r: 1.2 }, 0, 8, P, 3, 0.5), { tone: "mid" }));
    out.push(D([at([x + 2.5, -21, 8]), at([x + 2.5, 21, 8])], { size: 0.45 }));
  }
  return out.join("");
}

function carriage() {
  const out = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(CARRIAGE, 3), BEARING_TOP, 0.1, P)}" style="filter:blur(4px)"/>`];
  const blocks = [];
  for (const x of [-106, 86]) for (const y of RAIL_Y) blocks.push({ x, y: y - 2, w: 22, d: 9, r: 1.2 });
  for (const b of byDepth(blocks.map((b) => [b.x + b.w / 2, b.y + b.d / 2, b]))) {
    const blk = b[2];
    out.push(S(k.slabOf(blk, RAIL_H, BEARING_TOP - RAIL_H, P, 3, 0.4), { tone: "lo" }));
  }
  out.push(S(k.slabOf(CARRIAGE, BEARING_TOP, CARRIAGE_TOP - BEARING_TOP, P, 5, 0.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(CARRIAGE, 4), CARRIAGE_TOP, P, 5), { tone: "faint" }));
  const bolts = [];
  for (const x of [-95, -73, 75, 97]) for (const y of [-25, 25]) bolts.push(at([x, y, CARRIAGE_TOP]));
  out.push(D(bolts, { size: 0.45, tone: "lo" }));
  // name plate on the carriage, engraved
  const tag = { x: -12, y: CARRIAGE.y + CARRIAGE.d - 11, w: 40, d: 8, r: 1 };
  out.push(S(k.slabOf(tag, CARRIAGE_TOP, 0.6, P, 3), { tone: "lo", crease: "none" }));
  out.push(D(k.corners(tag, 1.4).map(([x, y]) => at([x, y, CARRIAGE_TOP + 0.6])), { size: 0.35 }));
  out.push(k.faceTextSvg(k.topMatrix([tag.x + 20, tag.y + 5.6], CARRIAGE_TOP + 0.6, P, "x"), "RJ43-MA-11", { size: 3.6, tone: "mid", anchor: "middle" }));
  // thrust link lug at the rear of the carriage
  out.push(S(k.slabOf({ x: CARRIAGE.x - 6, y: -8, w: 8, d: 16, r: 1.2 }, BEARING_TOP - 2, 9, P, 3, 0.4), { tone: "mid" }));
  return out.join("");
}

// pillars stand on the carriage and meet the straps tangentially
function pillars() {
  const out = [];
  for (const s of [...STRAPS].reverse()) {
    const x = NOSE_X - s;
    const plan = { x: x - 6, y: -10, w: 12, d: 20, r: 1.5 };
    out.push(S(k.slabOf(plan, CARRIAGE_TOP, PILLAR_H, P, 3, 0.5), { tone: "mid" }));
    out.push(S(k.slabOf(k.insetPlan(plan, -2.5), CARRIAGE_TOP, 2.4, P, 3, 0.4), { tone: "lo" }));
  }
  return out.join("");
}

// ---- the ramjet ----------------------------------------------------------------
// outer cowl radius along s (inlet lip -> nozzle exit)
const cowl = (s) => {
  if (s <= 46) { const t = s / 46; return 15.2 + (R_ENG - 15.2) * Math.sin((t * Math.PI) / 2); }
  if (s <= 214) return R_ENG;
  const t = (s - 214) / (LEN - 214);
  return R_ENG - 2.8 * t * t;
};
const cowlSlope = (s) => {
  if (s <= 46) return ((R_ENG - 15.2) * Math.PI) / 92 * Math.cos(((s / 46) * Math.PI) / 2);
  if (s <= 214) return 0;
  return (-2 * 2.8 * (s - 214)) / (LEN - 214) ** 2;
};
const knots = (a, b, n) => Array.from({ length: n + 1 }, (_, i) => { const s = a + ((b - a) * i) / n; return [s, cowl(s), 1]; });

function engine() {
  // One body cut into bands at the straps and the fuel ring, painted from the
  // far end (nozzle, large s) to the near end (inlet lip, s = 0), so each
  // sleeve sits between the band behind it and the band in front of it.
  const out = [];
  const band = (a, b, opts = {}) => S(G.lathe(knots(a, b, Math.max(2, Math.round((b - a) / 4))), ENGINE, P, { smooth: { slope: cowlSlope, radius: cowl }, rims: "none", ...opts }), { tone: "hi" });
  const seam = (s) => L(G.arcOf(ENGINE, s, cowl(s), P, { slope: cowlSlope(s) }), { tone: "faint" });
  const strap = (s) => {
    out.push(S(G.ringBand(s - 3, s + 3, R_ENG, STRAP_R, ENGINE, P), { tone: "mid" }));
    const top = [NOSE_X - s, 0, ZA + STRAP_R];
    for (const dy of [-4.2, 4.2]) out.push(S(k.slabOf({ x: top[0] - 3, y: dy - 1.2, w: 6, d: 2.4, r: 0.6 }, ZA + STRAP_R - 1.2, 5, P, 2), { tone: "mid", crease: "none" }));
    out.push(S(G.disc(-5.4, 5.4, 1.0, G.frameAlong([top[0], 0, ZA + STRAP_R + 2.6], [0, 1, 0]), P), { tone: "lo" }));
  };
  const [s2, s1] = STRAPS.slice().sort((a, b) => b - a);   // far strap first
  out.push(band(S_COMB, LEN, { rims: "last" }));
  out.push(band(s2 + 3, S_COMB));
  out.push(seam(S_COMB - 0.2));
  strap(s2);
  out.push(band(S_DIFF + 10, s2 - 3));
  for (const s of [112, 140, 158]) out.push(L(G.arcOf(ENGINE, s, R_ENG, P), { tone: "faint" }));
  // igniter boss just downstream of the flameholder plane
  const dir = G.angleToward(ENGINE, [0.15, 1, 0.55]);
  const IF = G.frameAlong(G.pointOf(ENGINE, S_DIFF + 26, R_ENG, dir), G.radialOf(ENGINE, dir));
  out.push(S(G.disc(0, 3.2, 2.6, IF, P), { tone: "mid" }));
  out.push(S(G.disc(3.2, 4.4, 1.6, IF, P), { tone: "lo" }));
  // fuel manifold ring with 16 injector bosses (start of the combustor)
  out.push(S(G.ringBand(S_DIFF + 6, S_DIFF + 10, R_ENG, R_ENG + 1.6, ENGINE, P), { tone: "mid" }));
  out.push(D(G.dotsOf(ENGINE, S_DIFF + 8, R_ENG + 1.6, 16, P, { fade: [0.04, 0.42] }), { size: 0.55, tone: "hi" }));
  out.push(band(S_DIFF, S_DIFF + 6));
  out.push(seam(S_DIFF + 0.2));
  out.push(band(s1 + 3, S_DIFF));
  strap(s1);
  // inlet: dark duct depth seen through the lip, then the cowl nose with a hole
  out.push(S(G.disc(9, 10, 12.6, ENGINE, P), { tone: "lo", crease: "none" }));
  out.push(S(G.lathe(knots(0, s1 - 3, 14), ENGINE, P, { smooth: { slope: cowlSlope, radius: cowl }, hole: [0, 14.2], rims: "first" }), { tone: "hi" }));
  out.push(L(G.arcOf(ENGINE, 0.4, 14.2, P, { inward: true, least: -1 }), { tone: "mid" }));
  // the conical centre-body (spike): the external-compression ramp
  out.push(S(G.solidOf([[-SPIKE, 0.0], [-SPIKE * 0.45, 4.8, 1], [0, 8.6, 1]], ENGINE, P, { smooth: true }), { tone: "hi", lit: true }));
  return out.join("");
}

// ---- thrust abutment, load cell, dial gauge ---------------------------------------
function abutment() {
  const out = [];
  out.push(S(k.slabOf(k.insetPlan(POST, -3), 0, 2.4, P, 3, 0.5), { tone: "lo" }));
  out.push(S(k.slabOf(POST, 2.4, POST_H - 2.4, P, 4, 0.6), { tone: "mid" }));
  out.push(D([at([POST.x + 4, POST.y + 4, POST_H]), at([POST.x + 12, POST.y + 28, POST_H]), at([POST.x + 12, POST.y + 4, POST_H]), at([POST.x + 4, POST.y + 28, POST_H])], { size: 0.45 }));
  // load cell: a short drum between the abutment and the carriage lug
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
  const t = k.radialTicks(x, y, DIAL_R - 2.6, 20, 2, DIAL_TOP, [1.2, 2.6], P, SWEEP_FROM, SWEEP);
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

// cable: load cell -> dial pedestal foot
const cableFrom = at([POST.x + POST.w + 8, 6.4, CELL_Z]);
const cableTo = at([DIAL[0] + 2, DIAL[1] - 8.6, 1.2]);

const START = { M0: 2.8, h: 18.3 };
const r0 = realRamjet(START.M0, START.h * 1000);
const svg = k.figureSvg({
  width: W,
  height: H,
  label: "A Marquardt RJ43 ramjet clamped by two straps to a carriage that slides on rails. A load cell links the carriage to a fixed abutment and a dial reads specific thrust. The conical inlet spike sits inside the cowl lip; a fuel manifold ring marks the start of the combustor.",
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
const needleAt = ${needleAt.toString().replace("k.lineOnTop", "lineOnTop")};
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const needle = svg.querySelector('[data-part="needle"]');
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const TOUR = [[2.8, 18.3], [1.6, 18.3], [2.5, 18.3], [3.5, 18.3], [4.5, 18.3], [2.8, 0], [2.8, 10], [2.8, 30]];
let M = ${START.M0}, h = ${START.h}, tM = M, th = h, shown = ${r0.Fm}, frame = 0, last = 0, clock = 0, touring = true, visible = false, idle = 0;
function say() {
  const r = realRamjet(M, h * 1000);
  const text = r.valid
    ? "M " + M.toFixed(2) + " · " + h.toFixed(1) + " km · " + r.Fm.toFixed(0) + " N·s/kg · " + (r.S * 1e6).toFixed(1) + " mg/N·s · ηo " + r.etaO.toFixed(2)
    : "M " + M.toFixed(2) + " · " + h.toFixed(1) + " km · no thrust";
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuetext", text);
  return r.valid ? r.Fm : 0;
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring) { clock += dt; const s = TOUR[Math.floor(clock / 2.6) % TOUR.length]; tM = s[0]; th = s[1]; }
  const e = calm ? 1 : 1 - Math.exp(-dt / 0.35);
  M += (tM - M) * e; h += (th - h) * e;
  if (Math.abs(tM - M) < 1e-3) M = tM;
  if (Math.abs(th - h) < 1e-3) h = th;
  const want = say();
  shown += (want - shown) * (calm ? 1 : 1 - Math.exp(-dt / 0.22));
  if (Math.abs(want - shown) < 0.05) shown = want;
  needle.setAttribute("d", needleAt(shown));
  const settled = !touring && M === tM && h === th && shown === want;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const steer = (m, alt) => { touring = false; tM = clamp(m, 1.0, 6.0); th = clamp(alt, 0, 30); clearTimeout(idle); idle = setTimeout(() => { touring = !still.matches; clock = 0; run(); }, 4000); run(); };
new IntersectionObserver((en) => { visible = en[en.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
if (still.matches) touring = false;
stage.addEventListener("pointermove", (ev) => {
  const b = svg.getBoundingClientRect();
  steer(1 + 4.5 * clamp((ev.clientX - b.left) / b.width, 0, 1), 30 * clamp(1 - (ev.clientY - b.top) / b.height, 0, 1));
});
stage.addEventListener("keydown", (ev) => {
  const step = { ArrowRight: [0.1, 0], ArrowLeft: [-0.1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[ev.key];
  if (!step) return;
  ev.preventDefault();
  steer(tM + step[0], th + step[1]);
});
say();
`;

const body = k.plateHtml({
  fig: "Fig 1",
  title: "RJ43 ramjet on a thrust stand",
  hint: "Hover: across = Mach, up = altitude",
  readout: `M ${START.M0.toFixed(2)} · ${START.h.toFixed(1)} km · ${r0.Fm.toFixed(0)} N·s/kg · ${(r0.S * 1e6).toFixed(1)} mg/N·s · ηo ${r0.etaO.toFixed(2)}`,
  keys: [
    { mark: "lit", label: "Inlet spike and dial needle: the spike compresses the air, the needle reads specific thrust" },
    { mark: "raised", label: "Cowl: inlet/diffuser, combustor (fuel ring, igniter) and nozzle; dots on the ruler mark stations 1, 2, 4, 9" },
  ],
  caption:
    "Marquardt RJ43-MA-11, the sustainer ramjet of the Bomarc missile (0.71 m diameter, ~53 kN rated). Specific thrust, TSFC and the three efficiencies on the readout are computed live by the same real-cycle model as the report (Mattingly ch. 7, MIL-E-5007D inlet recovery, Tt4 = 2000 K, ISA atmosphere).",
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="Ramjet thrust stand: arrow keys change Mach number and altitude" aria-valuemin="1" aria-valuemax="6" aria-valuenow="2.8">${svg}</div>`,
});

const file = THEME === "light" ? "ramjet-stand-light.html" : "ramjet-stand.html";
writeFileSync(join(HERE, file), k.pageHtml({ title: "RJ43 ramjet thrust stand", theme: THEME, body, script: kitScript() + live, width: 700 }));
console.log("wrote", file);

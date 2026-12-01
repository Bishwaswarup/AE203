# AE203 Assignment 2026 — Group 8: Ramjet cycle analysis

**Group 8:** Raviteja, Adla Narmadh Reddy, Bishwaswarup Nayak, Yug Nischay, Ishaan Rahul Shukla
**Task 8:** Ramjet. Variables: **M0 and altitude**. Outputs: specific thrust, TSFC, thermal / propulsive / overall efficiency, **optimum M0**.
**Chosen engine:** Marquardt **RJ43-MA-11** ramjet (sustainer engine of the Boeing CIM-10 Bomarc).

> Group 9 also has a ramjet task. The brief says every group must pick a *different* engine,
> so tell G9 early that G8 has the RJ43. (Fallbacks if they already took it: Bristol Thor
> (Bloodhound), Marquardt RJ30, or the BrahMos ramjet sustainer — only `ramjet/engine_data.py` changes.)

---

## 1. Quick start (on your Mac)

```bash
cd /Volumes/Bishwa/ae203
bash setup.sh                 # once: makes .venv at the top level, installs, runs tests, regenerates results
source .venv/bin/activate     # every later session
cd ramjet_rj43
python scripts/run_analysis.py
```

Open `visualization/ramjet-stand/ramjet-stand.html` (or `-light.html`) in a browser for the interactive figure. `visualization/ramjet-stand/ramjet-stand.gif` is a recording of its idle tour, made with `node visualization/record_gif.mjs <page.html> <out.gif>` (needs Playwright and ffmpeg).

![RJ43 ramjet on a thrust stand](visualization/ramjet-stand/ramjet-stand.gif)

## 2. What is in the folder

| Path | What it is | Report section |
|---|---|---|
| `ramjet/engine_data.py` | All RJ43 numbers + assumed component efficiencies — **the only file to edit to change inputs** | a |
| `ramjet/atmosphere.py` | ISA / US Std Atmosphere 1976, 0–86 km | b |
| `ramjet/cycle.py` | Ideal cycle (Mattingly §5.3) and real cycle (Mattingly §7.3, MIL‑E‑5007D inlet recovery) | b, c |
| `ramjet/sweep.py` | Parametric sweeps + optimum‑M0 search (grid bracket → Brent) | d |
| `scripts/run_analysis.py` | Generates every table and figure in `results/` | c, d |
| `scripts/enginesim_compare.py` | NASA EngineSimU comparison (make cases → fill → plot) | validation |
| `tests/test_cycle.py` | 7 sanity checks (ISA values, closed‑form optimum, lossless limit, …) | b |
| `docs/flowchart.mmd` / `.png` | Algorithm flowchart | b |
| `visualization/ramjet-stand/` | Isometric interactive RJ43 figure built with the **Anatomy** kit; live readout uses a JS port of the same model | a |
| `visualization/anatomy/` | Vendored copy of github.com/wheresryan22/anatomy (MIT), also used by the J79 figure | — |
| `visualization/record_gif.mjs` | Films a figure's idle tour and converts it to a GIF | — |
| `validation/enginesim_cases.csv` | 11 cases to type into EngineSim, with our predictions | validation |

## 3. Results already produced (design point M0 = 2.8, h = 18.3 km, Tt4 = 2000 K)

| | Ideal | Real |
|---|---|---|
| Specific thrust F/ṁ0 [N·s/kg] | 740 | 821 |
| TSFC [mg/(N·s)] | 45.8 | 60.5 |
| Fuel–air ratio f | 0.034 | 0.050 |
| η thermal / propulsive / overall | 0.61 / 0.69 / 0.42 | 0.46 / 0.70 / 0.32 |
| Inlet πd (shock + friction) | 1.00 | 0.79 |

**Optimum M0** (real cycle): max specific thrust at **M0 ≈ 2.34 (sea level) → 2.58 (11–20 km)**; min TSFC at **M0 ≈ 3.2 → 3.5**. The ideal closed form, τr = τλ^(1/3), gives M0 ≈ 2.13 → 2.34; the code reproduces it to 0.1 % (test). The Bomarc cruised at M 2.8, between the two optima — a sensible compromise.

Figures in `results/figures/`:
`02` T–s diagram ideal vs real · `03` loss cascade (each loss added one at a time) · `04` M0 × altitude sweeps (real and ideal) · `05` ideal vs real vs M0 · `06` optimum M0 vs altitude · `07` envelope contour maps · `08` sensitivity tornado · `09` thrust lapse with altitude.

**Things worth discussing in section (e)** (all visible in the plots):
1. Real F/ṁ0 is *higher* than ideal at most Mach numbers. Not a bug: hot gas has cp_t = 1239 > 1004 J/kg·K, so reaching Tt4 = 2000 K takes ~47 % more fuel, and that extra enthalpy outweighs the pressure losses. TSFC and every efficiency are worse, as they must be (fig 03).
2. Inlet shock loss dominates the pressure losses and grows fast with M0 (πd 0.95 → 0.34 at M 6); it is what pulls the real optimum and kills thrust at high M0.
3. Above ~11 km, T0 is constant up to 20 km (isothermal layer), so specific quantities stop changing with altitude — only thrust (∝ ρ0) keeps falling (fig 09).
4. At high M0, Tt0 → Tt4: no room to add heat, f → 0, thrust → 0. Ramjets also make no static thrust, which is why the Bomarc needed a rocket booster.
5. Sensitivity (fig 08): combustion efficiency and Tt4 matter most for TSFC; γ_t (gas model) matters as much as any component loss.
6. With an assumed capture area of 0.25 m², the rated 53 kN is reached at M 2.8 near 12 km — consistent with a rating quoted below the 18 km cruise altitude.

## 4. How to do the whole assignment — step by step

| # | Step | Status |
|---|---|---|
| 1 | Confirm the engine with the instructor / G9 | **to do** |
| 2 | Collect engine data, sketch, geometry, components (report a) — verify every item tagged `VERIFY` in `engine_data.py` (diameter, length, fuel) from a primary source | **to do** |
| 3 | Write the cycle code (ideal + real) | done |
| 4 | Flowchart of the algorithm | done (`docs/flowchart.png`) |
| 5 | Ideal vs real comparison | done (tables 01, 03; figs 02, 03, 05) |
| 6 | Parametric study with M0 and altitude, optimum M0 | done (figs 04, 06, 07; table 05) |
| 7 | Run NASA EngineSimU and fill `validation/enginesim_cases.csv`, then `python scripts/enginesim_compare.py plot` | **to do (needs EngineSim)** |
| 8 | Write the report (~15 pages) | **to do** |
| 9 | Proof‑read: every number in the report should be traceable to a CSV in `results/tables/` | to do |

### EngineSimU comparison (step 7)
1. Open the tool from the brief: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/enginesimu/ (EngineSimU 1.5 has a ramjet mode). If it does not run in your browser, download the Java version and run it with a Java runtime.
2. Select **Ramjet**, **Design** mode, imperial units.
3. For each row of `validation/enginesim_cases.csv`, set altitude [ft], airspeed [mph], inlet pressure recovery, burner Tmax [°R], burner efficiency and pressure ratio, nozzle efficiency, and frontal area [ft²] to the values in that row.
4. Copy EngineSim's net thrust, airflow, fuel flow and TSFC into the `es_*` columns. Run `python scripts/enginesim_compare.py plot` → `results/figures/10_enginesim_comparison.png` and `results/tables/08_enginesim_comparison.csv`.
5. Expect a few % difference: EngineSim uses its own gas model (variable γ, its own fuel heating value). Explain the differences in the report rather than tuning them away.

## 5. Suggested split for 5 people (everyone can still run everything)

| Member | Owns | Report pages |
|---|---|---|
| Bishwaswarup | Code + flowchart + overall integration, final edit | b (3 pp) |
| Raviteja | Engine research: history, specs, sketch, components (inlet spike, flameholders, nozzle) | a (3 pp) |
| Adla Narmadh Reddy | Ideal vs real comparison, T–s diagram, loss cascade | c (2–3 pp) |
| Yug Nischay | Parametric study + optimum M0 + sensitivity | d (3 pp) |
| Ishaan Rahul Shukla | EngineSimU runs and validation; discussion & conclusions | validation + e (3 pp) |

## 6. Report outline (~15 pages)

1. **Introduction** (½ p) — ramjet principle, Bomarc mission, task 8 objectives.
2. **(a) Engine details** (3 p) — RJ43 history and variants, published data table, sketch (use the Anatomy figure + a station‑numbered schematic), components: conical spike inlet, diffuser, fuel injection ring and flameholders, combustor, nozzle; operating envelope.
3. **(b) Method** (3 p) — assumptions, station numbering, equations (ideal and real), ISA model, MIL‑E‑5007D recovery, efficiency definitions, flowchart, code structure, verification tests. Code listing in an appendix.
4. **(c) Ideal vs real** (2–3 p) — table 01, T–s diagram, loss cascade, fig 05.
5. **(d) Parametric / sensitivity** (3 p) — figs 04, 06, 07, 08, 09, table 05.
6. **Validation with EngineSimU** (1 p) — fig 10, error table.
7. **(e) Discussion and conclusions** (1–2 p) — the six points in §3 above, limitations.
8. **References + Appendix** (code).

## 7. Assumptions to state in the report

Tt4 = 2000 K; h_PR = 42.8 MJ/kg; γc = 1.40, cpc = 1004 J/kg·K; γt = 1.30, cpt = 1239 J/kg·K; πd,max = 0.95 with MIL‑E‑5007D ram recovery; πb = 0.95; ηb = 0.96; πn = 0.96; fully expanded nozzle (P9 = P0); capture area 0.25 m². Component values are typical textbook figures (Mattingly ch. 7) because Marquardt did not publish them.

Efficiency definitions used for the real cycle: η_O = F·V0/(ṁf·h_PR); η_P = F·V0 / [F·V0 + ½(ṁ0+ṁf)(V9−V0)²]; η_T = η_O/η_P. These reduce to Mattingly's forms when f → 0 and keep η_P ≤ 1 near zero thrust.

## 8. Sources

- RJ43 variants and thrust: [Marquardt RJ43 — Wikipedia](https://en.wikipedia.org/wiki/Marquardt_RJ43)
- Bomarc A/B data (RJ43-MA-7, 11,500 → 12,000 lbf, Mach 2.8, ceilings): [Association of Air Force Missileers — Bomarc](https://www.afmissileers.org/Bomarc), [FAS — CIM-10A Bomarc](https://nuke.fas.org/guide/usa/airdef/bomarc.htm)
- EngineSimU description: [EngineSimU (FAMU mirror)](https://web1.eng.famu.fsu.edu/~shih/propulsion/enginesim/EngineSimU.html)
- Cycle equations: J. D. Mattingly, *Elements of Propulsion: Gas Turbines and Rockets*, AIAA, 2006, §5.3 and §7.3.
- Visualisation kit: [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) (MIT)

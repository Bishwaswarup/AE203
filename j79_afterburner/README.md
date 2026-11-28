# J79-GE-17 afterburning turbojet — cycle analysis

**AE203 Assignment 2026 · Group 8:** Raviteja, Adla Narmadh Reddy, Bishwaswarup Nayak, Yug Nischay, Ishan Rahul Shukla
**Task 3:** turbojet with afterburner. Variables: **afterburner exit temperature Tt7 and altitude**. Outputs: specific thrust, TSFC, and thermal, propulsive and overall efficiency.
**Reference engine:** General Electric **J79-GE-17** (F-4E Phantom II).

## Quick start

```bash
cd /Volumes/Bishwa/ae203
bash setup.sh                          # once: creates .venv at the top level, installs, tests, runs both projects
source .venv/bin/activate
cd j79_afterburner
python -m pytest -q                    # 8 checks
python scripts/run_analysis.py         # every table and figure
python scripts/enginesim_compare.py make   # EngineSim case sheet
node visualization/j79-stand/build.mjs     # interactive figure (needs Node.js 20+)
```

![J79 on a thrust stand](visualization/j79-stand/j79-stand.gif)

Open `visualization/j79-stand/j79-stand.html` (or `-light.html`) in a browser. Move the pointer across to set the afterburner exit temperature (far left = afterburner off) and up for altitude; the arrow keys do the same. The variable exhaust nozzle opens as Tt7 rises, following the choked-throat area A8 ∝ ṁ√Tt7 / Pt7, and the dial reads specific thrust. All numbers come from `model.mjs`, a line-for-line JavaScript port of `j79/cycle.py`.

## Folder map

| Path | What it is | Report section |
|---|---|---|
| `j79/engine_data.py` | Published J79 data + assumed component efficiencies. **Edit only this file to change inputs.** | a |
| `j79/atmosphere.py` | ISA / US Standard Atmosphere 1976 | b |
| `j79/cycle.py` | `real_cycle()` (the group's equations), `ideal_cycle()` (Mattingly §5.6), `calibrate_Tt7()` | b, c |
| `scripts/run_analysis.py` | Generates `results/` | c, d |
| `scripts/enginesim_compare.py` | NASA EngineSimU comparison | validation |
| `tests/test_cycle.py` | 8 checks: ISA, Brayton limit, lossless → ideal, energy balances, published data | b |
| `docs/equations.pdf` (+ `.tex`) | Every equation, numbered, with a worked example | b |
| `docs/flowchart.png` (+ `.mmd`) | Algorithm flowchart | b |
| `validation/enginesim_cases.csv` | 14 cases to type into EngineSim | validation |
| `visualization/j79-stand/` | Interactive isometric J79 figure (Anatomy kit) + GIF of its tour | a |

## Engine data (J79-GE-17)

| Item | Value | Source |
|---|---|---|
| Type | single-spool afterburning turbojet | [1, 2] |
| Compressor | 17-stage axial, variable stator vanes | [1] |
| Combustor / turbine | cannular / 3-stage | [1] |
| Overall pressure ratio | 13.5 | [1, 2] |
| Air mass flow | 170 lb/s (77.1 kg/s) | [1, 2] |
| Turbine inlet temperature | ~1210 K (1710 °F) | [1, 2] |
| Thrust, SLS | 52.9 kN dry · 79.3 kN max afterburner | [1, 2] |
| SFC | 0.85 dry · 1.965 lb/(lbf·h) with afterburner | [1, 2] |
| Length / diameter / dry mass | 5.30 m / 0.99 m / 1,750 kg | [1, 2] |
| Nozzle | variable-area convergent–divergent | — |

## Assumptions

Component values are typical for a 1950s–60s turbojet (Mattingly, table 6.2, level 2) because GE does not publish them:
ηd 0.95 · ηc 0.85 · ηb 0.98 · πb 0.95 · ηm 0.99 · ηt 0.90 · ηab 0.90 · πab 0.95 (lit) / 0.98 (unlit) · ηn 0.95 · fully expanded nozzle · Qv 43 MJ/kg · air γ 1.40, cp 1005 · combustion gas γ 1.333, cp 1148 · afterburner gas γ 1.30, cp 1240 J/(kg·K).
On-design analysis: πc and Tt4 are fixed at every flight condition, and air mass flow scales at constant corrected flow.

## Results

**Validation, sea-level static** (`results/tables/01_validation_published_SLS.md`, fig 01):

| | Published | This code | Error |
|---|---|---|---|
| Dry thrust | 52.9 kN | 53.7 kN | +1.5 % |
| Dry TSFC | 0.850 | 0.899 lb/(lbf·h) | +5.8 % |
| Afterburner thrust | 79.3 kN | 79.3 kN | calibrated: Tt7 = 1831 K |
| Afterburner TSFC | 1.965 | 1.814 lb/(lbf·h) | −7.7 % |

**Design point M0 = 0.9, 11 km, Tt7 = 1830 K** (`02_design_point_ideal_vs_real.md`):

| | Ideal dry | Real dry | Ideal AB | Real AB |
|---|---|---|---|---|
| F/ṁa [N·s/kg] | 672 | 612 | 1048 | 1008 |
| TSFC [mg/(N·s)] | 23.7 | 32.4 | 35.2 | 53.1 |
| η th / p / o | 0.59 / 0.44 / 0.26 | 0.40 / 0.47 / 0.19 | 0.52 / 0.34 / 0.18 | 0.32 / 0.36 / 0.12 |

**Tt7 × altitude study at M0 = 0.9** (figs 04–07), raising Tt7 from 1300 to 2200 K:
- at sea level, F/ṁa rises from 612 to 925 N·s/kg and TSFC from 54 to 70 mg/(N·s);
- at 11 km and above, F/ṁa rises from 789 to 1149 N·s/kg and TSFC from 44 to 58 mg/(N·s);
- overall efficiency falls from 0.14 to 0.11.

**Figures** in `results/figures/`: 01 validation · 02 T–s ideal vs real · 03 loss cascade · 04 parametric (real, ideal) · 05 ideal vs real vs Tt7 · 06 augmentation ratios · 07 contour maps · 08 sensitivity tornado · 09 effect of flight Mach.

## Points for the discussion (section e)

1. **What the afterburner buys and costs.** At Tt7 = 1830 K it gives 1.65× the dry thrust at 11 km (1.9× at sea level), for 1.64× the TSFC. Burning at the low pressure behind the turbine is thermodynamically poor: η_th drops from 0.40 to 0.32.
2. **Propulsive efficiency also falls**, because the jet is faster (V9 860 → 1209 m/s at 0.9 Mach). Both effects lower overall efficiency, which is why afterburners are used only for take-off, transonic acceleration and combat.
3. **The afterburner pays off better at high speed.** At M0 = 2.0, overall efficiency with afterburner is 0.22 against 0.12 at M0 = 0.9 (fig 09). The jet velocity is then closer to the flight speed, so η_p improves. This is why the F-4 and F-104 relied on afterburning for Mach 2 flight.
4. **Altitude:** above 11 km T0 is constant (isothermal layer), so specific thrust, TSFC and efficiencies stop changing. Thrust keeps falling with air density: 72 kN at sea level against 9 kN at 17 km for Tt7 = 1300 K.
5. **Sensitivity** (fig 08): the nozzle, compressor and turbine efficiencies and Tt4 move specific thrust most. Afterburner combustion efficiency mainly moves TSFC (±3.5 %), with almost no effect on thrust because Tt7 is fixed.
6. **Model limits:** the analysis is on-design, the nozzle is assumed fully expanded, and component efficiencies are assumed. These explain the remaining 6–8 % TSFC error against the published data.

## Still to do

- [ ] Run NASA EngineSimU for the 14 cases in `validation/enginesim_cases.csv` (afterburner engine, design mode), fill the `es_*` columns, then run `python scripts/enginesim_compare.py plot`.
- [ ] Confirm with the instructor that the J79 isn't taken by another group (Group 3 also has an afterburning turbojet).
- [ ] Engine sketch and component description for section (a).
- [ ] Write the report (~15 pages).

## Report outline

1. Introduction — afterburning turbojet, J79 history (B-58, F-104, F-4, Kfir).
2. (a) Engine details — data table above, sketch with stations 0–9, components.
3. (b) Method — assumptions, `docs/equations.pdf`, `docs/flowchart.png`, code structure, tests (code in appendix).
4. (c) Ideal vs real — design-point table, T–s diagram, loss cascade, fig 05.
5. (d) Parametric and sensitivity — figs 04, 06, 07, 08, 09.
6. Validation — published data (fig 01) and EngineSim (fig 10).
7. (e) Discussion and conclusions — points 1–6 above.

## Sources

1. [General Electric J79 — Military Wiki (Wikipedia mirror)](https://military-history.fandom.com/wiki/General_Electric_J79): J79-GE-17 specifications and variants.
2. Mattingly, Heiser & Pratt, *Aircraft Engine Design*, 2nd ed., appendix C ([GlobalSpec excerpt](https://www.globalspec.com/reference/31612/203279/appendix-c-gas-turbine-engine-data)): J79-GE-17 row.
3. [GE Aerospace J79 datasheet](https://geaerospace.com/sites/default/files/datasheet-J79.pdf): applications, thrust class.
4. J. D. Mattingly, *Elements of Propulsion: Gas Turbines and Rockets*, AIAA, 2006, §5.6 and ch. 7.
5. [NASA Glenn EngineSimU](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/enginesimu/).

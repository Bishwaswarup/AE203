# J79-GE-17 afterburning turbojet — cycle analysis

**AE203 Assignment 2026 · Group 8:** Raviteja, Adla Narmadh Reddy, Bishwaswarup Nayak, Yug Nischay, Ishaan Rahul Shukla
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

Component values are the group's choices, typical of a 1950s–60s turbojet (Mattingly, table 6.2), because GE does not publish them. They are the same values used in the hand calculation in the report:

| Quantity | Value |
|---|---|
| Intake / compressor / turbine efficiency | ηd 0.95 · ηc 0.85 · ηt 0.89 |
| Main burner | ηb 0.98 · πb 0.96 |
| Shaft (mechanical) efficiency | ηm 0.99 |
| Afterburner | ηab 0.96 · πab 0.94 (unlit duct loss neglected) |
| Nozzle | ηn 0.97, fully expanded |
| Fuel | Qv 43.1 MJ/kg |
| Gas properties | air γ 1.40, cp 1005 · combustion gas γ 1.33, cp 1148 · afterburner gas γ 1.30, cp 1244 J/(kg·K) |
| Design afterburner exit temperature | Tt7 = 1950 K |

The analysis is on-design: πc and Tt4 are fixed at every flight condition, and the air mass flow scales at constant corrected flow.

## Results

**Validation, sea-level static** (`results/tables/01_validation_published_SLS.md`, fig 01):

| | Published | This code | Error |
|---|---|---|---|
| Dry thrust | 52.9 kN | 54.1 kN | +2.2 % |
| Dry TSFC | 0.850 | 0.891 lb/(lbf·h) | +4.8 % |
| Afterburner thrust | 79.3 kN | 79.3 kN at Tt7 = 1840 K (81.9 kN at the design 1950 K) | calibrated |
| Afterburner TSFC | 1.965 | 1.746 lb/(lbf·h) | −11 % |

**Design point: sea level, M0 = 0.9, Tt7 = 1950 K** (`02_design_point_ideal_vs_real.md`). This is the same case as the report's worked example:

| | Ideal dry | Real dry | Ideal AB | Real AB |
|---|---|---|---|---|
| F/ṁa [N·s/kg] | 527 | 423 | 963 | 839 |
| TSFC [mg/(N·s)] | 22.4 | 35.7 | 39.1 | 63.6 |
| η th / p / o | 0.59 / 0.54 / 0.32 | 0.33 / 0.60 / 0.20 | 0.47 / 0.39 / 0.18 | 0.25 / 0.45 / 0.11 |

**Tt7 × altitude study at M0 = 0.9** (figs 04–07), raising Tt7 from 1300 to 2200 K:
- at sea level, F/ṁa rises from 610 to 920 N·s/kg and TSFC from 52 to 67 mg/(N·s);
- at 11 km and above, F/ṁa rises from 795 to 1154 N·s/kg and TSFC from 43 to 55 mg/(N·s);
- overall efficiency falls from about 0.14 to 0.11.

**NASA EngineSimU 1.8a** (afterburner engine, design mode, Gam(T); all 14 cases in `validation/enginesim_cases.csv`, fig 10, `results/tables/08_enginesim_comparison.csv`):
- specific thrust agrees within 1–6 % in every case (the code is slightly higher: its nozzle is fully expanded, EngineSim's is left under-expanded);
- the code's TSFC is 17–29 % higher, because EngineSim has no afterburner efficiency or pressure-loss input and uses temperature-dependent gas properties. With ηab = 1 and the turbine gas properties in the afterburner, the code's case-4 TSFC falls from 1.813 to 1.624, halving the gap;
- against the published maximum-afterburner TSFC (1.965), the code is closer (−11 %) than EngineSim (about −28 % at the same Tt7).

**Figures** in `results/figures/`: 01 validation · 02 T–s ideal vs real · 03 loss cascade · 04 parametric (real, ideal) · 05 ideal vs real vs Tt7 · 06 augmentation ratios · 07 contour maps · 08 sensitivity tornado · 09 effect of flight Mach (at 11 km) · 10 EngineSimU comparison.

## Points for the discussion (section e)

1. **What the afterburner buys and costs.** At Tt7 = 1950 K it gives 1.99× the dry thrust at sea level (1.71× at 11 km), for 1.79× the TSFC (1.64× at 11 km). Burning at the low pressure behind the turbine is thermodynamically poor: η_th drops from 0.33 to 0.25 at sea level.
2. **Propulsive efficiency also falls,** because the jet is faster (V9 rises from 718 to 1088 m/s). Both effects lower overall efficiency, which is why afterburners are used only for take-off, transonic acceleration and combat.
3. **The afterburner pays off better at high speed.** At 11 km, overall efficiency with afterburner is 0.23 at M0 = 2.0 against 0.12 at M0 = 0.9 (fig 09), because the jet velocity is closer to the flight speed. This is why the F-4 and F-104 relied on afterburning for Mach 2 flight.
4. **Altitude:** above 11 km T0 is constant (isothermal layer), so specific thrust, TSFC and efficiencies stop changing. Thrust keeps falling with air density: at Tt7 = 1950 K it drops from 99 kN at sea level to 13 kN at 17 km.
5. **Sensitivity** (fig 08): turbine and compressor efficiency, Tt4 and nozzle efficiency move specific thrust most. Afterburner combustion efficiency mainly moves TSFC (+4.7 % at 0.90, −2.8 % at 1.00), with under 0.5 % effect on thrust because Tt7 is fixed.
6. **Model limits:** the analysis is on-design, the nozzle is assumed fully expanded, and component efficiencies are assumed. These explain the remaining 5–11 % TSFC error against the published data.

## Still to do

- [x] Run NASA EngineSimU for the 14 cases in `validation/enginesim_cases.csv` and plot the comparison (fig 10).
- [ ] Confirm with the instructor that the J79 isn't taken by another group (Group 3 also has an afterburning turbojet).
- [x] Engine sketch and component description for section (a): the report uses the USAF J79-GE-3B airflow cutaway (public domain) with station numbers.
- [x] Write the report (~15 pages).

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

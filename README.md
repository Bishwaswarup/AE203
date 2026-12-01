# AE203: Propulsion, put to the test

**Two classic engines. Real cycle models. Performance across the flight envelope.**

Group 8's AE203 project uses Python to investigate how flight conditions and engine design shape thrust, fuel use, and efficiency—from a Mach 2.8 ramjet to an afterburning turbojet.

| Engine | Study | The question |
|---|---|---|
| **General Electric J79-GE-17** afterburning turbojet | Task 3 · afterburner exit temperature and altitude | What does extra afterburner heat buy in thrust—and what does it cost in fuel? |
| **Marquardt RJ43-MA-11** ramjet | Task 8 · Mach number and altitude | Where does a ramjet perform best, and how do real-cycle losses shift that optimum? |

## See them run

| J79: the nozzle opens as the afterburner heats up | RJ43: thrust across Mach number and altitude |
|---|---|
| ![J79 on a thrust stand](j79_afterburner/visualization/j79-stand/j79-stand.gif) | ![RJ43 ramjet on a thrust stand](ramjet_rj43/visualization/ramjet-stand/ramjet-stand.gif) |

Both figures are built with the [Anatomy](https://github.com/wheresryan22/anatomy) isometric kit, and every number on them is computed live by the same cycle model as the analysis.

## Explore the projects

- [J79 afterburning turbojet](j79_afterburner/) — ideal and real cycles, published-data checks, altitude and temperature sweeps, sensitivity analysis, report-ready figures, and an interactive engine visualization.
- [RJ43 ramjet](ramjet_rj43/) — ideal and real cycles, Mach/altitude sweeps, optimum-Mach analysis, sensitivity studies, and an interactive engine visualization.
- [Open the J79 visualization](j79_afterburner/visualization/j79-stand/j79-stand-light.html) · [Open the RJ43 visualization](ramjet_rj43/visualization/ramjet-stand/ramjet-stand-light.html)

Each project folder has its own README with the model, assumptions, results, sources, and next steps.

## Get started

Requires Python 3.9 or newer. From a terminal:

```bash
git clone https://github.com/Bishwaswarup/AE203.git
cd AE203
bash setup.sh
source .venv/bin/activate
```

The setup script installs dependencies, runs both test suites, regenerates the analysis results and EngineSim case sheets, and builds both visualizations when Node.js is available.

## How the models work

Both studies compare ideal and real engine cycles using atmospheric properties, component efficiencies, and pressure losses. Parametric sweeps explore engine performance across flight conditions; tests check core calculations against physical limits and reference values.

The cycle analysis follows J. D. Mattingly's *Elements of Propulsion: Gas Turbines and Rockets* and the US Standard Atmosphere 1976. Equations, flowcharts, validation notes, generated tables, and figures are documented in the project folders.

**Group 8:** Raviteja · Adla Narmadh Reddy · Bishwaswarup Nayak · Yug Nischay · Ishaan Rahul Shukla

# AE203 Assignment 2026 — Group 8

Raviteja · Adla Narmadh Reddy · Bishwaswarup Nayak · Yug Nischay · Ishan Rahul Shukla

Engine cycle analysis codes for the AE203 assignment, written in Python and checked against published engine data and NASA EngineSimU.

| Folder | Engine | Task | Status |
|---|---|---|---|
| [`j79_afterburner/`](j79_afterburner/) | **General Electric J79-GE-17**, afterburning turbojet | Task 3: Tt7 and altitude | **Main project**: code, results, equations, flowchart done; EngineSim runs and report to do |
| [`ramjet_rj43/`](ramjet_rj43/) | Marquardt RJ43 ramjet | Task 8: M0 and altitude | Earlier work, complete |

## Setup (macOS / Linux)

```bash
git clone <this repo> ae203 && cd ae203
bash setup.sh                 # creates .venv, installs requirements, runs all tests and analyses
source .venv/bin/activate
```

Each folder has its own README with the method, results, assumptions and sources.

## Method

The codes follow J. D. Mattingly, *Elements of Propulsion: Gas Turbines and Rockets* (AIAA, 2006):
- an ideal cycle;
- a real cycle with component efficiencies, pressure losses and separate gas properties;
- the US Standard Atmosphere 1976.

The equations are listed in each folder's `docs/equations.pdf`.

# Renewable Energy Integration & Security of Supply Analysis

**A techno-economic power system study using pandapower**  
*Inspired by the VerSEAS research project — TU Dresden Chair of Energy Economics*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![pandapower](https://img.shields.io/badge/pandapower-3.4.0-orange)](https://pandapower.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## Motivation

As Europe accelerates its energy transition, integrating extreme shares of renewable energy into existing transmission grids raises fundamental questions about **security of supply**, **voltage stability**, and **network losses**. This project explores these questions quantitatively using load flow analysis on a standard IEEE 9-bus test network under four renewable penetration scenarios — directly reflecting the research agenda of the [VerSEAS project](https://tu-dresden.de/bu/wirtschaft/bwl/ee2/forschung/projekte/verseas) at TU Dresden.

---

## Research Questions

1. How do increasing renewable shares affect **transmission losses**?
2. What are the **voltage stability** implications of displacing conventional generators with distributed solar PV and wind?
3. How does renewable penetration affect the **Security of Supply (SoS) index** — i.e., the share of local demand met by local generation?
4. At what penetration level do **network violations** first appear?

---

## Methodology

### Network Model
- **IEEE 9-bus test system** — standard benchmark for power system studies
- 9 buses, 9 transmission lines, 3 load nodes (industrial, commercial, residential: 315 MW total)
- Voltage level: 345 kV transmission

### Scenarios

| Scenario | Renewable Share | Conventional | Solar PV | Wind |
|----------|----------------|--------------|----------|------|
| Baseline | 0% | 248 MW | 0 MW | 0 MW |
| Near-term | 30% | 174 MW | 41 MW | 33 MW |
| Mid-term | 60% | 99 MW | 82 MW | 67 MW |
| VerSEAS | 100% | 0 MW | 136 MW | 112 MW |

Renewable capacity replaces conventional generation proportionally. Solar PV is sited at the industrial load bus (Bus 5); wind generation at the transmission node (Bus 7), reflecting typical siting decisions in German energy infrastructure.

### Load Flow Analysis
- Newton-Raphson power flow solver (`pandapower.runpp`)
- Metrics collected per scenario:
  - Active power losses (MW)
  - Bus voltage profile (p.u.) — violations flagged outside [0.95, 1.05] p.u.
  - Maximum line loading (%)
  - Security of Supply Index = Local Generation / Total Load

---

## Results

| Scenario | Grid Loss (MW) | Min Voltage (p.u.) | Voltage Violations | Max Line Load (%) | SoS Index |
|----------|---------------|--------------------|--------------------|------------------|-----------|
| 0% (Baseline) | 0.36 | 1.025 | 0 | 29.6% | 0.786 |
| 30% (Near-term) | 0.25 | 1.025 | 0 | 24.8% | 0.786 |
| 60% (Mid-term) | 0.22 | 1.025 | 0 | 24.3% | 0.787 |
| 100% (VerSEAS) | 0.30 | 1.025 | 0 | 23.6% | 0.786 |

![Analysis Results](renewable_grid_analysis.png)

---

## Key Findings

- **Transmission losses decrease** as renewable share rises from 0% to 60% (0.36 → 0.22 MW), due to local generation reducing long-distance power flows. At 100%, losses increase slightly (0.30 MW) as generation topology shifts.
- **Voltage stability is maintained** across all scenarios — no violations detected within the IEEE 9-bus topology, suggesting the network has headroom for renewable integration at the transmission level.
- **Line loading decreases** with higher renewable penetration (29.6% → 23.6%), indicating improved utilisation of existing infrastructure.
- **Security of Supply remains stable** (~0.786) across all scenarios in this simplified model — a key finding echoing VerSEAS findings that network topology plays a critical role in SoS outcomes at high renewable shares.

> **Limitation:** Real-world SoS analysis requires time-series modelling of renewable variability and storage. This steady-state analysis represents a snapshot under nominal generation conditions.

---

## Project Structure

```
renewable-grid-analysis/
├── renewable_grid_analysis.py   # Main analysis script
├── scenario_results.csv         # Exported results table
├── renewable_grid_analysis.png  # Visualisation output
└── README.md                    # This file
```

---

## Installation & Usage

```bash
# Clone the repository
git clone https://github.com/J4jatin/renewable-grid-analysis.git
cd renewable-grid-analysis

# Install dependencies
pip install pandapower matplotlib numpy pandas

# Run the analysis
python renewable_grid_analysis.py
```

---

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| pandapower | ≥3.4 | Power system modelling & load flow |
| numpy | ≥1.24 | Numerical computation |
| pandas | ≥2.0 | Data handling & export |
| matplotlib | ≥3.7 | Visualisation |

---

## Further Work

- Time-series simulation with real solar/wind capacity factor profiles (ENTSO-E data)
- Incorporation of sector coupling (heat pumps, electrolysers) as in VerSEAS
- Flow-based market coupling constraints (building on MUst project methodology)
- Storage dispatch optimisation under high renewable penetration

---

## Author

**Jattin Shah**  
MSc Applied Artificial Intelligence — TU Dresden  
B.Tech Electrical Engineering — Punjab Engineering College  
[GitHub](https://github.com/J4jatin) · [LinkedIn](https://linkedin.com/in/jattin-shah)

---

*This project was developed as part of a self-directed study into energy system modelling,  
aligned with the research agenda of the TU Dresden Chair of Energy Economics (Prof. Dr. Dominik Möst).*

# Lunar IoT LoRa Simulation

> **A Comparative Evaluation of LoRa Mesh, Peer-to-Peer and Satellite Communication Systems for Lunar IoT Applications**

> Nouman Nteli Impraim
> Department of Software Engineering
> Istanbul Sabahattin Zaim University
>
> Dr. Şengül Bayrak
> Department of Computer Engineering
> Istanbul Sabahattin Zaim University

> _Supported by IZU BAP Project No. 2025-BAP-100-054_

---

## Overview

This repository contains the simulation framework used to produce all results and figures in the paper. Three communication architectures are evaluated under a physics-based lunar environment model:

| Architecture | PDR (%)   | Latency (ms) | Energy (J/pkt) |
| ------------ | --------- | ------------ | -------------- |
| **Mesh**     | **97.06** | 724          | 0.17           |
| P2P          | 23.60     | **319**      | **0.08**       |
| Satellite    | 74.15     | 2 079        | 0.24           |

---

## Lunar Environment Model

The simulator reproduces the key challenges of the lunar surface:

| Factor                  | Value / Effect                                |
| ----------------------- | --------------------------------------------- |
| Temperature (day)       | +130 °C → +50 mJ cooling overhead per packet  |
| Temperature (night)     | −170 °C → +100 mJ heating overhead per packet |
| Day / night cycle       | 14 Earth days each (28-day full cycle)        |
| Radiation (baseline)    | BER = 10⁻⁶                                    |
| Radiation (solar flare) | BER = 10⁻³ (×1000), 5 % probability per tick  |
| Crater NLOS loss        | +15 dB                                        |
| Regolith absorption     | +1.5 dB                                       |
| Atmosphere              | 0 dB (vacuum)                                 |
| Satellite altitude      | 400 km, 2-hour orbital period                 |

---

## Repository Structure

```
LUNAR-IOT-SIMULATION/
├── main.py                 # Entry point – runs all scenarios
├── requirements.txt
├── src/
│   ├── environment.py      # LunarEnvironment: temperature, radiation, day/night cycle
│   ├── models.py           # LoRaNode, SatelliteOrbit data classes
│   ├── channel.py          # Path-loss model, link budget, airtime, energy
│   ├── simulator.py        # LunarLoRaSimulator – mesh / P2P / satellite scenarios
│   └── visualize.py        # All paper figures (Figs 1–8), IEEE B&W style
├── figures/                # Generated PNG figures (created on first run)
└── results/                # JSON output (created on first run)
```

---

## Installation

```bash
git clone https://github.com/noumanimpra/LUNAR-IOT-SIMULATION.git
cd LUNAR-IOT-SIMULATION.
pip install -r requirements.txt
```

Python ≥ 3.9 is required.

---

## Usage

### Run all scenarios (25 nodes, default seed)

```bash
python main.py
```

### Custom options

```bash
python main.py --nodes 30        # change node count
python main.py --seed 0          # different random seed
python main.py --no-figures      # skip figure generation
```

### Run a single scenario programmatically

```python
from src.simulator import LunarLoRaSimulator

sim     = LunarLoRaSimulator(scenario="mesh", n_nodes=25, seed=42)
results = sim.run()

print(f"PDR: {results['pdr']:.2f}%")
```

### Generate figures only

```python
from src.visualize import generate_all_figures
generate_all_figures(all_results)   # all_results: dict of scenario → results
```

---

## Output

After running `main.py`, two directories are created:

**`figures/`** — eight PNG files (300 dpi):

| File                              | Description                       |
| --------------------------------- | --------------------------------- |
| `fig1_topology_mesh.png`          | Mesh network layout               |
| `fig2_topology_p2p.png`           | P2P network layout                |
| `fig3_topology_satellite.png`     | Satellite network layout          |
| `fig4_performance_comparison.png` | PDR / Latency / Energy bar charts |
| `fig5_hop_distribution.png`       | Hop-count distribution (mesh)     |
| `fig6_thermal_impact.png`         | Thermal overhead per scenario     |
| `fig7_radiation_impact.png`       | PDR under three radiation levels  |
| `fig8_scalability.png`            | PDR vs node count                 |

**`results/lunar_results.json`** — numerical summary:

```json
{
  "mesh": {
    "pdr": 97.06,
    "corruption_rate": 2.94,
    "avg_latency_ms": 724,
    "avg_energy_J": 0.17
  },
  "p2p": {
    "pdr": 23.6,
    "corruption_rate": 0.4,
    "avg_latency_ms": 319,
    "avg_energy_J": 0.08
  },
  "satellite": {
    "pdr": 74.15,
    "corruption_rate": 1.85,
    "avg_latency_ms": 2079,
    "avg_energy_J": 0.24
  }
}
```

---

## Channel Model

The total path loss follows Equation (1) from the paper:

```
PL_total = PL_FSPL + PL_terrain + PL_regolith + PL_thermal
```

where:

- **PL_FSPL** = 20·log₁₀(d) + 20·log₁₀(f) − 147.55 (free-space, no atmosphere)
- **PL_terrain** = 15 dB if sender or receiver is inside a crater, else 0 dB
- **PL_regolith** = 1.5 dB (lunar dust surface absorption)
- **PL_thermal** = 2.0 dB (day) / 3.0 dB (night) / 0.5 dB (nominal)

---

## LoRa Physical-Layer Parameters

| Parameter            | Mesh / P2P  | Satellite |
| -------------------- | ----------- | --------- |
| Frequency            | 433 MHz     | 433 MHz   |
| Bandwidth            | 125 kHz     | 125 kHz   |
| Spreading Factor     | SF9         | SF12      |
| Coding Rate          | 4/5         | 4/5       |
| Tx Power             | 14 dBm      | 14 dBm    |
| Receiver Sensitivity | −114.25 dBm | −137 dBm  |

---

## Reproducibility

All scenarios use `numpy.random.seed(42)` by default. Passing `--seed <N>` to `main.py` overrides this. Each scenario in the paper was averaged over 50 independent runs; the reported standard deviation corresponds to a margin of error below 3 %.

---

## Citation

If you use this simulation framework, please cite:

```bibtex
@INPROCEEDINGS{11672553,
  author={Impraim, Nouman Nteli and Bayrak, Şengül},
  booktitle={2026 11th International Conference on Recent Advances in Air and Space Technologies (RAST)}, 
  title={A Comparative Evaluation of LoRa Mesh, Peer-to-Peer and Satellite Communication Systems for Lunar IoT Applications}, 
  year={2026},
  volume={},
  number={},
  pages={1-6},
  keywords={Moon;Internet of Things;Architecture;Computer architecture;Modeling;Distance measurement;Energy;LoRa;Mesh networks;Satellites;LoRa;lunar communications;mesh networks;internet of things;space infrastructure;radiation effects},
  doi={10.1109/RAST69551.2026.11672553}}

```

---

## License

MIT License. See [LICENSE](https://github.com/noumanimpra/LUNAR-IOT-SIMULATION/blob/main/LICENSE) for details.

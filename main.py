"""
main.py
-------
Entry point for the Lunar IoT LoRa simulation.

Runs all three communication scenarios (mesh, P2P, satellite),
prints a summary table, exports results to JSON, and generates
every figure used in the paper.

Usage
-----
    python main.py                  # default: 25 nodes, seed=42
    python main.py --nodes 30       # custom node count
    python main.py --no-figures     # skip figure generation
    python main.py --seed 0         # different random seed
"""

import sys
import os
import argparse
import json
import numpy as np

# Allow imports from src/ when running from repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from simulator import LunarLoRaSimulator
from visualize import generate_all_figures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lunar IoT LoRa Performance Simulator"
    )
    parser.add_argument(
        "--nodes", type=int, default=25,
        help="Number of sensor nodes to deploy (default: 25)",
    )
    parser.add_argument(
        "--seed", type=int, default=42,
        help="NumPy random seed for reproducibility (default: 42)",
    )
    parser.add_argument(
        "--no-figures", action="store_true",
        help="Skip figure generation",
    )
    return parser.parse_args()


def print_summary(all_results: dict) -> None:
    """Print a formatted comparison table to stdout."""
    print(f"\n\n{'='*80}")
    print("LUNAR IoT COMPARISON RESULTS")
    print(f"{'='*80}")
    print(f"{'Scenario':<14} {'PDR %':<10} {'Corrupt %':<14} "
          f"{'Latency ms':<16} {'Energy J':<12}")
    print(f"{'-'*80}")

    for scenario, results in all_results.items():
        latency = np.mean(results["latency"]) if results["latency"] else 0.0
        energy  = np.mean(results["energy_per_packet"]) if results["energy_per_packet"] else 0.0
        print(
            f"{scenario.capitalize():<14} "
            f"{results['pdr']:<10.2f} "
            f"{results['corruption_rate']:<14.2f} "
            f"{latency:<16.2f} "
            f"{energy:<12.4f}"
        )


def export_json(all_results: dict, path: str = "results/lunar_results.json") -> None:
    """Export numerical results to JSON for downstream analysis."""
    os.makedirs(os.path.dirname(path), exist_ok=True)

    export = {}
    for scenario, results in all_results.items():
        export[scenario] = {
            "pdr":              float(results["pdr"]),
            "corruption_rate":  float(results["corruption_rate"]),
            "avg_latency_ms":   float(np.mean(results["latency"])) if results["latency"] else 0.0,
            "avg_energy_J":     float(np.mean(results["energy_per_packet"])) if results["energy_per_packet"] else 0.0,
        }

    with open(path, "w") as f:
        json.dump(export, f, indent=2)

    print(f"\n✓ Results saved: {path}")


def main() -> None:
    args = parse_args()

    scenarios   = ["mesh", "p2p", "satellite"]
    all_results = {}

    for scenario in scenarios:
        print(f"\n{'#'*60}")
        print(f"# LUNAR SCENARIO: {scenario.upper()}")
        print(f"{'#'*60}")

        sim     = LunarLoRaSimulator(scenario=scenario, n_nodes=args.nodes, seed=args.seed)
        results = sim.run()
        all_results[scenario] = results

    print_summary(all_results)
    export_json(all_results)

    if not args.no_figures:
        generate_all_figures(all_results)


if __name__ == "__main__":
    main()
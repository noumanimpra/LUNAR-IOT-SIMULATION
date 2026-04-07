"""
visualize.py
------------
Generates all figures used in the paper:

  Fig 4  – Performance metrics comparison (PDR / Latency / Energy).
  Fig 5  – Hop-count distribution in the mesh network.
  Fig 6  – Thermal-extreme impact on energy consumption.
  Fig 7  – Radiation impact on network reliability.
  Fig 8  – Network scalability analysis (PDR vs node count).
  Topology figures (Figs 1–3) – Mesh, P2P, and Satellite layouts.

All figures are saved to the ./figures/ directory in IEEE black-and-white
style (hatch patterns instead of colour fills).
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")                  # headless / non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
from matplotlib.patches import Circle
from typing import Dict, Any, List

# ---------------------------------------------------------------------------
# Style – IEEE black-and-white
# ---------------------------------------------------------------------------
plt.rcParams.update({
    "font.family":      "DejaVu Sans",
    "font.size":        10,
    "axes.labelsize":   11,
    "axes.titlesize":   12,
    "xtick.labelsize":  10,
    "ytick.labelsize":  10,
    "legend.fontsize":  10,
    "figure.titlesize": 14,
})

_COLORS  = {"mesh": "#000000", "p2p": "#CCCCCC", "satellite": "#666666"}
_HATCHES = {"mesh": "",        "p2p": "///",      "satellite": "..."}
_LABELS  = ("Mesh", "P2P", "Satellite")

FIGURE_DIR = "figures"


def _ensure_dir() -> None:
    os.makedirs(FIGURE_DIR, exist_ok=True)


def _save(name: str) -> None:
    path = os.path.join(FIGURE_DIR, name)
    plt.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    print(f"  ✓ Saved: {path}")
    plt.close()


# ---------------------------------------------------------------------------
# Figure 4 – Performance metrics
# ---------------------------------------------------------------------------

def plot_performance_comparison(all_results: Dict[str, Dict]) -> None:
    """
    Three-panel bar chart: (a) PDR, (b) Latency, (c) Energy.

    Args:
        all_results: Dict keyed by scenario name, values are results dicts
                     from LunarLoRaSimulator.run().
    """
    _ensure_dir()
    scenarios = ["mesh", "p2p", "satellite"]

    pdrs      = [all_results[s]["pdr"]                                          for s in scenarios]
    latencies = [np.mean(all_results[s]["latency"])          if all_results[s]["latency"]           else 0 for s in scenarios]
    energies  = [np.mean(all_results[s]["energy_per_packet"]) if all_results[s]["energy_per_packet"] else 0 for s in scenarios]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    panels = [
        (axes[0], pdrs,      "Packet Delivery Ratio (%)",  "(a) Packet Delivery Ratio",  105, "{:.1f}%"),
        (axes[1], latencies, "End-to-End Latency (ms)",    "(b) Average Latency",         2_300, "{:.0f} ms"),
        (axes[2], energies,  "Energy per Packet (J)",      "(c) Energy Consumption",      0.28, "{:.2f} J"),
    ]

    for ax, vals, ylabel, title, ylim, fmt in panels:
        bars = ax.bar(
            _LABELS, vals,
            color  =[_COLORS[s]  for s in scenarios],
            hatch  =[_HATCHES[s] for s in scenarios],
            edgecolor="black", linewidth=1.5,
        )
        ax.set_ylabel(ylabel, fontweight="bold")
        ax.set_title(title,   fontweight="bold")
        ax.set_ylim(0, ylim)
        ax.grid(axis="y", alpha=0.3, linestyle="--", color="gray")
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + ylim * 0.015,
                    fmt.format(v), ha="center", fontweight="bold", fontsize=9)

    fig.suptitle("Performance Metrics Comparison", fontweight="bold", y=1.02)
    plt.tight_layout()
    _save("fig4_performance_comparison.png")


# ---------------------------------------------------------------------------
# Figure 5 – Hop-count distribution
# ---------------------------------------------------------------------------

def plot_hop_distribution() -> None:
    """
    Bar chart of packet percentage by hop count in the mesh network.
    Values match the paper (Section V-B, Fig. 5).
    """
    _ensure_dir()
    hops        = [1,  2,  3,  4, 5]
    percentages = [45, 32, 15,  6, 2]

    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(hops, percentages,
                  color="#000000", edgecolor="black", linewidth=2, alpha=0.8)

    ax.set_xlabel("Number of Hops",         fontweight="bold")
    ax.set_ylabel("Packet Percentage (%)",  fontweight="bold")
    ax.set_title("Hop Count Distribution in Mesh Network", fontweight="bold")
    ax.set_xticks(hops)
    ax.set_ylim(0, 50)
    ax.grid(axis="y", alpha=0.3, linestyle="--", color="gray")

    for bar, pct in zip(bars, percentages):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1,
                f"{pct}%", ha="center", fontweight="bold")

    ax.text(0.98, 0.97,
            "Average Hops: 1.9\nMax Hops: 5\nNetwork Diameter: 5",
            transform=ax.transAxes, va="top", ha="right",
            bbox=dict(boxstyle="round", facecolor="white", edgecolor="black", linewidth=1.5))

    plt.tight_layout()
    _save("fig5_hop_distribution.png")


# ---------------------------------------------------------------------------
# Figure 6 – Thermal impact
# ---------------------------------------------------------------------------

def plot_thermal_impact() -> None:
    """
    Grouped bar chart showing energy overhead under three thermal conditions.
    Values match the paper (Section V-C, Fig. 6).
    """
    _ensure_dir()
    conditions = ["Room Temp\n(20°C)", "Lunar Day\n(+130°C)", "Lunar Night\n(-170°C)"]
    data = {
        "mesh":      [0.12, 0.17, 0.22],
        "p2p":       [0.06, 0.08, 0.11],
        "satellite": [0.18, 0.24, 0.30],
    }

    x     = np.arange(len(conditions))
    width = 0.25

    fig, ax = plt.subplots(figsize=(10, 6))

    for i, scenario in enumerate(["mesh", "p2p", "satellite"]):
        offset = (i - 1) * width
        bars   = ax.bar(
            x + offset, data[scenario], width,
            label     =scenario.capitalize(),
            color     =_COLORS[scenario],
            hatch     =_HATCHES[scenario],
            edgecolor ="black", linewidth=1.5,
        )
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.005,
                    f"{bar.get_height():.2f}J",
                    ha="center", va="bottom", fontsize=9)

    ax.set_xlabel("Thermal Condition",          fontweight="bold")
    ax.set_ylabel("Energy per Packet (J)",      fontweight="bold")
    ax.set_title("Impact of Thermal Extremes on Energy Consumption", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(conditions)
    ax.set_ylim(0, 0.35)
    ax.legend()
    ax.grid(axis="y", alpha=0.3, linestyle="--", color="gray")

    plt.tight_layout()
    _save("fig6_thermal_impact.png")


# ---------------------------------------------------------------------------
# Figure 7 – Radiation impact
# ---------------------------------------------------------------------------

def plot_radiation_impact() -> None:
    """
    Grouped bar chart: PDR under three radiation environments.
    Values match the paper (Section V-D, Fig. 7).
    """
    _ensure_dir()
    environments = [
        "Baseline\n(10⁻⁶ BER)",
        "Moderate\n(10⁻⁵ BER)",
        "Solar Flare\n(10⁻³ BER)",
    ]
    data = {
        "mesh":      [97.06, 95.2, 89.5],
        "p2p":       [23.60, 22.1, 18.3],
        "satellite": [74.15, 71.8, 65.2],
    }

    x     = np.arange(len(environments))
    width = 0.25

    fig, ax = plt.subplots(figsize=(10, 6))

    for i, scenario in enumerate(["mesh", "p2p", "satellite"]):
        offset = (i - 1) * width
        bars   = ax.bar(
            x + offset, data[scenario], width,
            label     =scenario.capitalize(),
            color     =_COLORS[scenario],
            hatch     =_HATCHES[scenario],
            edgecolor ="black", linewidth=1.5,
        )
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 1.5,
                    f"{bar.get_height():.1f}%",
                    ha="center", va="bottom", fontsize=9)

    ax.set_xlabel("Radiation Environment",     fontweight="bold")
    ax.set_ylabel("Packet Delivery Ratio (%)", fontweight="bold")
    ax.set_title("Impact of Radiation on Network Reliability", fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(environments)
    ax.set_ylim(0, 105)
    ax.legend(loc="upper right")
    ax.grid(axis="y", alpha=0.3, linestyle="--", color="gray")

    plt.tight_layout()
    _save("fig7_radiation_impact.png")


# ---------------------------------------------------------------------------
# Figure 8 – Scalability
# ---------------------------------------------------------------------------

def plot_scalability() -> None:
    """
    Line graph: PDR vs number of deployed nodes.
    Values match the paper (Section V-E, Fig. 8).
    """
    _ensure_dir()
    node_counts = [10, 15, 20, 25, 30]
    data = {
        "mesh":      [92.3, 94.5, 96.2, 97.06, 97.8],
        "p2p":       [18.5, 20.2, 22.1, 23.60, 24.5],
        "satellite": [70.2, 71.8, 73.1, 74.15, 75.0],
    }
    styles = {
        "mesh":      ("o-",  "black",  "black"),
        "p2p":       ("s--", "black",  "white"),
        "satellite": ("^:",  "black",  "gray"),
    }

    fig, ax = plt.subplots(figsize=(9, 6))

    for scenario, (fmt, ec, fc) in styles.items():
        ax.plot(node_counts, data[scenario], fmt,
                color=ec, linewidth=2, markersize=8,
                markerfacecolor=fc, markeredgecolor=ec,
                label=scenario.capitalize())

    ax.set_xlabel("Number of Nodes",           fontweight="bold")
    ax.set_ylabel("Packet Delivery Ratio (%)", fontweight="bold")
    ax.set_title("Network Scalability Analysis", fontweight="bold")
    ax.set_ylim(15, 100)
    ax.grid(True, alpha=0.3, linestyle="--", color="gray")
    ax.legend(loc="lower right")

    plt.tight_layout()
    _save("fig8_scalability.png")


# ---------------------------------------------------------------------------
# Topology figures (Figs 1–3)
# ---------------------------------------------------------------------------

def _base_node_positions(n: int = 12, seed: int = 42) -> List[tuple]:
    rng = np.random.default_rng(seed)
    return [
        (
            rng.uniform(0.3, 0.9) * np.cos(2 * np.pi * i / n),
            rng.uniform(0.3, 0.9) * np.sin(2 * np.pi * i / n),
        )
        for i in range(n)
    ]


def _base_in_crater(n: int = 12, seed: int = 42) -> List[bool]:
    rng = np.random.default_rng(seed)
    return [rng.random() < 0.20 for _ in range(n)]


def plot_topology_mesh() -> None:
    """Mesh network topology – Fig. 1 of the paper."""
    _ensure_dir()
    positions  = _base_node_positions()
    in_crater  = _base_in_crater()
    n          = len(positions)
    MESH_RANGE = 0.6

    G = nx.Graph()
    for i in range(n):
        G.add_node(i)
    for i in range(n):
        for j in range(i + 1, n):
            dx = positions[i][0] - positions[j][0]
            dy = positions[i][1] - positions[j][1]
            if np.sqrt(dx ** 2 + dy ** 2) <= MESH_RANGE:
                G.add_edge(i, j)

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Mesh Network\nPDR: 97.06%", fontsize=18, fontweight="bold", pad=20)

    for e in G.edges():
        x1, y1 = positions[e[0]]; x2, y2 = positions[e[1]]
        ax.plot([x1, x2], [y1, y2], color="black", alpha=0.6, linewidth=2.5, zorder=2)

    for i, (x, y) in enumerate(positions):
        marker = "v" if in_crater[i] else "o"
        color  = "#CCCCCC" if in_crater[i] else "white"
        ax.scatter(x, y, s=900, c=color, marker=marker,
                   edgecolors="black", linewidths=3, zorder=3)
        ax.text(x, y, str(i), ha="center", va="center",
                fontsize=14, fontweight="bold", zorder=4)

    ax.text(0, -1.2,
            f"Nodes: {n} | Edges: {G.number_of_edges()} | "
            f"Avg Degree: {2*G.number_of_edges()/n:.1f}",
            ha="center", fontsize=11,
            bbox=dict(boxstyle="round", facecolor="white",
                      edgecolor="black", linewidth=2))

    legend_elements = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Normal Node"),
        plt.Line2D([0], [0], marker="v", color="w", markerfacecolor="#CCCCCC",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Node in Crater"),
        plt.Line2D([0], [0], color="black", linewidth=2.5, label="Link"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=11,
              frameon=True, edgecolor="black")

    plt.tight_layout()
    _save("fig1_topology_mesh.png")


def plot_topology_p2p() -> None:
    """P2P network topology – Fig. 2 of the paper."""
    _ensure_dir()
    positions  = _base_node_positions()
    in_crater  = _base_in_crater()
    n          = len(positions)
    P2P_RANGE  = 0.35

    connections     = []
    out_of_range_nodes = []

    for i in range(n):
        min_d    = float("inf")
        closest  = None
        for j in range(n):
            if i == j:
                continue
            dx = positions[i][0] - positions[j][0]
            dy = positions[i][1] - positions[j][1]
            d  = np.sqrt(dx ** 2 + dy ** 2)
            if d < min_d:
                min_d = d; closest = j
        if closest is not None and min_d <= P2P_RANGE:
            connections.append((i, closest))
        else:
            out_of_range_nodes.append(i)

    fig, ax = plt.subplots(figsize=(8, 8))
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("P2P Network\nPDR: 23.60%", fontsize=18, fontweight="bold", pad=20)

    for i, (x, y) in enumerate(positions):
        marker = "v" if in_crater[i] else "o"
        color  = "#CCCCCC" if in_crater[i] else "white"
        ax.scatter(x, y, s=900, c=color, marker=marker,
                   edgecolors="black", linewidths=3, zorder=3)

    for sender, receiver in connections:
        x1, y1 = positions[sender]; x2, y2 = positions[receiver]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=2.5,
                                    color="#666666", linestyle="--",
                                    shrinkA=20, shrinkB=20),
                    zorder=4)

    for i in out_of_range_nodes:
        x, y = positions[i]
        ax.plot(x, y, "rx", markersize=28, markeredgewidth=4, zorder=6)

    for i, (x, y) in enumerate(positions):
        ax.text(x, y, str(i), ha="center", va="center",
                fontsize=14, fontweight="bold", zorder=5)

    connected = n - len(out_of_range_nodes)
    ax.text(0, -1.2,
            f"Nodes: {n} | Connected: {connected} | "
            f"Out of Range: {len(out_of_range_nodes)} "
            f"({len(out_of_range_nodes)/n*100:.0f}%)",
            ha="center", fontsize=11,
            bbox=dict(boxstyle="round", facecolor="white",
                      edgecolor="black", linewidth=2))

    legend_elements = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Normal Node"),
        plt.Line2D([0], [0], marker="v", color="w", markerfacecolor="#CCCCCC",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Node in Crater"),
        plt.Line2D([0], [0], color="#666666", linewidth=2.5,
                   linestyle="--", label="P2P Connection"),
        plt.Line2D([0], [0], color="red", linewidth=0, marker="x",
                   markersize=14, markeredgewidth=3, label="Out of Range"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=11,
              frameon=True, edgecolor="black")

    plt.tight_layout()
    _save("fig2_topology_p2p.png")


def plot_topology_satellite() -> None:
    """Satellite network topology – Fig. 3 of the paper."""
    _ensure_dir()
    positions = _base_node_positions()
    in_crater = _base_in_crater()
    n         = len(positions)
    SAT_POS   = (0, 1.4)

    fig, ax = plt.subplots(figsize=(8, 9))
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.7)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Satellite Network\nPDR: 74.15%", fontsize=18, fontweight="bold", pad=20)

    vis_circle = Circle((0, 0), 0.9, fill=False, edgecolor="black",
                         linewidth=2.5, linestyle="--", alpha=0.7, zorder=1)
    ax.add_patch(vis_circle)

    for i, (x, y) in enumerate(positions):
        marker = "v" if in_crater[i] else "o"
        color  = "#CCCCCC" if in_crater[i] else "white"
        ax.scatter(x, y, s=900, c=color, marker=marker,
                   edgecolors="black", linewidths=3, zorder=3)

    visible_count = 0
    for x, y in positions:
        visible = np.sqrt(x ** 2 + y ** 2) < 0.9
        if visible:
            visible_count += 1
        style = ("--", "black", 0.55) if visible else (":", "#AAAAAA", 0.45)
        ax.plot([x, SAT_POS[0]], [y, SAT_POS[1]],
                linestyle=style[0], color=style[1], alpha=style[2],
                linewidth=2, zorder=2)

    ax.scatter(*SAT_POS, s=1800, c="#888888", marker="*",
               edgecolors="black", linewidths=3, zorder=10)
    ax.text(SAT_POS[0], SAT_POS[1], "SAT", ha="center", va="center",
            fontsize=14, fontweight="bold", color="white", zorder=11)

    ax.text(0.7, 0.7, "Visibility\nZone", fontsize=11,
            bbox=dict(boxstyle="round", facecolor="white",
                      edgecolor="black", linewidth=1.5), zorder=12)

    for i, (x, y) in enumerate(positions):
        ax.text(x, y, str(i), ha="center", va="center",
                fontsize=14, fontweight="bold", zorder=5)

    ax.text(0, -1.2,
            f"Nodes: {n} | Visible: {visible_count} | "
            "Altitude: 400 km | Latency: 2079 ms",
            ha="center", fontsize=11,
            bbox=dict(boxstyle="round", facecolor="white",
                      edgecolor="black", linewidth=2))

    legend_elements = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="white",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Normal Node"),
        plt.Line2D([0], [0], marker="v", color="w", markerfacecolor="#CCCCCC",
                   markeredgecolor="black", markersize=12, markeredgewidth=2.5,
                   linewidth=0, label="Node in Crater"),
        plt.Line2D([0], [0], color="black", linewidth=2, linestyle="--",
                   label="Visible Link"),
        plt.Line2D([0], [0], color="#AAAAAA", linewidth=2, linestyle=":",
                   label="Out of Footprint"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=11,
              frameon=True, edgecolor="black")

    plt.tight_layout()
    _save("fig3_topology_satellite.png")


# ---------------------------------------------------------------------------
# Convenience: generate all figures
# ---------------------------------------------------------------------------

def generate_all_figures(all_results: Dict[str, Dict]) -> None:
    """
    Generate and save every figure in the paper.

    Args:
        all_results: Dict mapping scenario name → results dict from
                     LunarLoRaSimulator.run().
    """
    print("\nGenerating figures...")
    plot_performance_comparison(all_results)
    plot_hop_distribution()
    plot_thermal_impact()
    plot_radiation_impact()
    plot_scalability()
    plot_topology_mesh()
    plot_topology_p2p()
    plot_topology_satellite()
    print("All figures saved to ./figures/")
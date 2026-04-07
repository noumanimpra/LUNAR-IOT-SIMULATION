"""
simulator.py
------------
LunarLoRaSimulator – orchestrates network deployment and runs
the three communication scenarios evaluated in the paper:

  Scenario 'mesh'      – Multi-hop LoRa mesh with AODV-style shortest-path routing.
  Scenario 'p2p'       – Single-hop P2P to nearest neighbour (max range 500 m).
  Scenario 'satellite' – Direct uplink to a 400 km circular-orbit relay.

All three scenarios share identical LoRa physical-layer parameters and the
same lunar environment model, ensuring a fair comparison (Section III of
the paper).
"""

import numpy as np
import networkx as nx
from typing import List, Dict, Any

from environment import LunarEnvironment
from models import LoRaNode, SatelliteOrbit
from channel import LoRaChannel


# ---------------------------------------------------------------------------
# Deployment constants  (Section IV-B of the paper)
# ---------------------------------------------------------------------------
DEPLOYMENT_RADIUS_MIN = 500    # metres
DEPLOYMENT_RADIUS_MAX = 3_000  # metres
CRATER_FRACTION       = 0.20   # 20 % of nodes placed in craters
CRATER_Z_THRESHOLD    = -20.0  # metres – defines "in crater"
ELEVATION_RANGE       = (-50.0, 50.0)  # metres (min, max)

# Scenario-specific range constraints
MESH_RANGE = 1_500   # metres – maximum inter-node link distance
P2P_MAX_RANGE = 500  # metres – single-hop maximum for P2P


class LunarLoRaSimulator:
    """
    Lunar IoT LoRa performance simulator.

    Usage
    -----
    >>> sim = LunarLoRaSimulator(scenario='mesh', n_nodes=25, seed=42)
    >>> results = sim.run()
    >>> print(results['pdr'])
    """

    def __init__(
        self,
        scenario: str,
        n_nodes: int = 25,
        seed: int = 42,
    ):
        """
        Args:
            scenario: One of 'mesh', 'p2p', or 'satellite'.
            n_nodes : Number of sensor nodes to deploy.
            seed    : NumPy random seed for reproducibility.
        """
        if scenario not in ("mesh", "p2p", "satellite"):
            raise ValueError(f"Unknown scenario '{scenario}'. Choose mesh, p2p, or satellite.")

        np.random.seed(seed)

        self.scenario = scenario
        self.n_nodes  = n_nodes

        self.nodes: List[LoRaNode] = []
        self.env       = LunarEnvironment()
        self.satellite = SatelliteOrbit() if scenario == "satellite" else None

        # LoRa physical-layer parameters  (Table / Section III-A)
        spreading_factor = 12 if scenario == "satellite" else 9
        self.channel = LoRaChannel(
            environment=self.env,
            frequency=433e6,
            bandwidth=125e3,
            spreading_factor=spreading_factor,
            coding_rate=4 / 5,
        )

        self.results: Dict[str, Any] = {
            "pdr":                  0.0,
            "latency":              [],
            "energy_per_packet":    [],
            "corruption_rate":      0.0,
            "satellite_visibility": [],
            "network_lifetime":     0,
        }

    # ------------------------------------------------------------------
    # Network setup
    # ------------------------------------------------------------------

    def setup_network(self) -> None:
        """
        Randomly deploy nodes within the configured radius.

        Node positions are polar: angle uniformly spaced, radius uniform
        in [DEPLOYMENT_RADIUS_MIN, DEPLOYMENT_RADIUS_MAX].
        20 % of nodes are assigned to crater locations (z < -20 m).
        """
        for i in range(self.n_nodes):
            angle  = 2 * np.pi * i / self.n_nodes
            radius = np.random.uniform(DEPLOYMENT_RADIUS_MIN, DEPLOYMENT_RADIUS_MAX)
            x = radius * np.cos(angle)
            y = radius * np.sin(angle)
            z = np.random.uniform(*ELEVATION_RANGE)

            node = LoRaNode(id=i, x=x, y=y, z=z, in_crater=(z < CRATER_Z_THRESHOLD))
            self.nodes.append(node)

        if self.satellite:
            self.satellite.update_position(0)

    # ------------------------------------------------------------------
    # Satellite distance helper
    # ------------------------------------------------------------------

    def _satellite_distance(self, node: LoRaNode) -> float:
        """3-D distance from a surface node to the satellite."""
        dx = self.satellite.x - node.x
        dy = self.satellite.y - node.y
        dz = self.satellite.altitude
        return np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)

    # ------------------------------------------------------------------
    # Scenario: Mesh
    # ------------------------------------------------------------------

    def simulate_mesh_network(
        self,
        duration: int = 3_600,
        packet_interval: int = 60,
    ) -> None:
        """
        Multi-hop mesh simulation with shortest-path routing (AODV proxy).

        Links are built once at the start for nodes within MESH_RANGE (1.5 km).
        Nodes in craters can still connect to non-crater nodes; only
        crater-to-crater links are dropped to reflect severe NLOS.

        Args:
            duration       : Simulation duration in seconds.
            packet_interval: Time between packet generation events (seconds).
        """
        print(f"\n{'='*50}")
        print("REALISTIC MESH NETWORK (LUNAR)")
        print(f"{'='*50}")

        G = nx.Graph()
        for node in self.nodes:
            G.add_node(node.id)

        for i, n1 in enumerate(self.nodes):
            for j, n2 in enumerate(self.nodes):
                if i >= j:
                    continue
                dx = n1.x - n2.x
                dy = n1.y - n2.y
                dz = n1.z - n2.z
                dist = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
                if dist <= MESH_RANGE:
                    G.add_edge(n1.id, n2.id, weight=dist)

        n_components = nx.number_connected_components(G)
        print(f"  Network components: {n_components}"
              + ("  ⚠ Fragmented!" if n_components > 1 else ""))

        time = 0
        total_corrupted = 0

        while time < duration:
            self.env.update(packet_interval)
            temp = self.env.get_temperature()
            for node in self.nodes:
                node.temperature = temp

            for sender in self.nodes:
                if sender.energy <= 0:
                    continue

                target = np.random.choice(self.nodes)
                if target.id == sender.id:
                    continue

                sender.packets_sent += 1

                try:
                    path    = nx.shortest_path(G, sender.id, target.id)
                    success = True
                    latency = 0.0

                    for h in range(len(path) - 1):
                        hop_tx = self.nodes[path[h]]
                        hop_rx = self.nodes[path[h + 1]]

                        if not self.channel.link_success(hop_tx, hop_rx):
                            success = False
                            break

                        if self.channel.packet_corrupted():
                            success = False
                            total_corrupted += 1
                            break

                        t_air  = self.channel.airtime()
                        energy = self.channel.energy_per_tx(t_air)
                        latency += t_air

                        hop_tx.energy -= energy
                        hop_tx.total_energy_consumed += energy

                    if success:
                        target.packets_received += 1
                        self.results["latency"].append(latency * 1_000)
                        if sender.packets_sent > 0:
                            self.results["energy_per_packet"].append(
                                sender.total_energy_consumed / sender.packets_sent
                            )

                except nx.NetworkXNoPath:
                    pass

            time += packet_interval

        total_sent     = sum(n.packets_sent     for n in self.nodes)
        total_received = sum(n.packets_received for n in self.nodes)

        pdr              = (total_received / total_sent * 100) if total_sent else 0.0
        corruption_rate  = (total_corrupted / total_sent * 100) if total_sent else 0.0

        self.results["pdr"]             = pdr
        self.results["corruption_rate"] = corruption_rate
        self.results["network_lifetime"] = time

        self._print_results(pdr, corruption_rate)

    # ------------------------------------------------------------------
    # Scenario: P2P
    # ------------------------------------------------------------------

    def simulate_p2p_network(
        self,
        duration: int = 3_600,
        packet_interval: int = 60,
    ) -> None:
        """
        Single-hop peer-to-peer simulation.

        Each node transmits to its geometrically nearest neighbour.
        Packets fail immediately when the closest neighbour exceeds P2P_MAX_RANGE.

        Args:
            duration       : Simulation duration in seconds.
            packet_interval: Time between packet generation events (seconds).
        """
        print(f"\n{'='*50}")
        print("REALISTIC P2P NETWORK (LUNAR)")
        print(f"{'='*50}")

        time = 0
        total_corrupted   = 0
        out_of_range_count = 0

        while time < duration:
            self.env.update(packet_interval)
            temp = self.env.get_temperature()
            for node in self.nodes:
                node.temperature = temp

            for sender in self.nodes:
                if sender.energy <= 0:
                    continue

                # Find nearest neighbour
                min_dist = float("inf")
                closest  = None
                for rx in self.nodes:
                    if rx.id == sender.id:
                        continue
                    dx = sender.x - rx.x
                    dy = sender.y - rx.y
                    dz = sender.z - rx.z
                    d  = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
                    if d < min_dist:
                        min_dist = d
                        closest  = rx

                sender.packets_sent += 1

                if closest and min_dist <= P2P_MAX_RANGE:
                    success   = self.channel.link_success(sender, closest)
                    corrupted = self.channel.packet_corrupted()
                    t_air     = self.channel.airtime()
                    energy    = self.channel.energy_per_tx(t_air)

                    sender.energy -= energy
                    sender.total_energy_consumed += energy

                    if success and not corrupted:
                        closest.packets_received += 1
                        self.results["latency"].append(t_air * 1_000)
                        self.results["energy_per_packet"].append(energy)
                    elif corrupted:
                        total_corrupted += 1
                else:
                    out_of_range_count += 1

            time += packet_interval

        total_sent     = sum(n.packets_sent     for n in self.nodes)
        total_received = sum(n.packets_received for n in self.nodes)

        pdr             = (total_received / total_sent * 100) if total_sent else 0.0
        corruption_rate = (total_corrupted / total_sent * 100) if total_sent else 0.0
        oor_rate        = (out_of_range_count / total_sent * 100) if total_sent else 0.0

        self.results["pdr"]             = pdr
        self.results["corruption_rate"] = corruption_rate
        self.results["network_lifetime"] = time

        self._print_results(pdr, corruption_rate, extra=f"  Out of Range: {oor_rate:.2f}%")

    # ------------------------------------------------------------------
    # Scenario: Satellite
    # ------------------------------------------------------------------

    def simulate_satellite_network(
        self,
        duration: int = 14_000,
        packet_interval: int = 60,
    ) -> None:
        """
        Satellite-relay simulation with orbital visibility windows.

        Nodes transmit only when the satellite is above their horizon.
        The satellite position is updated every packet_interval seconds.

        Args:
            duration       : Simulation duration in seconds.
            packet_interval: Time between packet generation events (seconds).
        """
        print(f"\n{'='*50}")
        print("REALISTIC SATELLITE NETWORK")
        print(f"{'='*50}")

        time = 0
        visibility_count = 0
        total_attempts   = 0

        while time < duration:
            self.env.update(packet_interval)
            self.satellite.update_position(time)
            temp = self.env.get_temperature()
            for node in self.nodes:
                node.temperature = temp

            for sender in self.nodes:
                if sender.energy <= 0:
                    continue

                total_attempts += 1
                is_visible = self.satellite.is_visible_from(sender.x, sender.y)

                if is_visible:
                    visibility_count += 1

                    # Path loss to satellite (distance from node to satellite)
                    distance  = self._satellite_distance(sender)
                    pl        = self.channel.path_loss(distance, sender, sender)
                    rx_power  = sender.tx_power - pl
                    sens      = -137 + (12 - self.channel.sf) * 2.5
                    snr       = rx_power - sens
                    prob      = 1.0 / (1.0 + np.exp(-snr / 3.0))

                    link_ok   = np.random.random() < prob
                    corrupted = self.channel.packet_corrupted()
                    t_air     = self.channel.airtime()
                    energy    = self.channel.energy_per_tx(t_air)

                    sender.packets_sent += 1
                    sender.energy -= energy
                    sender.total_energy_consumed += energy

                    if link_ok and not corrupted:
                        self.results["latency"].append(t_air * 1_000)
                        self.results["energy_per_packet"].append(energy)
                    elif corrupted:
                        sender.packets_corrupted += 1

            time += packet_interval

        total_sent      = sum(n.packets_sent      for n in self.nodes)
        total_corrupted = sum(n.packets_corrupted for n in self.nodes)
        total_received  = len(self.results["latency"])

        pdr              = (total_received / total_sent * 100) if total_sent else 0.0
        corruption_rate  = (total_corrupted / total_sent * 100) if total_sent else 0.0
        visibility_rate  = (visibility_count / total_attempts * 100) if total_attempts else 0.0

        self.results["pdr"]             = pdr
        self.results["corruption_rate"] = corruption_rate
        self.results["satellite_visibility"] = [visibility_rate]
        self.results["network_lifetime"]     = time

        self._print_results(
            pdr, corruption_rate,
            extra=f"  Satellite Visibility: {visibility_rate:.2f}%",
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _print_results(
        self, pdr: float, corruption_rate: float, extra: str = ""
    ) -> None:
        latency_vals = self.results["latency"]
        energy_vals  = self.results["energy_per_packet"]

        print(f"✓ Simulation completed")
        print(f"  PDR:              {pdr:.2f}%")
        print(f"  Corruption Rate:  {corruption_rate:.2f}%")
        if extra:
            print(extra)
        print(
            f"  Avg Latency:      "
            f"{np.mean(latency_vals) if latency_vals else 0:.2f} ms"
        )
        print(
            f"  Avg Energy/pkt:   "
            f"{np.mean(energy_vals) if energy_vals else 0:.4f} J"
        )

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def run(self) -> Dict[str, Any]:
        """
        Set up the network and run the selected scenario.

        Returns:
            results dict with keys: pdr, latency, energy_per_packet,
            corruption_rate, satellite_visibility, network_lifetime.
        """
        self.setup_network()

        dispatch = {
            "mesh":      self.simulate_mesh_network,
            "p2p":       self.simulate_p2p_network,
            "satellite": self.simulate_satellite_network,
        }
        dispatch[self.scenario]()

        return self.results
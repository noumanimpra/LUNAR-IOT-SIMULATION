"""
models.py
---------
Data classes for LoRa nodes and satellite orbit.

LoRaNode      - Represents a single sensor/actuator node on the lunar surface.
SatelliteOrbit - Models a circular lunar orbit relay at configurable altitude.
"""

import numpy as np
from dataclasses import dataclass, field


@dataclass
class LoRaNode:
    """
    A LoRa-capable IoT node on the lunar surface.

    Attributes:
        id              : Unique node identifier.
        x, y            : 2-D position in metres (relative to deployment centre).
        z               : Elevation in metres; negative values indicate craters.
        energy          : Remaining energy in Joules (initial = 10 000 J).
        tx_power        : Transmit power in dBm.
        is_gateway      : True if the node acts as a network gateway.
        packets_sent    : Total packets attempted.
        packets_received: Total packets successfully received.
        packets_corrupted: Packets lost due to radiation-induced bit errors.
        total_energy_consumed: Cumulative energy spent in Joules.
        temperature     : Current operating temperature in °C.
        in_crater       : True when z < -20 m (introduces +15 dB NLOS loss).
    """

    id: int
    x: float
    y: float
    z: float = 0.0
    energy: float = 10_000.0        # J
    tx_power: float = 14.0          # dBm
    is_gateway: bool = False
    packets_sent: int = 0
    packets_received: int = 0
    packets_corrupted: int = 0
    total_energy_consumed: float = 0.0
    temperature: float = 20.0       # °C
    in_crater: bool = False


class SatelliteOrbit:
    """
    Circular lunar-orbit relay satellite.

    Default altitude: 400 km, orbital period: 2 hours.
    The satellite moves in a 2-D plane for simplicity;
    visibility is checked against the lunar horizon angle.
    """

    LUNAR_RADIUS = 1_737_000  # metres

    def __init__(self, altitude: float = 400_000):
        """
        Args:
            altitude: Orbit altitude above the lunar surface in metres.
        """
        self.altitude = altitude
        self.orbital_period = 2 * 3600   # seconds
        self.angle = 0.0
        self.x = 0.0
        self.y = 0.0

    def update_position(self, time: float) -> None:
        """
        Update satellite (x, y) position for the given elapsed time.

        Args:
            time: Elapsed simulation time in seconds.
        """
        omega = 2 * np.pi / self.orbital_period
        self.angle = (omega * time) % (2 * np.pi)
        self.x = self.altitude * np.cos(self.angle)
        self.y = self.altitude * np.sin(self.angle)

    def is_visible_from(self, node_x: float, node_y: float) -> bool:
        """
        Check whether a surface node has line-of-sight to the satellite.

        Uses the geometric horizon angle derived from the lunar radius
        and the satellite altitude.

        Args:
            node_x: Node x-coordinate in metres.
            node_y: Node y-coordinate in metres.

        Returns:
            True if the satellite is above the node's horizon.
        """
        horizon_angle = np.arccos(
            self.LUNAR_RADIUS / (self.LUNAR_RADIUS + self.altitude)
        )

        dx = self.x - node_x
        dy = self.y - node_y
        distance_2d = np.sqrt(dx ** 2 + dy ** 2)

        if distance_2d == 0:
            return True

        elevation_angle = np.arctan(self.altitude / distance_2d)
        return elevation_angle > horizon_angle
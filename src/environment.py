"""
environment.py
--------------
Lunar surface environment simulation.

Models radiation effects, temperature extremes (day/night cycles),
and solar flare events as described in the paper:
  - Day: +130°C, radiation_level=0.8
  - Night: -170°C, radiation_level=0.3
  - Solar flare: 5% probability, radiation_level=1.0, BER×1000
"""

import numpy as np
from enum import Enum


class LunarCondition(Enum):
    DAY = "day"        # +130°C
    NIGHT = "night"    # -170°C
    ECLIPSE = "eclipse"


class LunarEnvironment:
    """
    Simulates the lunar surface environment including:
    - 28-Earth-day day/night cycle (14 days each)
    - Radiation levels and solar flare events
    - Temperature-dependent effects on electronics
    """

    LUNAR_DAY_DURATION = 14 * 24 * 3600   # seconds (14 Earth days)
    SOLAR_FLARE_PROBABILITY = 0.05
    BASE_BER = 1e-6

    def __init__(self):
        self.time = 0.0
        self.current_condition = LunarCondition.DAY
        self.solar_flare_active = False
        self.radiation_level = 0.0

    def update(self, delta_time: float) -> None:
        """
        Advance simulation time and update environmental conditions.

        Args:
            delta_time: Time step in seconds.
        """
        self.time += delta_time

        cycle_position = (
            (self.time % (2 * self.LUNAR_DAY_DURATION)) / self.LUNAR_DAY_DURATION
        )

        if cycle_position < 1.0:
            self.current_condition = LunarCondition.DAY
            self.radiation_level = 0.8
        else:
            self.current_condition = LunarCondition.NIGHT
            self.radiation_level = 0.3

        self.solar_flare_active = np.random.random() < self.SOLAR_FLARE_PROBABILITY
        if self.solar_flare_active:
            self.radiation_level = 1.0

    def get_temperature(self) -> float:
        """
        Returns current surface temperature in Celsius.

        Returns:
            +130.0 during lunar day, -170.0 during lunar night.
        """
        return 130.0 if self.current_condition == LunarCondition.DAY else -170.0

    def get_radiation_ber(self) -> float:
        """
        Computes radiation-induced bit error rate (BER).

        During solar flares BER increases 1000× over the baseline.

        Returns:
            Effective BER as a float.
        """
        if self.solar_flare_active:
            return self.BASE_BER * 1000  # 10^-3 during solar flare
        return self.BASE_BER * (1 + self.radiation_level * 10)
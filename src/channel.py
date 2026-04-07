"""
channel.py
----------
LoRa physical-layer and lunar channel model.

Implements:
  - Lunar path-loss model (Eq. 1 from the paper):
      PL_total = PL_FSPL + PL_terrain + PL_regolith + PL_thermal
  - LoRa airtime calculation (Semtech AN1200.13)
  - Link-budget success probability (sigmoid over SNR margin)
  - Packet-corruption check based on radiation-induced BER
  - Energy-per-packet with thermal overhead
"""

import numpy as np
from src.environment import LunarEnvironment
from src.models import LoRaNode


class LoRaChannel:
    """
    Lunar LoRa channel model.

    Parameters mirror those in the paper (Table / Section III-A):
      frequency  = 433 MHz
      bandwidth  = 125 kHz
      SF9  for mesh / P2P
      SF12 for satellite
      coding_rate = 4/5
    """

    # LoRa hardware constants (SX1276-class transceiver)
    TX_CURRENT = 0.028   # A at 14 dBm
    RX_CURRENT = 0.0112  # A
    VOLTAGE    = 3.3     # V

    # Lunar terrain / propagation constants
    REGOLITH_LOSS    = 1.5   # dB – lunar dust absorption
    CRATER_NLOS_LOSS = 15.0  # dB – non-line-of-sight inside crater
    TEMP_LOSS_DAY    = 2.0   # dB – electronics warm-up, lunar day  (>+100°C)
    TEMP_LOSS_NIGHT  = 3.0   # dB – resistance increase,  lunar night (<-150°C)
    TEMP_LOSS_NOMINAL= 0.5   # dB – moderate temperature range

    # Thermal management energy overhead (Section II-B of the paper)
    COOLING_ENERGY = 0.05   # J/packet  (lunar day  > +50°C)
    HEATING_ENERGY = 0.10   # J/packet  (lunar night < -100°C)

    def __init__(
        self,
        environment: LunarEnvironment,
        frequency: float = 433e6,
        bandwidth: float = 125e3,
        spreading_factor: int = 9,
        coding_rate: float = 4 / 5,
    ):
        """
        Args:
            environment     : Shared LunarEnvironment instance.
            frequency       : Carrier frequency in Hz (default 433 MHz).
            bandwidth       : Channel bandwidth in Hz (default 125 kHz).
            spreading_factor: LoRa SF (9 for mesh/P2P, 12 for satellite).
            coding_rate     : LoRa coding rate (default 4/5).
        """
        self.env = environment
        self.frequency = frequency
        self.bandwidth = bandwidth
        self.sf = spreading_factor
        self.cr = coding_rate

    # ------------------------------------------------------------------
    # Path loss
    # ------------------------------------------------------------------

    def path_loss(
        self, distance: float, sender: LoRaNode, receiver: LoRaNode
    ) -> float:
        """
        Compute total path loss in dB using the lunar channel model.

        PL_total = PL_FSPL + PL_terrain + PL_regolith + PL_thermal

        Args:
            distance: Link distance in metres.
            sender  : Sending LoRaNode.
            receiver: Receiving LoRaNode.

        Returns:
            Total path loss in dB.
        """
        if distance == 0:
            return 0.0

        # Free-space path loss (no atmosphere on the Moon)
        fspl = (
            20 * np.log10(distance)
            + 20 * np.log10(self.frequency)
            - 147.55
        )

        # Terrain: crater causes NLOS obstruction
        terrain_loss = (
            self.CRATER_NLOS_LOSS
            if (sender.in_crater or receiver.in_crater)
            else 0.0
        )

        # Temperature-dependent electronics loss
        temp = self.env.get_temperature()
        if temp > 100:
            thermal_loss = self.TEMP_LOSS_DAY
        elif temp < -150:
            thermal_loss = self.TEMP_LOSS_NIGHT
        else:
            thermal_loss = self.TEMP_LOSS_NOMINAL

        return fspl + terrain_loss + self.REGOLITH_LOSS + thermal_loss

    # ------------------------------------------------------------------
    # Link budget
    # ------------------------------------------------------------------

    def link_success(self, sender: LoRaNode, receiver: LoRaNode) -> bool:
        """
        Determine whether a packet is received successfully (link budget check).

        Uses a sigmoid probability model over the SNR margin.

        Args:
            sender  : Transmitting node.
            receiver: Receiving node.

        Returns:
            True if the link is successful.
        """
        dx = sender.x - receiver.x
        dy = sender.y - receiver.y
        dz = sender.z - receiver.z
        distance = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)

        pl = self.path_loss(distance, sender, receiver)
        rx_power = sender.tx_power - pl

        # Receiver sensitivity: -137 dBm at SF12; improves 2.5 dB per SF step
        sensitivity = -137 + (12 - self.sf) * 2.5
        snr_margin  = rx_power - sensitivity

        # Sigmoid probability: P(success) = 1 / (1 + exp(-SNR/3))
        prob = 1.0 / (1.0 + np.exp(-snr_margin / 3.0))
        return np.random.random() < prob

    # ------------------------------------------------------------------
    # Packet corruption (radiation)
    # ------------------------------------------------------------------

    def packet_corrupted(self, payload_bytes: int = 50) -> bool:
        """
        Check whether a packet is corrupted by radiation-induced bit errors.

        P(corruption) = 1 - (1 - BER)^(payload_bits)

        Args:
            payload_bytes: Packet payload size in bytes (default 50).

        Returns:
            True if at least one bit is flipped.
        """
        ber = self.env.get_radiation_ber()
        total_bits = payload_bytes * 8
        corruption_prob = 1.0 - (1.0 - ber) ** total_bits
        return np.random.random() < corruption_prob

    # ------------------------------------------------------------------
    # Airtime (LoRa Semtech formula)
    # ------------------------------------------------------------------

    def airtime(self, payload_bytes: int = 50) -> float:
        """
        Compute LoRa packet airtime using the Semtech formula.

        Args:
            payload_bytes: Payload size in bytes.

        Returns:
            Transmission time in seconds.
        """
        preamble = 8
        symbol_duration = (2 ** self.sf) / self.bandwidth

        n_payload_symbols = max(
            np.ceil(
                (8 * payload_bytes - 4 * self.sf + 44)
                / (4 * self.sf)
            )
            * (self.cr + 4),
            0,
        )
        n_symbols = preamble + 4.25 + 8 + n_payload_symbols

        return n_symbols * symbol_duration

    # ------------------------------------------------------------------
    # Energy
    # ------------------------------------------------------------------

    def energy_per_tx(self, tx_time: float) -> float:
        """
        Compute energy consumed for one transmission including thermal overhead.

        E = E_tx + E_rx + E_thermal

        Args:
            tx_time: Transmission duration in seconds.

        Returns:
            Energy in Joules.
        """
        e_tx = self.TX_CURRENT * self.VOLTAGE * tx_time
        e_rx = self.RX_CURRENT * self.VOLTAGE * tx_time * 0.1
        base  = e_tx + e_rx

        temp = self.env.get_temperature()
        if temp > 50:
            base += self.COOLING_ENERGY
        elif temp < -100:
            base += self.HEATING_ENERGY

        return base
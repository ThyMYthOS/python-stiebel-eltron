from __future__ import annotations

import logging
from enum import Enum
from typing import Any

from modbus_connection import ModbusError, ModbusUnit
from modbus_connection.model import RegisterField, WriteValidator

__version__ = "0.11.0"

_LOGGER = logging.getLogger(__package__)

# Raw register value the ISG returns for an unavailable / unimplemented object.
UNAVAILABLE = 0x8000


class MagnitudeField(RegisterField[int]):
    """Consecutive registers summed by per-register weight (read-only).

    A Stiebel energy counter splits a total across registers of rising magnitude
    (e.g. kWh remainder + MWh whole); ``MagnitudeField(addr, (1, 1000))`` reads
    both and returns the total in the lowest unit. A word equal to ``nan`` (the
    unavailable sentinel) makes the whole counter decode to ``None``.
    """

    def __init__(self, address: int, magnitudes: tuple[int, ...], *, nan: int | None = None, unit: str | None = None) -> None:
        """Build the field over ``len(magnitudes)`` consecutive registers."""
        super().__init__(address, count=len(magnitudes), unit=unit)
        self._magnitudes = magnitudes
        self._nan = nan

    def decode(self, words: list[int], scale_exponent: int | None = None) -> int | None:
        """Sum each register word weighted by its magnitude, or None if unavailable."""
        if self._nan is not None and self._nan in words:
            return None
        return sum((word & 0xFFFF) * magnitude for word, magnitude in zip(words, self._magnitudes, strict=True))


def scaled_sum(address: int, magnitudes: tuple[int, ...] = (1, 1000, 1_000_000), *, unit: str | None = None) -> MagnitudeField:
    """Build a :class:`MagnitudeField` using the ISG unavailable sentinel."""
    return MagnitudeField(address, magnitudes, nan=UNAVAILABLE, unit=unit)


def in_range(minimum: float, maximum: float) -> WriteValidator:
    """A write validator rejecting values outside the register's ``[min, max]``.

    Passed as a writable field's ``writable=`` so a write never pushes a value the
    controller documents as invalid; the accepted value passes through unchanged.
    """

    def validate(value: Any) -> Any:
        if not minimum <= value <= maximum:
            raise ValueError(f"{value} outside the allowed range [{minimum}, {maximum}]")
        return value

    return validate


def whole_in_range(minimum: int, maximum: int) -> WriteValidator:
    """:func:`in_range` for a register that holds a whole number.

    Such a field encodes with ``int()``, which drops a fraction without a word:
    1.9 would reach the controller as 1. A value like 2.0 is a whole number and
    passes through unchanged.
    """
    in_bounds = in_range(minimum, maximum)

    def validate(value: Any) -> Any:
        value = in_bounds(value)
        if value != int(value):
            raise ValueError(f"{value} is not a whole number")
        return value

    return validate


class StiebelEltronModbusError(Exception):
    """Exception during modbus communication."""

    def __init__(self) -> None:
        """Initialize the error."""
        super().__init__("Data error on the modbus")


class UnknownControllerModelError(Exception):
    """The controller reported a model id we don't recognize."""

    def __init__(self, model_id: int) -> None:
        """Initialize the error with the unrecognized ``model_id``."""
        self.model_id = model_id
        super().__init__(f"Unknown controller model id: {model_id}")


class ControllerModel(Enum):
    """Controller model."""

    LWZ = 103
    LWZ_x04_SOL = 104

    WPM_2 = 165
    WPM_3 = 390
    WPM_3i = 391
    WPMsystem = 449
    LWZ_R290 = 551


async def get_controller_model(unit: ModbusUnit) -> ControllerModel:
    """Read the model of the controller.

    LWA and LWZ controllers have model ids 103 and 104.
    WPM controllers have 165, 390, 391 or 449.
    A THZ behind an ISG Connect reports 551 (``LWZ_R290``) and, despite the
    name, serves the WPM register map.

    Raises :class:`StiebelEltronModbusError` when the read fails or comes
    back empty, and :class:`UnknownControllerModelError` for an id this
    library does not know.
    """
    try:
        registers = await unit.read_input_registers(5001, 1)
        model_id = registers[0]
    except (ModbusError, IndexError) as err:
        raise StiebelEltronModbusError from err
    try:
        return ControllerModel(model_id)
    except ValueError as err:
        raise UnknownControllerModelError(model_id) from err

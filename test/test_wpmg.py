"""Experimental read-only WPM G API (integration issue pail23/stiebel_eltron_isg_component#684)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from modbus_connection import IllegalDataAddressError, ServerDeviceBusyError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit

from pystiebeleltron.wpmg import WPMG_INPUT_RANGES, WpmGAlarms, WpmGStiebelEltronAPI, WpmGSystemState, WpmGSystemValues

CAPTURE = Path(__file__).parent / "fixtures" / "wpmg_primary_capture.json"
ALARMS = range(8999, 9063)
STATE = range(7499, 7700)
# Operating hours were not part of the alpha 3 poll. These are the words a
# second unit returned in #684 (issuecomment-7468302806): compressor 2199 h,
# DHW 1417 h, external additional heater 14 h, each high word first.
HOURS = {6049: 0, 6050: 2199, 6051: 0, 6052: 1417, 6053: 0, 6054: 14}
HOURS_FIELDS = {"operating_hours_compressor", "operating_hours_dhw", "operating_hours_external_additional_heater"}


def _capture() -> dict[str, Any]:
    capture: dict[str, Any] = json.loads(CAPTURE.read_text(encoding="utf-8"))
    return capture


class RefusingUnit(MockModbusUnit):
    """Answers the public capture, refusing input reads that touch ``refused``."""

    def __init__(self, refused: range | None = None) -> None:
        super().__init__(MockModbusConnection(), 1)
        self.input.update({address: raw for address, _, raw, _ in _capture()["rows"]})
        self.input.update(HOURS)
        self.refused = refused

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        values = await super().read_input_registers(address, count)
        if self.refused is not None and any(word in self.refused for word in range(address, address + count)):
            raise IllegalDataAddressError()
        return values


@pytest.mark.asyncio
async def test_public_capture_replays_every_declared_field() -> None:
    capture = _capture()
    rows = capture["rows"]
    by_address = {address: (field, raw, expected) for address, field, raw, expected in rows}
    assert len(rows) == len(by_address) == 149
    assert {field for _, field, _, _ in rows} | {f"system_values.{name}" for name in HOURS_FIELDS} == {
        f"{component}.{name}"
        for component, model in (
            ("system_values", WpmGSystemValues),
            ("system_state", WpmGSystemState),
            ("alarms", WpmGAlarms),
        )
        for name in model.declared_fields
    }

    unit = RefusingUnit()
    writes: list[object] = []
    unit.on_write(writes.append)
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()

    # The alpha 3 request plan plus one FC04 read for the operating hours, covering exactly the declared words.
    assert len(unit.read_events) == 12
    assert all(event.register_type == "input" for event in unit.read_events)
    read_addresses = {address for event in unit.read_events for address in range(event.address, event.address + event.count)}
    assert read_addresses == set(by_address) | set(HOURS)
    # The hours were scan-only in alpha 3; two units have since confirmed their word order.
    assert (set(capture["scan_only_addresses"]) - set(HOURS)).isdisjoint(read_addresses)
    assert writes == []
    assert api.dropped_optional_components == ()

    unavailable = 0
    for _, field, _, expected in rows:
        component, name = field.split(".", 1)
        actual = getattr(getattr(api, component), name)
        if expected is None or isinstance(expected, bool):
            assert actual is expected, field
        else:
            assert actual == pytest.approx(expected), field
        unavailable += expected is None
    assert unavailable == 10

    # Explicit capture examples guard the wire offset, signed decoding, and scale.
    assert by_address[6020] == ("system_values.brine_inlet_temperature", 2370, 23.7)
    assert by_address[6105] == ("system_values.supercooling", 65201, -3.35)
    assert by_address[7505] == ("system_state.control_signal_brine_pump", 1, True)
    assert by_address[9046] == ("alarms.level_3_notification_heating_circuit_2_temperature", 1, True)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("words", "expected"),
    [
        # Second unit in #684: matches the ISG web interface.
        ((0, 2199, 0, 1417, 0, 14), (2199, 1417, 14)),
        # First unit in #684 (issuecomment-6696756180): matches the Genesis display, heater 0 h.
        ((0, 91, 0, 38, 0, 0), (91, 38, 0)),
        # High word first: 1 * 65536 + 5.
        ((1, 5, 0, 0, 0, 0), (65541, 0, 0)),
        # An unserved counter answers 0x8000 in both words.
        ((0x8000, 0x8000, 0, 1, 0, 2), (None, 1, 2)),
    ],
)
async def test_operating_hours_are_high_word_first(words: tuple[int, ...], expected: tuple[int | None, ...]) -> None:
    unit = RefusingUnit()
    unit.input.update(dict(zip(range(6049, 6055), words, strict=True)))
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    values = api.system_values
    assert (values.operating_hours_compressor, values.operating_hours_dhw, values.operating_hours_external_additional_heater) == expected


@pytest.mark.asyncio
async def test_running_compressor_values_from_the_second_unit() -> None:
    # #684 (issuecomment-7468302806): the start delay counted down 335 -> 23,
    # the compressor read 4165 and 300 while running.
    unit = RefusingUnit()
    unit.input.update({6124: 335, 6125: 300, 6127: 4165})
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    values = api.system_values
    assert values.start_delay_remaining_time == 335
    assert values.current_output_stage_compressor == pytest.approx(3.0)
    assert values.percentage_compressor_speed == pytest.approx(41.65)


@pytest.mark.asyncio
async def test_api_is_read_only() -> None:
    unit = RefusingUnit()
    writes: list[object] = []
    unit.on_write(writes.append)
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    for component in (api.system_values, api.system_state, api.alarms):
        for name in component.declared_fields:
            with pytest.raises(AttributeError, match="read-only|writable"):
                await component.write(name, 0)
    assert writes == []


@pytest.mark.asyncio
@pytest.mark.parametrize(("refused", "dropped", "component"), [(ALARMS, ("WpmGAlarms",), "alarms"), (STATE, ("WpmGSystemState",), "system_state")])
async def test_unserved_optional_block_is_dropped_and_stays_unknown(refused: range, dropped: tuple[str, ...], component: str) -> None:
    unit = RefusingUnit(refused)
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()

    assert api.dropped_optional_components == dropped
    block = getattr(api, component)
    # Unknown, never "no alarm" or "off".
    assert all(getattr(block, name) is None for name in block.declared_fields)
    assert api.system_values.brine_inlet_temperature == pytest.approx(23.7)

    reads_before = len(unit.read_events)
    await api.async_update()
    touched = {address for event in unit.read_events[reads_before:] for address in range(event.address, event.address + event.count)}
    assert touched.isdisjoint(refused)


@pytest.mark.asyncio
async def test_served_optional_block_refused_later_fails_the_poll() -> None:
    unit = RefusingUnit()
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    unit.refused = ALARMS
    with pytest.raises(IllegalDataAddressError):
        await api.async_update()
    assert api.dropped_optional_components == ()


@pytest.mark.asyncio
async def test_refused_required_block_fails_the_poll() -> None:
    api = WpmGStiebelEltronAPI(RefusingUnit(range(6000, 6001)))
    with pytest.raises(IllegalDataAddressError):
        await api.async_update()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("words", "expected"),
    [
        # Only one word carries the marker: a real count, not unavailable.
        ((0, 0x8000), 0x8000),
        ((0x8000, 0), 0x80000000),
        ((0xFFFF, 0xFFFF), 0xFFFFFFFF),
    ],
)
async def test_operating_hours_edge_words(words: tuple[int, int], expected: int) -> None:
    unit = RefusingUnit()
    unit.input.update({6049: words[0], 6050: words[1]})
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    assert api.system_values.operating_hours_compressor == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(("raw", "expected"), [(0, False), (1, True), (2, None), (0x8000, None)])
async def test_flag_outside_zero_and_one_reads_unknown(raw: int, expected: bool | None) -> None:
    unit = RefusingUnit()
    unit.input[6030] = raw  # sg_ready_input_1
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    assert api.system_values.sg_ready_input_1 is expected


@pytest.mark.asyncio
async def test_line_voltages_use_their_documented_scales() -> None:
    unit = RefusingUnit()
    unit.input.update({6111: 23012, 6114: 3998, 6119: 1250})
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    values = api.system_values
    assert values.l1_n_voltage == pytest.approx(230.12)  # data type 7, hundredths
    assert values.l1_l2_voltage == pytest.approx(399.8)  # data type 2, tenths
    assert values.l3_power_consumption == 1250  # data type 6, whole watts


@pytest.mark.asyncio
async def test_later_state_run_refused_drops_the_whole_block() -> None:
    # The device answers the first System State runs and refuses only the last one.
    unit = RefusingUnit(range(7699, 7700))
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    assert api.dropped_optional_components == ("WpmGSystemState",)
    assert all(getattr(api.system_state, name) is None for name in api.system_state.declared_fields)
    assert api.alarms.level_3_notification_heating_circuit_2_temperature is True
    # No retry from an earlier start: every read stays inside the declared ranges.
    declared = {address for low, high in WPMG_INPUT_RANGES for address in range(low, high + 1)}
    assert all(set(range(event.address, event.address + event.count)) <= declared for event in unit.read_events)

    reads_before = len(unit.read_events)
    await api.async_update()
    later = {address for event in unit.read_events[reads_before:] for address in range(event.address, event.address + event.count)}
    assert {6020, 9046} <= later  # the second poll still reads System Values and Alarms
    assert later.isdisjoint(STATE)
    assert all(getattr(api.system_state, name) is None for name in api.system_state.declared_fields)


@pytest.mark.asyncio
async def test_both_optional_blocks_refused_in_one_poll() -> None:
    unit = RefusingUnit(range(7499, 9063))
    api = WpmGStiebelEltronAPI(unit)
    await api.async_update()
    assert api.dropped_optional_components == ("WpmGSystemState", "WpmGAlarms")
    assert api.system_values.brine_inlet_temperature == pytest.approx(23.7)
    for block in (api.system_state, api.alarms):
        assert all(getattr(block, name) is None for name in block.declared_fields)

    reads_before = len(unit.read_events)
    await api.async_update()
    later = {address for event in unit.read_events[reads_before:] for address in range(event.address, event.address + event.count)}
    assert 6020 in later  # the second poll still reads System Values
    assert later.isdisjoint(range(7499, 9063))
    declared = {address for low, high in WPMG_INPUT_RANGES for address in range(low, high + 1)}
    assert all(set(range(event.address, event.address + event.count)) <= declared for event in unit.read_events)
    for block in (api.system_state, api.alarms):
        assert all(getattr(block, name) is None for name in block.declared_fields)


@pytest.mark.asyncio
async def test_busy_optional_block_fails_the_poll_and_is_kept() -> None:
    # Only an illegal-address refusal drops a block; a transient error must not.
    unit = RefusingUnit()
    unit.fail_read(7699, ServerDeviceBusyError(), register_type="input")
    api = WpmGStiebelEltronAPI(unit)
    with pytest.raises(ServerDeviceBusyError):
        await api.async_update()
    assert api.dropped_optional_components == ()

    unit.fail_read(7699, None, register_type="input")
    await api.async_update()
    assert api.dropped_optional_components == ()
    assert api.system_state.control_signal_brine_pump is True


@pytest.mark.asyncio
async def test_async_read_raw_returns_the_declared_input_words() -> None:
    capture = _capture()
    api = WpmGStiebelEltronAPI(RefusingUnit())
    raw = await api.async_read_raw()
    assert set(raw) == {"input"}
    assert raw["input"][6020] == 2370
    assert raw["input"][6050] == 2199
    assert set(raw["input"]) == {address for address, _, _, _ in capture["rows"]} | set(HOURS)


@pytest.mark.asyncio
async def test_async_read_raw_skips_a_refused_optional_block() -> None:
    api = WpmGStiebelEltronAPI(RefusingUnit(ALARMS))
    raw = await api.async_read_raw()
    assert api.dropped_optional_components == ("WpmGAlarms",)
    assert not set(raw["input"]) & set(ALARMS)
    assert raw["input"][6020] == 2370

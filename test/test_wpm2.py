"""WPM-2 mappings captured from a WPL 18 cool / ISG 12.2.3 installation."""

import pytest
from modbus_connection import IllegalDataAddressError
from modbus_connection.mock import MockModbusConnection
from modbus_connection.model import Component

from pystiebeleltron import ControllerModel, get_controller_model
from pystiebeleltron.wpm import WpmStiebelEltronAPI
from pystiebeleltron.wpm2 import Wpm2StiebelEltronAPI


@pytest.mark.asyncio
async def test_wpm2_factory_map_and_other_models_are_isolated():
    connection = MockModbusConnection()
    unit = connection.for_unit(1)
    unit.input.update({address: 0x8000 for address in range(10000)})
    unit.holding.update({address: 0x8000 for address in range(5000)})
    unit.input.update(
        {
            5001: 165,
            515: 231,
            541: 235,
            542: 358,
            543: 573,
            544: 362,
            546: 1452,
            2502: 65,
            2504: 0xFFFF,
            3522: 82,
            3523: 216,
            3524: 4,
            3525: 12,
            3526: 968,
            3527: 85,
            3528: 123,
            3529: 6,
            3530: 234,
            3531: 7,
            3532: 45,
            3533: 345,
            3534: 8,
            3535: 56,
            3536: 456,
            3537: 9,
            3539: 9149,
            3542: 6293,
            3544: 1234,  # Object 1036 must not be interpreted as cooling hours.
            3545: 15,
            3546: 10,
            3547: 84,
            5002: 1,
            5003: 0,
        }
    )
    assert await get_controller_model(unit) is ControllerModel.WPM_2
    api = Wpm2StiebelEltronAPI(unit)
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 == 23.1
    assert api.system_values.actual_return_temperature == 23.5
    assert api.system_values.heat_pumps[0].flow_temperature == 35.8
    assert api.system_values.hot_gas_temperature == 57.3
    assert api.system_values.low_pressure == 3.62
    assert api.system_values.high_pressure == 14.52
    assert api.system_state.bus_status == -1
    assert api.system_state.operating_status_wpm_3 == 65
    assert api.energy_data.vd_heating_day == 82
    assert api.energy_data.vd_heating_total == 4216
    assert api.energy_data.vd_dhw_day == 12
    assert api.energy_data.vd_dhw_total == 85968
    assert api.energy_data.nhz_heating_total == 6123
    assert api.energy_data.nhz_dhw_total == 7234
    assert api.energy_data.vd_heating_day_consumed == 45
    assert api.energy_data.vd_heating_total_consumed == 8345
    assert api.energy_data.vd_dhw_day_consumed == 56
    assert api.energy_data.vd_dhw_total_consumed == 9456
    assert api.energy_data.vd_heating == 9149
    assert api.energy_data.vd_dhw == 6293
    assert api.energy_data.vd_cooling is None
    assert api.energy_data.nhz_1 == 15
    assert api.energy_data.nhz_2 == 10
    assert api.energy_data.nhz_1_2 == 84
    assert api.sg_physical_inputs.sg_input_1 is True
    assert api.sg_physical_inputs.sg_input_2 is False
    assert api.wpm2_inputs is api.sg_physical_inputs
    assert all(event.address < 9000 for event in unit.read_events)
    unit.input[515] = 0x8000
    unit.input.update({2504: 0x8000, 5002: 2, 5003: 0x8000})
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 is None
    assert api.system_state.bus_status is None
    assert api.sg_physical_inputs.sg_input_1 is None
    assert api.sg_physical_inputs.sg_input_2 is None
    generic = WpmStiebelEltronAPI(unit)
    await generic.async_update()
    assert generic.energy_data.vd_heating_day is None
    await connection.close()


@pytest.mark.asyncio
async def test_wpm2_read_only_profile(mock_modbus_unit):
    unit = mock_modbus_unit
    unit.input.update(dict(enumerate((0x8000, 9328, 0x8000, 0x8000, 6321, 0x8000, 0x8000), 3538)))
    unit.holding.update(dict(enumerate((3, 240, 230, 55, 240, 230, 55, 0x9000, 0xFF9C, 450, 400, 1, 0xFF9C), 1500)))
    unit.holding[4000] = 0
    api = Wpm2StiebelEltronAPI(unit)
    for component in vars(api).values():
        if isinstance(component, Component):
            assert all(not field.writable for field in component._register_fields.values())
    for name in ("extended_system_parameters", "extended_energy_management_settings", "ventilation_parameters", "ventilation_values", "heating_circuit_4_5_values"):
        assert getattr(api, name, None) is None
    assert not hasattr(api.system_parameters, "reset")
    assert not hasattr(api.system_parameters, "restart_isg")
    assert not hasattr(api.energy_management_settings, "sg_ready_input_1")
    raw = await api.async_read_raw()
    assert set(raw["holding"]) == {*range(1500, 1513), 4000}
    assert [(e.address, e.count) for e in unit.read_events if e.register_type == "holding"] == [(1500, 13), (4000, 1)]
    assert api.system_parameters.operating_mode == 3
    assert api.system_parameters.comfort_temperature_hk_1 == 24
    assert api.system_parameters.eco_temperature_hk_2 == 23
    assert api.system_parameters.heating_curve_rise_hk_2 == 0.55
    assert api.system_parameters.fixed_value_operation is None
    assert api.system_parameters.dual_mode_temp_hzg == -10
    assert api.system_parameters.comfort_temperature_dhw == 45
    assert api.system_parameters.eco_temperature_dhw == 40
    assert api.energy_management_settings.switch_sg_ready_on_and_off is False
    assert api.energy_data.vd_heating == 9328
    assert api.energy_data.vd_dhw == 6321
    assert api.energy_data.vd_cooling is None


@pytest.mark.asyncio
async def test_wpm2_refused_sg_inputs_are_optional(mock_modbus_unit):
    unit = mock_modbus_unit
    unit.input[515] = 304
    unit.fail_read(5002, IllegalDataAddressError(), register_type="input")
    api = Wpm2StiebelEltronAPI(unit)
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 == 30.4
    assert any(e.address == 5002 for e in unit.read_events)
    assert api.sg_physical_inputs.sg_input_1 is None
    assert api.sg_physical_inputs.sg_input_2 is None
    unit.read_events.clear()
    unit.input[515] = 305
    await api.async_update()
    assert api.system_values.actual_temperature_hk_1 == 30.5
    assert all(e.address + e.count <= 5002 for e in unit.read_events)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("field", "address", "words", "expected", "combined_field", "day_address"),
    [
        ("nhz_heating_total", 3528, (123, 6), 6123, None, None),
        ("nhz_dhw_total", 3530, (234, 7), 7234, None, None),
        ("vd_heating_day_consumed", 3532, (45,), 45, "vd_heating_day_and_total_consumed", 3532),
        ("vd_heating_total_consumed", 3533, (345, 8), 8345, "vd_heating_day_and_total_consumed", 3532),
        ("vd_dhw_day_consumed", 3535, (56,), 56, "vd_dhw_day_and_total_consumed", 3535),
        ("vd_dhw_total_consumed", 3536, (456, 9), 9456, "vd_dhw_day_and_total_consumed", 3535),
    ],
    ids=["booster-heating", "booster-dhw", "consumed-heating-day", "consumed-heating-total", "consumed-dhw-day", "consumed-dhw-total"],
)
async def test_wpm2_energy_unavailable_words_recover(field, address, words, expected, combined_field, day_address):
    """Each unavailable word hides its field; valid data restores it on the next poll."""
    connection = MockModbusConnection()
    try:
        unit = connection.for_unit(1)
        unit.input.update({register: 0x8000 for register in range(10000)})
        unit.holding.update({register: 0x8000 for register in range(5000)})
        unit.input.update({3532: 45, 3533: 345, 3534: 8, 3535: 56, 3536: 456, 3537: 9})
        unit.input.update(dict(enumerate(words, address)))
        api = Wpm2StiebelEltronAPI(unit)
        await api.async_update()
        assert getattr(api.energy_data, field) == expected
        combined = 8390 if day_address == 3532 else 9512
        if combined_field:
            assert getattr(api.energy_data, combined_field) == combined

        for offset, word in enumerate(words):
            unit.input[address + offset] = 0x8000
            await api.async_update()
            assert getattr(api.energy_data, field) is None
            if combined_field:
                assert getattr(api.energy_data, combined_field) is None

            unit.input[address + offset] = word
            await api.async_update()
            assert getattr(api.energy_data, field) == expected
            if combined_field:
                assert getattr(api.energy_data, combined_field) == combined

        if combined_field:
            unit.input[day_address] += 1
            await api.async_update()
            assert getattr(api.energy_data, combined_field) == combined + 1
    finally:
        await connection.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode,day_address", [("heating", 3532), ("dhw", 3535)])
@pytest.mark.parametrize("total_first", [True, False], ids=["total-first", "day-first"])
async def test_wpm2_consumed_energy_midnight_transfer(mode, day_address, total_first):
    """Both transfer orders preserve the consumed total without counting the day twice."""
    connection = MockModbusConnection()
    try:
        unit = connection.for_unit(1)
        unit.input.update({register: 0x8000 for register in range(10000)})
        unit.holding.update({register: 0x8000 for register in range(5000)})
        api = Wpm2StiebelEltronAPI(unit)
        combined_field = f"vd_{mode}_day_and_total_consumed"
        # Cross a kWh/MWh word boundary as 12 kWh moves into the 4990 kWh total.
        readings = [(12, 990, 4), (12, 2, 5) if total_first else (0, 990, 4), (0, 2, 5), (1, 2, 5)]
        for words, expected in zip(readings, (5002, 5002, 5002, 5003), strict=True):
            unit.input.update(dict(enumerate(words, day_address)))
            await api.async_update()
            assert getattr(api.energy_data, f"vd_{mode}_day_consumed") == words[0]
            assert getattr(api.energy_data, f"vd_{mode}_total_consumed") == words[1] + 1000 * words[2]
            assert getattr(api.energy_data, combined_field) == expected
    finally:
        await connection.close()

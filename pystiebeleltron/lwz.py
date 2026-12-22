"""Modbus api for stiebel eltron heat pumps. This file is generated. Do not modify it manually."""

from __future__ import annotations

from enum import Enum

from modbus_connection import ModbusUnit
from modbus_connection.model import Component, Raw, boolean, gauge, integer

from . import UNAVAILABLE, in_range, scaled_sum, whole_in_range
from ._components import ControllerComponents
from ._day_and_total import DayAndTotalCounter

LWZ_HOLDING_RANGES = ((1000, 1026), (4000, 4002), (4249, 4251), (4253, 4258), (4271, 4277))
LWZ_INPUT_RANGES = ((0, 33), (2000, 2004), (3000, 3031), (3679, 3679), (3689, 3697), (5000, 5001), (5219, 5221), (5229, 5230))


class OperatingMode(Enum):
    """Enum for the operation mode of the heat pump."""

    AUTOMATIC = 11  # AUTOMATIK
    STANDBY = 1  # BEREITSCHAFT
    DAY_MODE = 3  # TAGBETRIEB
    SETBACK_MODE = 4  # ABSENKBETRIEB
    DHW = 5  # WARMWASSER
    MANUAL_MODE = 14  # HANDBETRIEB
    EMERGENCY_OPERATION = 0  # NOTBETRIEB


class LwzSystemValues(Component):
    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    actual_room_t_hc1 = gauge(0, 0.1, nan=UNAVAILABLE, unit="°C")
    set_room_temperature_hc1 = gauge(1, 0.1, nan=UNAVAILABLE, unit="°C")
    relative_humidity_hc1 = gauge(2, 0.1, nan=UNAVAILABLE, unit="%")
    actual_room_t_hc2 = gauge(3, 0.1, nan=UNAVAILABLE, unit="°C")
    set_room_temperature_hc2 = gauge(4, 0.1, nan=UNAVAILABLE, unit="°C")
    relative_humidity_hc2 = gauge(5, 0.1, nan=UNAVAILABLE, unit="%")
    outside_temperature = gauge(6, 0.1, nan=UNAVAILABLE, unit="°C")
    actual_value_hc1 = gauge(7, 0.1, nan=UNAVAILABLE, unit="°C")
    set_value_hc1 = gauge(8, 0.1, nan=UNAVAILABLE, unit="°C")
    actual_value_hc2 = gauge(9, 0.1, nan=UNAVAILABLE, unit="°C")
    set_value_hc2 = gauge(10, 0.1, nan=UNAVAILABLE, unit="°C")
    flow_temperature = gauge(11, 0.1, nan=UNAVAILABLE, unit="°C")
    return_temperature = gauge(12, 0.1, nan=UNAVAILABLE, unit="°C")
    pressure_htg_circ = gauge(13, 0.1, nan=UNAVAILABLE, unit="bar")
    flow_rate = gauge(14, 0.1, nan=UNAVAILABLE, unit="l/min")
    actual_dhw_t = gauge(15, 0.1, nan=UNAVAILABLE, unit="°C")
    dhw_set_temperature = gauge(16, 0.1, nan=UNAVAILABLE, unit="°C")
    ventilation_air_actual_fan_speed = integer(17, signed=False, nan=UNAVAILABLE, unit="Hz")
    ventilation_air_set_flow_rate = integer(18, signed=False, nan=UNAVAILABLE, unit="m³/h")
    extract_air_actual_fan_speed = integer(19, signed=False, nan=UNAVAILABLE, unit="Hz")
    extract_air_set_flow_rate = integer(20, signed=False, nan=UNAVAILABLE, unit="m³/h")
    extract_air_humidity = integer(21, signed=False, nan=UNAVAILABLE, unit="%")
    extract_air_temp = gauge(22, 0.1, nan=UNAVAILABLE, unit="°C")
    extract_air_dew_point = gauge(23, 0.1, nan=UNAVAILABLE, unit="°C")
    dew_point_temp_hc1 = gauge(24, 0.1, nan=UNAVAILABLE, unit="°C")
    dew_point_temp_hc2 = gauge(25, 0.1, nan=UNAVAILABLE, unit="°C")
    collector_temperature = gauge(26, 0.1, nan=UNAVAILABLE, unit="°C")
    hot_gas_temperature = gauge(27, 0.1, nan=UNAVAILABLE, unit="°C")
    high_pressure = gauge(28, 0.01, nan=UNAVAILABLE, unit="bar")
    low_pressure = gauge(29, 0.01, nan=UNAVAILABLE, unit="bar")
    compressor_starts_hi = integer(30, signed=False, nan=UNAVAILABLE)
    compressor_speed = integer(31, signed=False, nan=UNAVAILABLE, unit="Hz")
    mixed_water_amount = integer(32, signed=False, nan=UNAVAILABLE, unit="l")
    compressor_starts_low = integer(33, signed=False, nan=UNAVAILABLE)

    @property
    def compressor_starts(self) -> int | None:
        """Total compressor starts, combined from the HI/LOW registers."""
        high = self.compressor_starts_hi
        low = self.compressor_starts_low
        if high is None or low is None:
            return None
        return high * 1000 + low


class LwzSystemParameters(Component):
    register_space = "holding"
    register_ranges = LWZ_HOLDING_RANGES

    operating_mode = integer(1000, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 14))
    room_temperature_day_hk1 = gauge(1001, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    room_temperature_night_hk1 = gauge(1002, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    manual_hc_set_hk1 = gauge(1003, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 65))
    room_temperature_day_hk2 = gauge(1004, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    room_temperature_night_hk2 = gauge(1005, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    manual_hc_set_hk2 = gauge(1006, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 65))
    gradient_hk1 = gauge(1007, 0.01, nan=UNAVAILABLE, writable=in_range(0, 5))
    low_end_hk1 = gauge(1008, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(0, 20))
    gradient_hk2 = gauge(1009, 0.01, nan=UNAVAILABLE, writable=in_range(0, 5))
    low_end_hk2 = gauge(1010, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(0, 20))
    dhw_set_day = gauge(1011, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 65))
    dhw_set_night = gauge(1012, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 65))
    dhw_set_manual = gauge(1013, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 65))
    mwm_set_day = integer(1014, signed=False, nan=UNAVAILABLE, unit="l", writable=whole_in_range(50, 288))
    mwm_set_night = integer(1015, signed=False, nan=UNAVAILABLE, unit="l", writable=whole_in_range(50, 288))
    mwm_set_manual = integer(1016, signed=False, nan=UNAVAILABLE, unit="l", writable=whole_in_range(50, 288))
    day_stage = integer(1017, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 3))
    night_stage = integer(1018, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 3))
    party_stage = integer(1019, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 3))
    manual_stage = integer(1020, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 3))
    room_temperature_day_hk1_cooling = gauge(1021, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    room_temperature_night_hk1_cooling = gauge(1022, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    room_temperature_day_hk2_cooling = gauge(1023, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    room_temperature_night_hk2_cooling = gauge(1024, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(10, 30))
    reset = boolean(1025, nan=UNAVAILABLE, writable=whole_in_range(0, 1))
    restart_isg = integer(1026, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 2))


class LwzSystemState(Component):
    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    operating_status = integer(2000, signed=False, nan=UNAVAILABLE)
    fault_status = boolean(2001, nan=UNAVAILABLE)
    bus_status = integer(2002, signed=False, nan=UNAVAILABLE)
    defrost_initiated = boolean(2003, nan=UNAVAILABLE)
    operating_status_2 = integer(2004, signed=False, nan=UNAVAILABLE)


class LwzEnergyData(Component):
    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    heat_meter_htg_day = integer(3000, signed=False, nan=UNAVAILABLE, unit="kWh")
    heat_meter_htg_ttl = scaled_sum(3001, (1, 1000), unit="kWh")
    heat_meter_dhw_day = integer(3003, signed=False, nan=UNAVAILABLE, unit="kWh")
    heat_meter_dhw_ttl = scaled_sum(3004, (1, 1000), unit="kWh")
    heat_m_boost_htg_ttl = scaled_sum(3006, (1, 1000), unit="kWh")
    heat_m_boost_dhw_ttl = scaled_sum(3008, (1, 1000), unit="kWh")
    heat_m_recovery_day = integer(3010, signed=False, nan=UNAVAILABLE, unit="kWh")
    heat_m_recovery_ttl = scaled_sum(3011, (1, 1000), unit="kWh")
    hm_solar_htg_day = integer(3013, signed=False, nan=UNAVAILABLE, unit="kWh")
    hm_solar_htg_total = scaled_sum(3014, (1, 1000), unit="kWh")
    hm_solar_dhw_day = integer(3016, signed=False, nan=UNAVAILABLE, unit="kWh")
    hm_solar_dwh_total = scaled_sum(3017, (1, 1000), unit="kWh")
    hm_cooling_total = scaled_sum(3019, (1, 1000), unit="kWh")
    pwr_con_htg_day = integer(3021, signed=False, nan=UNAVAILABLE, unit="kWh")
    pwr_con_htg_ttl = scaled_sum(3022, (1, 1000), unit="kWh")
    pwr_con_dhw_day = integer(3024, signed=False, nan=UNAVAILABLE, unit="kWh")
    pwr_con_dhw_ttl = scaled_sum(3025, (1, 1000), unit="kWh")
    compressor_heating = integer(3027, signed=False, nan=UNAVAILABLE, unit="h")
    compressor_cooling = integer(3028, signed=False, nan=UNAVAILABLE, unit="h")
    compressor_dhw = integer(3029, signed=False, nan=UNAVAILABLE, unit="h")
    elec_booster_heating = integer(3030, signed=False, nan=UNAVAILABLE, unit="h")
    elec_booster_dhw = integer(3031, signed=False, nan=UNAVAILABLE, unit="h")

    _DAY_AND_TOTAL = (
        ("heat_meter_htg_day", "heat_meter_htg_ttl", "heat_meter_htg_day_and_total"),
        ("heat_meter_dhw_day", "heat_meter_dhw_ttl", "heat_meter_dhw_day_and_total"),
        ("heat_m_recovery_day", "heat_m_recovery_ttl", "heat_m_recovery_day_and_total"),
        ("hm_solar_htg_day", "hm_solar_htg_total", "hm_solar_htg_day_and_total"),
        ("hm_solar_dhw_day", "hm_solar_dwh_total", "hm_solar_dhw_day_and_total"),
        ("pwr_con_htg_day", "pwr_con_htg_ttl", "pwr_con_htg_day_and_total"),
        ("pwr_con_dhw_day", "pwr_con_dhw_ttl", "pwr_con_dhw_day_and_total"),
    )

    def __init__(self, unit: ModbusUnit, index: int = 1) -> None:
        super().__init__(unit, index)
        self._day_and_total = {key: DayAndTotalCounter() for _, _, key in self._DAY_AND_TOTAL}

    def notify(self) -> None:
        """Refresh the monotonic day-and-total counters, then notify listeners."""
        for day_attr, total_attr, key in self._DAY_AND_TOTAL:
            day = getattr(self, day_attr)
            total = getattr(self, total_attr)
            if day is not None and total is not None:
                self._day_and_total[key].update(day, total)
        super().notify()

    @property
    def heat_meter_htg_day_and_total(self) -> int | None:
        if self.heat_meter_htg_day is None or self.heat_meter_htg_ttl is None:
            return None
        return self._day_and_total["heat_meter_htg_day_and_total"].value

    @property
    def heat_meter_dhw_day_and_total(self) -> int | None:
        if self.heat_meter_dhw_day is None or self.heat_meter_dhw_ttl is None:
            return None
        return self._day_and_total["heat_meter_dhw_day_and_total"].value

    @property
    def heat_m_recovery_day_and_total(self) -> int | None:
        if self.heat_m_recovery_day is None or self.heat_m_recovery_ttl is None:
            return None
        return self._day_and_total["heat_m_recovery_day_and_total"].value

    @property
    def hm_solar_htg_day_and_total(self) -> int | None:
        if self.hm_solar_htg_day is None or self.hm_solar_htg_total is None:
            return None
        return self._day_and_total["hm_solar_htg_day_and_total"].value

    @property
    def hm_solar_dhw_day_and_total(self) -> int | None:
        if self.hm_solar_dhw_day is None or self.hm_solar_dwh_total is None:
            return None
        return self._day_and_total["hm_solar_dhw_day_and_total"].value

    @property
    def pwr_con_htg_day_and_total(self) -> int | None:
        if self.pwr_con_htg_day is None or self.pwr_con_htg_ttl is None:
            return None
        return self._day_and_total["pwr_con_htg_day_and_total"].value

    @property
    def pwr_con_dhw_day_and_total(self) -> int | None:
        if self.pwr_con_dhw_day is None or self.pwr_con_dhw_ttl is None:
            return None
        return self._day_and_total["pwr_con_dhw_day_and_total"].value


class LwzEnergyManagementSettings(Component):
    register_space = "holding"
    register_ranges = LWZ_HOLDING_RANGES

    switch_sg_ready_on_and_off = boolean(4000, nan=UNAVAILABLE, writable=whole_in_range(0, 1))
    sg_ready_input_1 = boolean(4001, nan=UNAVAILABLE, writable=whole_in_range(0, 1))
    sg_ready_input_2 = boolean(4002, nan=UNAVAILABLE, writable=whole_in_range(0, 1))


class LwzEnergySystemInformation(Component):
    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    sg_ready_operating_state = integer(5000, signed=False, nan=UNAVAILABLE)
    controller_identification = integer(5001, signed=False, nan=UNAVAILABLE)


class LwzExtendedEnergyData(Component):
    """Registers not every machine serves, read on their own.

    A controller without them answers the block with illegal data address, which
    would fail a pooled read for everything else too, so
    :class:`~pystiebeleltron._components.ControllerComponents` reads this block
    separately and drops it once the controller has refused it without ever
    having answered it.
    """

    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    inverter_power = gauge(3679, 0.01, nan=UNAVAILABLE, unit="kW")
    efficiency_heating_1_24_h = integer(3689, signed=False, nan=UNAVAILABLE)
    efficiency_heating_1_12_m = integer(3690, signed=False, nan=UNAVAILABLE)
    efficiency_heating_13_24_m = integer(3691, signed=False, nan=UNAVAILABLE)
    efficiency_cooling_1_24_h = integer(3692, signed=False, nan=UNAVAILABLE)
    efficiency_cooling_1_12_m = integer(3693, signed=False, nan=UNAVAILABLE)
    efficiency_cooling_13_24_m = integer(3694, signed=False, nan=UNAVAILABLE)
    efficiency_dhw_1_24_h = integer(3695, signed=False, nan=UNAVAILABLE)
    efficiency_dhw_1_12_m = integer(3696, signed=False, nan=UNAVAILABLE)
    efficiency_dhw_13_24_m = integer(3697, signed=False, nan=UNAVAILABLE)


class LwzExtendedEnergyManagementSettings(Component):
    """Registers not every machine serves, read on their own.

    A controller without them answers the block with illegal data address, which
    would fail a pooled read for everything else too, so
    :class:`~pystiebeleltron._components.ControllerComponents` reads this block
    separately and drops it once the controller has refused it without ever
    having answered it.
    """

    register_space = "holding"
    register_ranges = LWZ_HOLDING_RANGES

    sg_ready_enabled = integer(4249, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 65535))
    sg_ready_input = integer(4250, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 65535))
    heating_buffer = integer(4251, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 65535))
    load_temperature_hc1 = gauge(4253, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_hc2 = gauge(4254, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_dhw = gauge(4255, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    power_consumption_control = boolean(4256, nan=UNAVAILABLE)
    input_mode = integer(4257, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 65535))
    power_limit = integer(4258, signed=False, nan=UNAVAILABLE, writable=whole_in_range(0, 65535))
    load_temperature_hc1_2 = gauge(4271, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_hc2_2 = gauge(4272, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_hc3 = gauge(4273, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_hc4 = gauge(4274, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_hc5 = gauge(4275, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_buffer = gauge(4276, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))
    load_temperature_dhw_2 = gauge(4277, 0.1, nan=UNAVAILABLE, unit="°C", writable=in_range(-3276.7, 3276.7))


class LwzExtendedEnergySystemInformation(Component):
    """Registers not every machine serves, read on their own.

    A controller without them answers the block with illegal data address, which
    would fail a pooled read for everything else too, so
    :class:`~pystiebeleltron._components.ControllerComponents` reads this block
    separately and drops it once the controller has refused it without ever
    having answered it.
    """

    register_space = "input"
    register_ranges = LWZ_INPUT_RANGES

    sg_ready_inputs_active = integer(5219, signed=False, nan=UNAVAILABLE)
    sg_ready_bit_1 = integer(5220, signed=False, nan=UNAVAILABLE)
    sg_ready_bit_2 = integer(5221, signed=False, nan=UNAVAILABLE)
    user_power_limit = integer(5229, signed=False, nan=UNAVAILABLE, unit="W")
    electrical_power_limit_requested = integer(5230, signed=False, nan=UNAVAILABLE, unit="W")


class LwzStiebelEltronAPI:
    """Stiebel Eltron heat pump API over a modbus_connection ModbusUnit."""

    def __init__(self, unit: ModbusUnit) -> None:
        self.system_values = LwzSystemValues(unit)
        self.system_parameters = LwzSystemParameters(unit)
        self.system_state = LwzSystemState(unit)
        self.energy_data = LwzEnergyData(unit)
        self.energy_management_settings = LwzEnergyManagementSettings(unit)
        self.energy_system_information = LwzEnergySystemInformation(unit)
        self.extended_energy_data = LwzExtendedEnergyData(unit)
        self.extended_energy_management_settings = LwzExtendedEnergyManagementSettings(unit)
        self.extended_energy_system_information = LwzExtendedEnergySystemInformation(unit)
        self._group = ControllerComponents(
            unit,
            required=[
                self.system_values,
                self.system_parameters,
                self.system_state,
                self.energy_data,
                self.energy_management_settings,
                self.energy_system_information,
            ],
            optional=[
                self.extended_energy_data,
                self.extended_energy_management_settings,
                self.extended_energy_system_information,
            ],
        )

    async def async_update(self) -> None:
        """Read every component the controller serves, in one poll."""
        await self._group.async_update()

    async def async_read_raw(self) -> Raw:
        """Read every component the controller serves, in one poll."""
        return await self._group.async_read_raw()

    @property
    def dropped_optional_components(self) -> tuple[str, ...]:
        """Class names of optional components the controller refused and that are no longer read."""
        return tuple(type(component).__name__ for component in self._group.dropped_optional)

    def get_current_temp(self) -> float | None:
        """Get the current room temperature."""
        return self.system_values.actual_room_t_hc1

    def get_target_temp(self) -> float | None:
        """Get the target room temperature."""
        return self.system_parameters.room_temperature_day_hk1

    async def set_target_temp(self, temp: float) -> None:
        """Set the target room temperature (day)(HC1)."""
        await self.system_parameters.write("room_temperature_day_hk1", temp)

    def get_current_humidity(self) -> float | None:
        """Get the current room humidity."""
        return self.system_values.relative_humidity_hc1

    def get_operation(self) -> OperatingMode:
        """Return the current mode of operation.

        Reads as ``EMERGENCY_OPERATION`` before the first poll and while the
        register is unavailable. Raises ``ValueError`` for a code the
        :class:`OperatingMode` enum does not list.
        """
        op_mode = self.system_parameters.operating_mode
        if op_mode is None:
            return OperatingMode.EMERGENCY_OPERATION
        return OperatingMode(int(op_mode))

    async def set_operation(self, mode: OperatingMode) -> None:
        """Set the operation mode."""
        await self.system_parameters.write("operating_mode", mode.value)

    def get_heating_status(self) -> bool:
        """Return heater status."""
        value = self.system_state.operating_status
        if value is None:
            return False
        return bool(int(value) & (1 << 2))

    def get_cooling_status(self) -> bool:
        """Cooling status."""
        value = self.system_state.operating_status
        if value is None:
            return False
        return bool(int(value) & (1 << 3))

    def get_filter_alarm_status(self) -> bool:
        """Return filter alarm."""
        value = self.system_state.operating_status
        if value is None:
            return False
        filter_mask = (1 << 8) | (1 << 12) | (1 << 13)
        return bool(int(value) & filter_mask)

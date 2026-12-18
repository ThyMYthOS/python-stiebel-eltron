"""Experimental read-only WPM-2 profile for model 165, observed on a WPL 18 cool."""

from modbus_connection import ModbusUnit
from modbus_connection.model import Component, Raw, boolean, gauge, integer

from . import UNAVAILABLE, scaled_sum
from ._components import ControllerComponents
from ._day_and_total import DayAndTotalCounter
from .wpm import WPM_INPUT_RANGES, WpmEnergySystemInformation, WpmSystemValues


class Wpm2SystemValues(WpmSystemValues):
    # The WPM-2 UI reports HC1 at 515 (507 unavailable) and HP1 return
    # at 541. They can differ even on a direct heating circuit.
    actual_temperature_hk_1 = gauge(515, 0.1, nan=UNAVAILABLE, unit="°C")
    actual_return_temperature = gauge(541, 0.1, nan=UNAVAILABLE, unit="°C")
    hot_gas_temperature = gauge(543, 0.1, nan=UNAVAILABLE, unit="°C")
    high_pressure = gauge(546, 0.01, nan=UNAVAILABLE, unit="bar")
    low_pressure = gauge(544, 0.01, nan=UNAVAILABLE, unit="bar")


class Wpm2SystemParameters(Component):
    """Only the readbacks observed on model 165. No reset or restart commands."""

    register_space = "holding"
    register_ranges = ((1500, 1512),)

    operating_mode = integer(1500, signed=False, nan=UNAVAILABLE)
    comfort_temperature_hk_1 = gauge(1501, 0.1, nan=UNAVAILABLE, unit="°C")
    eco_temperature_hk_1 = gauge(1502, 0.1, nan=UNAVAILABLE, unit="°C")
    heating_curve_rise_hk_1 = gauge(1503, 0.01, nan=UNAVAILABLE)
    comfort_temperature_hk_2 = gauge(1504, 0.1, nan=UNAVAILABLE, unit="°C")
    eco_temperature_hk_2 = gauge(1505, 0.1, nan=UNAVAILABLE, unit="°C")
    heating_curve_rise_hk_2 = gauge(1506, 0.01, nan=UNAVAILABLE)
    fixed_value_operation = gauge(1507, 0.1, nan=(UNAVAILABLE, 0x9000), unit="°C")
    dual_mode_temp_hzg = gauge(1508, 0.1, nan=UNAVAILABLE, unit="°C")
    comfort_temperature_dhw = gauge(1509, 0.1, nan=UNAVAILABLE, unit="°C")
    eco_temperature_dhw = gauge(1510, 0.1, nan=UNAVAILABLE, unit="°C")
    dhw_stages = integer(1511, signed=False, nan=UNAVAILABLE)
    dual_mode_temp_ww = gauge(1512, 0.1, nan=UNAVAILABLE, unit="°C")


class Wpm2EnergyManagementSettings(Component):
    register_space = "holding"
    register_ranges = ((4000, 4000),)

    switch_sg_ready_on_and_off = boolean(4000, nan=UNAVAILABLE)


class Wpm2SystemState(Component):
    register_space = "input"
    register_ranges = WPM_INPUT_RANGES

    operating_status_wpm_3 = integer(2502, signed=False, nan=UNAVAILABLE)
    fault_status = boolean(2503, nan=UNAVAILABLE)
    bus_status = integer(2504, signed=True, nan=UNAVAILABLE)
    active_error = integer(2506, signed=False, nan=UNAVAILABLE)


class Wpm2EnergyData(Component):
    """Bind the system counters to HP1 and reuse the WPM midnight transfer logic."""

    register_space = "input"
    register_ranges = WPM_INPUT_RANGES

    vd_heating_day = integer(3522, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_heating_total = scaled_sum(3523, (1, 1000), unit="kWh")
    vd_dhw_day = integer(3525, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_dhw_total = scaled_sum(3526, (1, 1000), unit="kWh")
    nhz_heating_total = scaled_sum(3528, (1, 1000), unit="kWh")
    nhz_dhw_total = scaled_sum(3530, (1, 1000), unit="kWh")
    vd_heating_day_consumed = integer(3532, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_heating_total_consumed = scaled_sum(3533, (1, 1000), unit="kWh")
    vd_dhw_day_consumed = integer(3535, signed=False, nan=UNAVAILABLE, unit="kWh")
    vd_dhw_total_consumed = scaled_sum(3536, (1, 1000), unit="kWh")
    # The single compressor matches the generic "VD 2" slots on this WPL:
    # 3538-3543 read unavailable, 9328 h, unavailable, unavailable, 6321 h, unavailable.
    vd_heating = integer(3539, signed=False, nan=UNAVAILABLE, unit="h")
    vd_dhw = integer(3542, signed=False, nan=UNAVAILABLE, unit="h")
    # 3544 maps to object 1036. WPM-2 cooling hours use 1037, absent here.
    vd_cooling: None = None
    nhz_1 = integer(3545, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_2 = integer(3546, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_1_2 = integer(3547, signed=False, nan=UNAVAILABLE, unit="h")

    _DAY_AND_TOTAL = (
        ("vd_heating_day", "vd_heating_total", "vd_heating_day_and_total"),
        ("vd_dhw_day", "vd_dhw_total", "vd_dhw_day_and_total"),
        ("vd_heating_day_consumed", "vd_heating_total_consumed", "vd_heating_day_and_total_consumed"),
        ("vd_dhw_day_consumed", "vd_dhw_total_consumed", "vd_dhw_day_and_total_consumed"),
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
    def vd_heating_day_and_total(self) -> int | None:
        if self.vd_heating_day is None or self.vd_heating_total is None:
            return None
        return self._day_and_total["vd_heating_day_and_total"].value

    @property
    def vd_dhw_day_and_total(self) -> int | None:
        if self.vd_dhw_day is None or self.vd_dhw_total is None:
            return None
        return self._day_and_total["vd_dhw_day_and_total"].value

    @property
    def vd_heating_day_and_total_consumed(self) -> int | None:
        if self.vd_heating_day_consumed is None or self.vd_heating_total_consumed is None:
            return None
        return self._day_and_total["vd_heating_day_and_total_consumed"].value

    @property
    def vd_dhw_day_and_total_consumed(self) -> int | None:
        if self.vd_dhw_day_consumed is None or self.vd_dhw_total_consumed is None:
            return None
        return self._day_and_total["vd_dhw_day_and_total_consumed"].value


class Wpm2PhysicalInputs(Component):
    # Outside the published WPM table. ISG 12.2.3 WPM-isg-modbus.csv
    # lists 35003/35004 as SG module inputs (objects 60321/60322).
    register_space = "input"
    register_ranges = ((5002, 5003),)
    sg_input_1 = boolean(5002, nan=UNAVAILABLE)
    sg_input_2 = boolean(5003, nan=UNAVAILABLE)


class Wpm2StiebelEltronAPI:
    """Construct only the components supported by the read-only profile."""

    def __init__(self, unit: ModbusUnit) -> None:
        self.system_values = Wpm2SystemValues(unit)
        self.system_parameters = Wpm2SystemParameters(unit)
        self.system_state = Wpm2SystemState(unit)
        self.energy_data = Wpm2EnergyData(unit)
        self.energy_management_settings = Wpm2EnergyManagementSettings(unit)
        self.energy_system_information = WpmEnergySystemInformation(unit)
        self.sg_physical_inputs = Wpm2PhysicalInputs(unit)
        self._group = ControllerComponents(
            unit,
            retry_register_start=True,
            required=[self.system_values, self.system_parameters, self.system_state, self.energy_data, self.energy_management_settings, self.energy_system_information],
            optional=[self.sg_physical_inputs],
        )

    @property
    def wpm2_inputs(self) -> Wpm2PhysicalInputs:
        """Alias used by the companion integration."""
        return self.sg_physical_inputs

    async def async_update(self) -> None:
        """Read every component the controller serves, in one poll."""
        await self._group.async_update()

    async def async_read_raw(self) -> Raw:
        """Read every component the controller serves, in one poll."""
        return await self._group.async_read_raw()

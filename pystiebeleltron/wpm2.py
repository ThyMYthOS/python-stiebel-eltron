"""WPM-2 / model 165 map, verified on WPL 18 cool with IWS-2-EEV.

Only manufacturer-mapped registers are read by this profile.
"""

from modbus_connection import ModbusUnit
from modbus_connection.model import Component, gauge, integer

from . import UNAVAILABLE, scaled_sum
from ._components import ControllerComponents
from .wpm import WpmEnergyData, WpmStiebelEltronAPI, WpmSystemState, WpmSystemValues


class Wpm2SystemValues(WpmSystemValues):
    actual_temperature_hk_1 = gauge(515, 0.1, nan=UNAVAILABLE, unit="°C")
    # 515 is heating-circuit temperature, not the HP return on this controller.
    actual_return_temperature = gauge(541, 0.1, nan=UNAVAILABLE, unit="°C")
    hot_gas_temperature = gauge(543, 0.1, nan=UNAVAILABLE, unit="°C")
    high_pressure = gauge(546, 0.01, nan=UNAVAILABLE, unit="bar")
    low_pressure = gauge(544, 0.01, nan=UNAVAILABLE, unit="bar")


class Wpm2SystemState(WpmSystemState):
    bus_status = integer(2504, signed=True, nan=UNAVAILABLE)


class Wpm2EnergyData(WpmEnergyData):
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
    vd_heating = integer(3539, signed=False, nan=UNAVAILABLE, unit="h")
    vd_dhw = integer(3542, signed=False, nan=UNAVAILABLE, unit="h")
    vd_cooling = integer(3544, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_1 = integer(3545, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_2 = integer(3546, signed=False, nan=UNAVAILABLE, unit="h")
    nhz_1_2 = integer(3547, signed=False, nan=UNAVAILABLE, unit="h")


class Wpm2PhysicalInputs(Component):
    register_space = "input"
    register_ranges = ((5002, 5003),)
    sg_input_1 = integer(5002, signed=False, nan=UNAVAILABLE)
    sg_input_2 = integer(5003, signed=False, nan=UNAVAILABLE)


class Wpm2StiebelEltronAPI(WpmStiebelEltronAPI):
    def __init__(self, unit: ModbusUnit) -> None:
        super().__init__(unit)
        self.system_values = Wpm2SystemValues(unit)
        self.system_state = Wpm2SystemState(unit)
        self.energy_data = Wpm2EnergyData(unit)
        self.wpm2_inputs = Wpm2PhysicalInputs(unit)
        self._group = ControllerComponents(
            unit,
            retry_register_start=True,
            required=[self.system_values, self.system_parameters, self.system_state, self.energy_data, self.energy_management_settings, self.energy_system_information],
            optional=[self.wpm2_inputs],
        )

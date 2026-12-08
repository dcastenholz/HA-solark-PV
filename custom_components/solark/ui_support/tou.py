"""Time of Use support classes."""

from homeassistant.core import HomeAssistant

from ..data import SolArkData
from ..entry_map.register_entry import BatteryVoltageEntry, PowerEntry, SOCEntry, TimeOfUse_ChargeSellEntry, TimeOfUse_TimeEntry
from ..entry_map.sensor_entry import TimeOfUse_EnabledEntry
from ..maps.solark_register_map import SolArkRegisterMap
from ..maps.solark_sensor_map import BatteryMeasurementModeEntry, SolArkSensorMap


class TimeOfUsePeriod:
    """A single Time of Use period."""

    # enabled: TimeOfUse_EnabledEntry
    time: TimeOfUse_TimeEntry
    power: PowerEntry
    voltage: BatteryVoltageEntry
    soc: SOCEntry
    charge_sell: TimeOfUse_ChargeSellEntry

    def __init__(
        self,
        period: int,
        time: TimeOfUse_TimeEntry,
        power: PowerEntry,
        voltage: BatteryVoltageEntry,
        soc: SOCEntry,
        charge_sell: TimeOfUse_ChargeSellEntry,
    ):
        """Initialize a Time of Use period."""

        self.period = period
        self.time = time
        self.power = power
        self.voltage = voltage
        self.soc = soc
        self.charge_sell = charge_sell


class TimeOfUse:
    """The entire Time of Use data set."""

    _runtime_data: SolArkData

    enabled: TimeOfUse_EnabledEntry
    battery_measurement_mode: BatteryMeasurementModeEntry

    current: list[TimeOfUsePeriod]
    draft: list[TimeOfUsePeriod]

    period_1_current: TimeOfUsePeriod
    period_2_current: TimeOfUsePeriod
    period_3_current: TimeOfUsePeriod
    period_4_current: TimeOfUsePeriod
    period_5_current: TimeOfUsePeriod
    period_6_current: TimeOfUsePeriod

    period_1_draft: TimeOfUsePeriod
    period_2_draft: TimeOfUsePeriod
    period_3_draft: TimeOfUsePeriod
    period_4_draft: TimeOfUsePeriod
    period_5_draft: TimeOfUsePeriod
    period_6_draft: TimeOfUsePeriod

    def __init__(self, hass: HomeAssistant):
        """Initialize the Time of Use data set."""

        self.enabled = SolArkSensorMap.TIMEOFUSE_ENABLED
        self.battery_measurement_mode = SolArkSensorMap.BATT_MEASURE_MODE

        self.current: list[TimeOfUsePeriod]
        self.draft: list[TimeOfUsePeriod]

        self.period_1_current = TimeOfUsePeriod(
            1,
            SolArkRegisterMap.TIMEOFUSE_1_TIME,
            SolArkRegisterMap.TIMEOFUSE_1_POWER,
            SolArkRegisterMap.TIMEOFUSE_1_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_1_SOC,
            SolArkRegisterMap.TIMEOFUSE_1_CHARGE_SELL,
        )
        self.period_2_current = TimeOfUsePeriod(
            2,
            SolArkRegisterMap.TIMEOFUSE_2_TIME,
            SolArkRegisterMap.TIMEOFUSE_2_POWER,
            SolArkRegisterMap.TIMEOFUSE_2_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_2_SOC,
            SolArkRegisterMap.TIMEOFUSE_2_CHARGE_SELL,
        )
        self.period_3_current = TimeOfUsePeriod(
            3,
            SolArkRegisterMap.TIMEOFUSE_3_TIME,
            SolArkRegisterMap.TIMEOFUSE_3_POWER,
            SolArkRegisterMap.TIMEOFUSE_3_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_3_SOC,
            SolArkRegisterMap.TIMEOFUSE_3_CHARGE_SELL,
        )
        self.period_4_current = TimeOfUsePeriod(
            4,
            SolArkRegisterMap.TIMEOFUSE_4_TIME,
            SolArkRegisterMap.TIMEOFUSE_4_POWER,
            SolArkRegisterMap.TIMEOFUSE_4_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_4_SOC,
            SolArkRegisterMap.TIMEOFUSE_4_CHARGE_SELL,
        )
        self.period_5_current = TimeOfUsePeriod(
            5,
            SolArkRegisterMap.TIMEOFUSE_5_TIME,
            SolArkRegisterMap.TIMEOFUSE_5_POWER,
            SolArkRegisterMap.TIMEOFUSE_5_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_5_SOC,
            SolArkRegisterMap.TIMEOFUSE_5_CHARGE_SELL,
        )
        self.period_6_current = TimeOfUsePeriod(
            6,
            SolArkRegisterMap.TIMEOFUSE_6_TIME,
            SolArkRegisterMap.TIMEOFUSE_6_POWER,
            SolArkRegisterMap.TIMEOFUSE_6_VOLTAGE,
            SolArkRegisterMap.TIMEOFUSE_6_SOC,
            SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL,
        )

        self._runtime_data = hass.runtime_data
        self._client = self._runtime_data.modbus_client

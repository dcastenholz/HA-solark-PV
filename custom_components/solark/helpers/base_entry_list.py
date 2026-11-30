"""Helpers for setting default enabled SolArk sensors."""

from homeassistant.config_entries import ConfigEntry

from ..config.config_schema import CONF_OPTION_READ_TIME_OF_USE_REGISTERS
from ..entry_map.base_entry import BaseEntry
from ..entry_map.base_map import BaseMap
from ..entry_map.register_collection import RegisterCollection
from ..entry_map.register_range import RegisterRange
from ..helpers.entity_description_helper import EntityDescriptionHelper
from ..maps.solark_metrics_map import SolArkMetricsMap
from ..maps.solark_register_map import SolArkRegisterMap
from ..maps.solark_sensor_map import SolArkSensorMap

# Set the shared register map entries for the RegisterCollection class.
# RegisterCollection.set_register_map(value for value in vars(SolArkRegisterMap).values() if isinstance(value, BaseRegisterEntry))


class BaseEntryList:
    """Collections of predefined map entries."""

    ENABLED_BY_DEFAULT_INVERTER_DATA: RegisterCollection = RegisterCollection(
        ranges=[RegisterRange(SolArkRegisterMap.SN, SolArkRegisterMap.INFO_RATED_POWER)]
    )  # R3 - R16

    ENABLED_BY_DEFAULT_CLASSIC = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.DAILYINV_E),  # R60
            RegisterRange(SolArkRegisterMap.TOTALGRID_E),
            RegisterRange(SolArkRegisterMap.DAILYBATT_C_E),
            RegisterRange(SolArkRegisterMap.DAILYBATT_D_E),
            RegisterRange(SolArkRegisterMap.DAILYGRIDBUY_E),
            RegisterRange(SolArkRegisterMap.DAILYGRIDSELL_E),
            RegisterRange(SolArkRegisterMap.GRIDFREQ),
            RegisterRange(SolArkRegisterMap.DAILYLOAD_E),
            RegisterRange(SolArkRegisterMap.TOTALLOAD_E),  # R85
            RegisterRange(SolArkRegisterMap.TOTALINV_E),  # R96
            RegisterRange(SolArkRegisterMap.DAILYPV_E),  # R108
            RegisterRange(SolArkRegisterMap.INVL1L2_V),  # R156
            RegisterRange(SolArkRegisterMap.GEN_P),
            RegisterRange(SolArkRegisterMap.GRID_P),
            RegisterRange(SolArkRegisterMap.INVL1_P),
            RegisterRange(SolArkRegisterMap.INVL2_P),
            RegisterRange(SolArkRegisterMap.INV_P),
            RegisterRange(SolArkRegisterMap.LOAD_P),
            RegisterRange(SolArkRegisterMap.BATT_V),
            RegisterRange(SolArkRegisterMap.PV1_P),
            RegisterRange(SolArkRegisterMap.PV2_P),
            RegisterRange(SolArkRegisterMap.PV3_P),
            RegisterRange(SolArkRegisterMap.BATT_P),
            RegisterRange(SolArkRegisterMap.BATT_C),  # R191
        ]
    )

    ENABLED_BY_DEFAULT_CLASSIC_NON_REGISTERS: list[BaseEntry] = [
        SolArkMetricsMap.UPDATE_SUCCESSFUL_COUNT,
        SolArkSensorMap.FAULTMSG,
    ]

    METRICS_SENSORS: list[BaseEntry] = [
        SolArkMetricsMap.UPDATE_ATTEMPT_COUNT,
        SolArkMetricsMap.UPDATE_SUCCESSFUL_COUNT,
        SolArkMetricsMap.UPDATE_FAILED_COUNT,
        SolArkMetricsMap.READ_RESULT,
        SolArkMetricsMap.UPDATE_RESULT,
        SolArkMetricsMap.READ_DURATION,
        SolArkMetricsMap.UPDATE_DURATION,
        SolArkMetricsMap.READ_SUCCESSFUL_TIMESTAMP,
        SolArkMetricsMap.UPDATE_SUCCESSFUL_TIMESTAMP,
        SolArkMetricsMap.READ_FAILED_TIMESTAMP,
        SolArkMetricsMap.UPDATE_FAILED_TIMESTAMP,
        SolArkMetricsMap.UPDATE_RETURN_TYPE,
        SolArkMetricsMap.MAX_DATA_UPDATE_DURATION,
        SolArkMetricsMap.MIN_DATA_UPDATE_DURATION,
    ]

    TIME_OF_USE_REGISTER_RANGE = RegisterRange(SolArkRegisterMap.TIMEOFUSE_1_TIME, SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL)  # R250 - R279

    TIME_OF_USE_REGISTER_COLLECTION = RegisterCollection(ranges=[TIME_OF_USE_REGISTER_RANGE])

    # These ranges are set up to read up to 125 registers per read which is the SolArk modbus max.
    # They may be further broken down into smaller ranges if the user sets a lower max registers per read option.
    READ_REALTIME_REGISTER_COLLECTION = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.INFO_MPPT_PHASE_COUNTS_RAW, SolArkRegisterMap.SYSTEM_TIME_MS_RAW),  # R18 - R24
            RegisterRange(SolArkRegisterMap.DAILYINV_E, SolArkRegisterMap.PV3_C),  # R60 - R114
            # RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.GEN_FREQ),  # R150 - R196
            # RegisterRange(SolArkRegisterMap.BATT_MEASURE_MODE_RAW),  # R213
            # RegisterRange(SolArkRegisterMap.BATT_CHARGE_CURRENT_LIMIT),  # R230
            # RegisterRange(SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW),  # R248
            RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW),  # R150 - R248
            TIME_OF_USE_REGISTER_RANGE,  # R250 - R279
            RegisterRange(SolArkRegisterMap.BMS_CHARGING_VOLTAGE, SolArkRegisterMap.BMS_TEMP),  # R312 - R319
        ]
    )

    @staticmethod
    def _set_enabled_by_default(entries: list[BaseEntry], enabled: bool) -> None:
        EntityDescriptionHelper.set_map_entity_registry_enabled_default(entries, enabled)

    @classmethod
    def set_config_enabled_by_default(cls, entry: ConfigEntry) -> None:
        """Set default enabled entities based on the user's options."""
        cls._set_enabled_by_default(cls.ENABLED_BY_DEFAULT_INVERTER_DATA, True)
        cls._set_enabled_by_default(cls.ENABLED_BY_DEFAULT_CLASSIC, True)
        cls._set_enabled_by_default(cls.ENABLED_BY_DEFAULT_CLASSIC_NON_REGISTERS, True)

        enable_tou = entry.options.get(CONF_OPTION_READ_TIME_OF_USE_REGISTERS, False)
        cls._set_enabled_by_default(cls.TIME_OF_USE_REGISTER_COLLECTION, enable_tou)

    @classmethod
    def set_map_enabled_by_default(cls, base_map: BaseMap) -> None:
        """Set all entries in a map as enabled by default."""
        EntityDescriptionHelper.set_map_entity_registry_enabled_default(base_map, True)

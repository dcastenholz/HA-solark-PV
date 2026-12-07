"""Helpers for setting default enabled SolArk sensors."""

from ..entry_map.base_entry import BaseEntry
from ..entry_map.register_collection import RegisterCollection
from ..entry_map.register_range import RegisterRange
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

    TIME_OF_USE_SENSORS: list[BaseEntry] = [
        SolArkSensorMap.TIMEOFUSE_ENABLED,
        SolArkSensorMap.TIMEOFUSE_ENABLED_MONDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_TUESDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_WEDNESDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_THURSDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_FRIDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_SATURDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_SUNDAY,
    ]

    TIME_OF_USE_REGISTER_COLLECTION = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.TIMEOFUSE_1_TIME, SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL),  # R250 - R279
        ]
    )

    TIME_OF_USE_ALL_SENSORS: list[BaseEntry] = TIME_OF_USE_SENSORS + TIME_OF_USE_REGISTER_COLLECTION.as_list

    # These ranges are set up to read up to 125 registers per read which is the SolArk modbus max.
    # They may be further broken down into smaller ranges if the user sets a lower 'max registers per read' option.
    READ_REALTIME_REGISTER_COLLECTION = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.INFO_MPPT_PHASE_COUNTS_RAW, SolArkRegisterMap.SYSTEM_TIME_MS_RAW),  # R18 - R24
            RegisterRange(SolArkRegisterMap.DAILYINV_E, SolArkRegisterMap.PV3_C),  # R60 - R114
            # RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.GEN_FREQ),  # R150 - R196
            # RegisterRange(SolArkRegisterMap.BATT_MEASURE_MODE_RAW),  # R213
            # RegisterRange(SolArkRegisterMap.BATT_CHARGE_CURRENT_LIMIT),  # R230
            RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.BATT_CHARGE_CURRENT_LIMIT),  # R150 - R230
            RegisterRange(SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW),  # R248
            # TIME_OF_USE_REGISTER_RANGE,  # R250 - R279
            RegisterRange(SolArkRegisterMap.BMS_CHARGING_VOLTAGE, SolArkRegisterMap.BMS_TEMP),  # R312 - R319
        ]
    )

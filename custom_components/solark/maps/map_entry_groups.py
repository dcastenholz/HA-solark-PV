"""Helpers for setting default enabled SolArk sensors."""

from ..map.entry.map_entry import MapEntry
from ..map.register_collection import RegisterCollection
from ..map.register_range import RegisterRange
from .solark_metrics_map import SolArkMetricsMap
from .solark_register_map import SolArkRegisterMap
from .solark_sensor_map import SolArkSensorMap


class MapEntryGroups:
    """Collections of predefined map entries."""

    ENABLED_BY_DEFAULT_INVERTER_DATA: RegisterCollection = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.SN, SolArkRegisterMap.INFO_RATED_POWER),  # R3 - R16
        ]
    )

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

    ENABLED_BY_DEFAULT_CLASSIC_NON_REGISTERS: list[MapEntry] = [
        SolArkMetricsMap.UPDATE_SUCCESSFUL_COUNT,
        SolArkSensorMap.FAULTMSG,
    ]

    ENABLED_BY_DEFAULT_NEW = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.BATT_GEN_CHARGE_START_V, SolArkRegisterMap.BATT_GRID_CHARGE_ENABLED),  # R225 - R232
        ]
    )

    METRICS_SENSORS: list[MapEntry] = [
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

    # TODO - Consider moving to TimeOfUse classes
    TIME_OF_USE_SENSORS: list[MapEntry] = [
        SolArkSensorMap.TIMEOFUSE_ENABLED,
        SolArkSensorMap.TIMEOFUSE_ENABLED_MONDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_TUESDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_WEDNESDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_THURSDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_FRIDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_SATURDAY,
        SolArkSensorMap.TIMEOFUSE_ENABLED_SUNDAY,
    ]

    # TODO - Consider moving to TimeOfUse classes
    TIME_OF_USE_REGISTER_COLLECTION = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.TIMEOFUSE_1_TIME, SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL),  # R250 - R279
        ]
    )

    # TODO - Consider moving to TimeOfUse classes
    TIME_OF_USE_ALL_SENSORS: list[MapEntry] = TIME_OF_USE_SENSORS + TIME_OF_USE_REGISTER_COLLECTION.as_list

    # These ranges are set up to read up to 125 registers per read which is the Modbus max.
    # They may be further broken down into smaller ranges if the user sets a lower 'max registers per read' option.
    READ_REALTIME_REGISTER_COLLECTION = RegisterCollection(
        ranges=[
            RegisterRange(SolArkRegisterMap.INFO_MPPT_PHASE_COUNTS_RAW, SolArkRegisterMap.SYSTEM_TIME_MS_RAW),  # R18 - R24
            RegisterRange(SolArkRegisterMap.DAILYINV_E, SolArkRegisterMap.PV3_C),  # R60 - R114
            # RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.GEN_FREQ),  # R150 - R196
            # RegisterRange(SolArkRegisterMap.BATT_MEASURE_MODE_RAW),  # R213
            # RegisterRange(SolArkRegisterMap.BATT_CHARGE_CURRENT_LIMIT),  # R230
            RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.BATT_GRID_CHARGE_ENABLED),  # R150 - R232
            RegisterRange(SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW),  # R248
            # TIME_OF_USE_REGISTER_RANGE,  # R250 - R279
            RegisterRange(SolArkRegisterMap.BMS_CHARGING_VOLTAGE, SolArkRegisterMap.BMS_TEMP),  # R312 - R319
        ]
    )

"""Helpers for setting default enabled SolArk sensors."""

from homeassistant.config_entries import ConfigEntry

from ..config.config_schema import CONF_OPTION_READ_TIME_OF_USE_REGISTERS
from ..entry_map.base_entry import BaseEntry
from ..entry_map.base_map import BaseMap
from ..entry_map.register_range import RegisterRange
from ..helpers.entity_description_helper import EntityDescriptionHelper
from ..maps.solark_metrics_map import SolArkMetricsMap
from ..maps.solark_register_map import SolArkRegisterMap
from ..maps.solark_sensor_map import SolArkSensorMap


class BaseEntryList(list[BaseEntry]):
    """Collections of predefined map entries."""

    ENABLED_BY_DEFAULT_CLASSIC: list[BaseEntry] = [
        SolArkRegisterMap.DAILYINV_E,
        SolArkRegisterMap.TOTALGRID_E,
        SolArkRegisterMap.DAILYBATT_C_E,
        SolArkRegisterMap.DAILYBATT_D_E,
        SolArkRegisterMap.DAILYGRIDBUY_E,
        SolArkRegisterMap.DAILYGRIDSELL_E,
        SolArkRegisterMap.GRIDFREQ,
        SolArkRegisterMap.DAILYLOAD_E,
        SolArkRegisterMap.TOTALLOAD_E,
        SolArkRegisterMap.TOTALINV_E,
        SolArkRegisterMap.DAILYPV_E,
        SolArkRegisterMap.INVL1L2_V,
        SolArkRegisterMap.GEN_P,
        SolArkRegisterMap.GRID_P,
        SolArkRegisterMap.INVL1_P,
        SolArkRegisterMap.INVL2_P,
        SolArkRegisterMap.INV_P,
        SolArkRegisterMap.LOAD_P,
        SolArkRegisterMap.BATT_V,
        SolArkRegisterMap.PV1_P,
        SolArkRegisterMap.PV2_P,
        SolArkRegisterMap.PV3_P,
        SolArkRegisterMap.BATT_P,
        SolArkRegisterMap.BATT_C,
        SolArkSensorMap.FAULTMSG,
        SolArkMetricsMap.UPDATE_SUCCESSFUL_COUNT,
    ]

    # TODO - Get rid of old TOU unused lists.
    _TOU_REGISTER_TYPES = ("TIME", "POWER", "VOLTAGE", "SOC", "CHARGE_SELL")
    _TOU_DAYS = (
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
        "SUNDAY",
    )

    # TODO - Make this an explicit list of entries.
    ENABLED_BY_DEFAULT_TOU: list[BaseEntry] = [
        SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW,
        *[getattr(SolArkRegisterMap, f"TIMEOFUSE_{slot}_{kind}") for kind in _TOU_REGISTER_TYPES for slot in range(1, 7)],
        SolArkSensorMap.TIMEOFUSE_ENABLED,
        *[getattr(SolArkSensorMap, f"TIMEOFUSE_ENABLED_{day}") for day in _TOU_DAYS],
    ]

    TIME_OF_USE_REGISTER_RANGE = RegisterRange(
        start=SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW,
        finish=SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL,
    )

    READ_REALTIME_REGISTER_RANGES: tuple[RegisterRange, ...] = (
        RegisterRange(SolArkRegisterMap.INFO_MPPT_PHASE_COUNTS_RAW, SolArkRegisterMap.SYSTEM_TIME_MS_RAW),
        RegisterRange(SolArkRegisterMap.DAILYINV_E, SolArkRegisterMap.ACHSTempC),
        RegisterRange(SolArkRegisterMap.TOTALINV_E, SolArkRegisterMap.PV3_C),
        RegisterRange(SolArkRegisterMap.GRIDL1N_V, SolArkRegisterMap.GEN_FREQ),
        RegisterRange.single(SolArkRegisterMap.BATT_MEASURE_MODE_RAW),
        RegisterRange.single(SolArkRegisterMap.BATT_CHARGE_CURRENT_LIMIT),
        RegisterRange(SolArkRegisterMap.TIMEOFUSE_ENABLED_RAW, SolArkRegisterMap.TIMEOFUSE_6_CHARGE_SELL),
        RegisterRange(SolArkRegisterMap.BMS_CHARGING_VOLTAGE, SolArkRegisterMap.BMS_TEMP),
    )

    @staticmethod
    def _set_enabled_by_default(entries: list[BaseEntry], enabled: bool) -> None:
        EntityDescriptionHelper.set_map_entity_registry_enabled_default(entries, enabled)

    @classmethod
    def set_config_enabled_by_default(cls, entry: ConfigEntry) -> None:
        """Set default enabled entities based on the user's options."""
        cls._set_enabled_by_default(cls.ENABLED_BY_DEFAULT_CLASSIC, True)
        enable_tou = entry.options.get(CONF_OPTION_READ_TIME_OF_USE_REGISTERS, False)
        cls._set_enabled_by_default(cls.ENABLED_BY_DEFAULT_TOU, enable_tou)

    @classmethod
    def set_map_enabled_by_default(cls, base_map: BaseMap) -> None:
        """Set all entries in a map as enabled by default."""
        EntityDescriptionHelper.set_map_entity_registry_enabled_default(base_map, True)

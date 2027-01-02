"""Runtime data container for SolArk."""

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, TypeVar, cast

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription

from .config.config_data import ConfigData
from .config.config_schema import CONF_OPTION_ENABLE_REGISTER_WRITES, CONF_OPTION_MAX_REGISTERS_PER_READ
from .const import ATTR_MANUFACTURER, DOMAIN, MODBUS_MAX_READ_REGISTER_COUNT
from .coordinator.coordinator_data import CoordinatorData
from .coordinator.coordinator_metrics import CoordinatorMetrics
from .coordinator.coordinator_metrics_storage import MetricsStorage
from .helpers.entity_registry_helper import EntityRegistryHelper
from .map.entry.map_entry import MapEntry
from .map.entry.map_entry_data_type import SensorValueType
from .map.entry.register_map_entry import RegisterMapEntry
from .map.map import Map
from .map.metrics_map_values import MetricsMapValues
from .map.register_map_values import RegisterMapValues
from .map.sensor_map_values import SensorMapValues
from .maps.solark_metrics_map import SolArkMetricsMap
from .maps.solark_register_map import SolArkRegisterMap
from .maps.solark_sensor_map import SolArkSensorMap
from .modbus.modbus_client import SolArkModbusClient
from .modbus.modbus_config import ModbusConfig

if TYPE_CHECKING:
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .coordinator.coordinator import SolArkCoordinator


TFilter = TypeVar("TFilter", bound=EntityDescription)


@dataclass
class SolArkData:
    """Runtime data container for a SolArk config entry."""

    hass: HomeAssistant
    config_entry: ConfigEntry
    config_data: ConfigData
    modbus_config: ModbusConfig
    modbus_client: SolArkModbusClient
    device_info: DeviceInfo
    coordinator_metrics: CoordinatorMetrics
    metrics_storage: MetricsStorage

    register_map: SolArkRegisterMap
    calculated_sensor_map: SolArkSensorMap
    metrics_map: SolArkMetricsMap

    register_values: RegisterMapValues
    calculated_sensor_values: SensorMapValues
    metrics_values: MetricsMapValues

    entry_maps: list[Map]

    entity_registry_helper: EntityRegistryHelper

    previous_data_updated: CoordinatorData
    last_data_updated: CoordinatorData

    _coordinator: SolArkCoordinator | None = None
    sensor_add_entities: AddConfigEntryEntitiesCallback | None = None

    serial_number: str = ""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize runtime data for a config entry."""
        self.hass = hass
        self.config_entry = entry
        self.config_entry.runtime_data = self

        self.sensor_add_entities = None

        # ---- config / maps ----
        self.config_data = ConfigData.from_storage_data(self.config_entry)

        self.entity_registry_helper = EntityRegistryHelper(self)

        self.register_values = RegisterMapValues()
        self.calculated_sensor_values = SensorMapValues()
        self.metrics_values = MetricsMapValues()

        # TODO - pass in the self reference and get the values map reference in the class init from the self ref.
        self.register_map = SolArkRegisterMap(self, self.register_values)
        self.calculated_sensor_map = SolArkSensorMap(
            self,
            self.calculated_sensor_values,
        )
        self.metrics_map = SolArkMetricsMap(self, self.metrics_values)

        self.entry_maps = [
            self.register_map,
            self.calculated_sensor_map,
            self.metrics_map,
        ]

        # ---- modbus ----
        self.modbus_config = ModbusConfig(self.config_data)
        self.modbus_client = SolArkModbusClient(
            self.modbus_config,
            self.register_map,
            entry.options.get(
                CONF_OPTION_MAX_REGISTERS_PER_READ,
                MODBUS_MAX_READ_REGISTER_COUNT,
            ),
            entry.options.get(CONF_OPTION_ENABLE_REGISTER_WRITES, False),
        )

        # ---- metrics (must exist before storage restore) ----
        self.coordinator_metrics = CoordinatorMetrics()
        self.metrics_storage = MetricsStorage(self)

        # ---- device ----
        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, self.name)},
            name=self.name,
            manufacturer=ATTR_MANUFACTURER,
        )

        # ---- data cache ----
        now = datetime.now()
        self.previous_data_updated = CoordinatorData({}, now)
        self.last_data_updated = CoordinatorData({}, now)

    # ----------------------------------
    # properties
    # ----------------------------------
    @property
    def name(self) -> str:
        """Return the configured instance name."""
        return self.config_entry.data[CONF_NAME]

    @property
    def coordinator(self) -> SolArkCoordinator:
        """Return the initialized data update coordinator."""
        if self._coordinator is None:
            raise RuntimeError("Coordinator not initialized")
        return self._coordinator

    @coordinator.setter
    def coordinator(self, value: SolArkCoordinator) -> None:
        """Set the data update coordinator."""
        self._coordinator = value

    def get_register_value[T: SensorValueType](
        self,
        entry: RegisterMapEntry[T],
    ) -> T | None:
        """Return the value stored for a register entry."""
        return self.register_values.get(entry)

    def set_register_value[T: SensorValueType](
        self,
        entry: RegisterMapEntry[T],
        value: T,
    ) -> None:
        """Store the value for a register entry."""
        self.register_values.set(entry, value)

    def get_map_value[
        TEntityDescription: EntityDescription,
        TValue: SensorValueType,
    ](
        self,
        entry: MapEntry[TEntityDescription, TValue],
    ) -> TValue | None:
        """Return a value from the appropriate map's value storage."""
        for entry_map in self.entry_maps:
            if type(entry_map) is entry.owner:
                return cast(TValue | None, entry_map.values.get(entry))

        raise ValueError(f"No map found for entry: {entry}")

    def set_map_value[
        TEntityDescription: EntityDescription,
        TValue: SensorValueType,
    ](
        self,
        entry: MapEntry[TEntityDescription, TValue],
        value: TValue | None,
    ) -> None:
        """Store a value in the appropriate map's value storage."""
        for entry_map in self.entry_maps:
            if type(entry_map) is entry.owner:
                entry_map.values.set(entry, value)
                return

        raise ValueError(f"No map found for entry: {entry}")

    # ----------------------------------
    # entity helpers
    # ----------------------------------
    def descriptions_of_type(self, entry_type: type[TFilter]) -> list[TFilter]:
        """Return entity descriptions of the requested type from all maps."""
        result: list[TFilter] = []
        for entry_map in self.entry_maps:
            result.extend(entry_map.descriptions_of_type(entry_type))
        return result

    # ----------------------------------
    # metrics persistence
    # ----------------------------------
    async def load_metrics(self) -> None:
        """Load metrics into runtime object."""
        await self.metrics_storage.async_restore_into_runtime()

    async def store_metrics(self) -> None:
        """Persist metrics safely."""
        await self.metrics_storage.async_persist_runtime()

    # ----------------------------------
    # lifecycle
    # ----------------------------------
    async def on_load_entry(self) -> None:
        """Startup."""
        # Load saved coordinator metrics
        await self.load_metrics()

    async def on_unload_entry(self) -> None:
        """Clean shutdown."""
        if self._coordinator:
            await self._coordinator.async_stop()
            self._coordinator = None

    # ----------------------------------
    # data cache
    # ----------------------------------
    def cache_updated_data(self) -> None:
        """Cache the latest successful register and calculated sensor data."""
        self.previous_data_updated = self.last_data_updated

        data = self.register_map.data | self.calculated_sensor_map.data

        self.last_data_updated = CoordinatorData(
            data=data,
            timestamp=datetime.now(),
        )

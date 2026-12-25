"""Data update coordinator for SolArk."""

import asyncio
from datetime import timedelta
import logging
from typing import Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from ..config.config_schema import CONF_OPTION_ENABLE_REGISTER_WRITES, CONF_OPTION_READ_TIME_OF_USE_REGISTERS
from ..data import SolArkData
from ..helpers.entity_registry_helper import EntityRegistryHelper
from ..map.entry.map_entry_data_type import SensorValue
from ..map.entry.register_values import RegisterValues
from ..maps.map_entry_groups import MapEntryGroups
from ..modbus.modbus_client import SolArkModbusClient
from .coordinator_data import CoordinatorData
from .coordinator_map_processor import CoordinatorMapProcessor
from .coordinator_metrics import CoordinatorMetrics

_LOGGER = logging.getLogger(__name__)


class RegisterWriteError(Exception):
    """Exception raised when a register write cannot be performed."""

    def __init__(self, address: int, reason: str) -> None:
        """Initialize the register write exception.

        Args:
            address: Starting register address associated with the failure.
            reason: Explanation of why the register write was rejected.
        """
        self.address = address
        self.reason = reason
        super().__init__(str(self))

    def __str__(self) -> str:
        """Message for the register write failure."""
        return f"Register write rejected at address {self.address}: {self.reason}"


class SolArkCoordinator(DataUpdateCoordinator[dict]):
    """Update the register map values read from the inverter and return a data dictionary.

    Class is responsible for reading the data from the inverter and returning it as a dictionary.
    The class maintains the last successful reading and timestamp, and if a read fails,
    it will return the last known values if they are not too old, otherwise it will return an error message.

    Philosopy here is to perform a series of modbus reads, setting a single error flag for the whole dataset
    on the failure of any read.
    read, check for a successful read of all data, and return the last complete data.
    If the read was not successful, then return the last known values if they are not too old,
    otherwise return an error message.
    """

    _data_read_error: bool = False
    _runtime_data: SolArkData
    _coordinator_metrics: CoordinatorMetrics

    def __init__(self, runtime_data: SolArkData):
        """Initialize the SolArk data update coordinator."""
        # Register the coordinator with the runtime_data
        self._runtime_data = runtime_data
        self._runtime_data.coordinator = self
        self._modbus_lock = asyncio.Lock()

        self.coordinator_metrics = self._runtime_data.coordinator_metrics
        self.coordinator_metrics.on_startup()

        super().__init__(
            runtime_data.hass,
            _LOGGER,
            name=self._runtime_data.name,
            update_interval=timedelta(seconds=runtime_data.config_data.scan_interval),
        )

        _LOGGER.debug(
            "Scan interval set to %s seconds, Max stale data age set to %s seconds.",
            runtime_data.config_data.scan_interval,
            runtime_data.config_data.max_stale_data_age_seconds,
        )

        # We want to attempt to read the inverter information registers until we have read them successfully a single time.
        self.has_inverter_data = False

    async def _async_update_data(self) -> dict[str, Any]:
        """Read the data from the inverter and return it as a dictionary."""

        _LOGGER.debug(
            "Scheduled coordinator update starting. Active listeners: %d",
            len(self._listeners),
        )

        self.coordinator_metrics.on_data_updating()
        return_data: dict[str, Any]

        map_processor = CoordinatorMapProcessor(self._runtime_data)

        # Perform the required modbus data reads
        pipeline_ok: bool = await self._async_read_registers()

        if pipeline_ok:
            try:
                pipeline_ok = await self.hass.async_add_executor_job(map_processor.post_process)
            except Exception:
                pipeline_ok = False
                _LOGGER.exception("Unexpected error post-processing register data.")

        self.coordinator_metrics.on_data_update_result(pipeline_ok)

        # Return the current data if valid, otherwise return cached previously read data.
        if pipeline_ok:
            # Save the new data for use if there is a future failure
            self._runtime_data.cache_updated_data()

            # Return the current data
            return_data = self._runtime_data.register_map.data | self._runtime_data.calculated_sensor_map.data
            self.coordinator_metrics.on_return_realtime_data()
        else:
            return_data = self._try_get_cached_data()

        # Set the sensor_values for all the metrics sensors
        try:
            await self.hass.async_add_executor_job(map_processor.post_process_metrics_maps)
        except Exception:
            _LOGGER.exception("Unexpected error post-processing metrics data.")

        # Return a dictionary including the inverter data and the metrics data
        return return_data | self._runtime_data.metrics_map.data

    async def _async_read_registers(self) -> bool:
        async with self._modbus_lock:
            return await self._async_read_registers_unlocked()

    async def _async_read_registers_unlocked(self) -> bool:
        """Read the static inverter data from the inverter and store the results in the register map."""

        modbus_client: SolArkModbusClient = self._runtime_data.modbus_client

        # Initialize the register map prior to attempting read
        self._runtime_data.register_map.init()

        # ----------------------------------
        # Modbus data read starting
        # ----------------------------------
        self.coordinator_metrics.on_data_reading()
        pipeline_ok: bool = True

        # TODO - Fix this logic. enabled_register_entries does not currently filter anything out.
        enabled_entries = EntityRegistryHelper.enabled_register_entries(self._runtime_data.hass, self._runtime_data.config_entry)

        if not self.has_inverter_data:  # Inverter serial number is only fetched once
            try:
                # TODO - Move this to a static data list and read once and save values.
                # TODO - revisit the success and has_inverter_data logic.
                pipeline_ok = await self.hass.async_add_executor_job(
                    modbus_client.read_register_collection, MapEntryGroups.ENABLED_BY_DEFAULT_INVERTER_DATA, enabled_entries
                )
                if pipeline_ok:
                    self.has_inverter_data = True

            except Exception:
                pipeline_ok = False
                _LOGGER.exception("Unexpected error reading inverter data.")

        if pipeline_ok:
            try:
                # Read realtime data
                pipeline_ok = await self.hass.async_add_executor_job(
                    modbus_client.read_register_collection, MapEntryGroups.READ_REALTIME_REGISTER_COLLECTION, enabled_entries
                )

            except Exception:
                pipeline_ok = False
                _LOGGER.exception("Unexpected error reading realtime data.")

        if pipeline_ok:
            try:
                if self._runtime_data.config_entry.options.get(CONF_OPTION_READ_TIME_OF_USE_REGISTERS, False):
                    # TODO - Combine this with the other reads of BaseEntryList.TIME_OF_USE_REGISTER_COLLECTION
                    # Read time of use data
                    pipeline_ok = await self.hass.async_add_executor_job(
                        modbus_client.read_register_collection, MapEntryGroups.TIME_OF_USE_REGISTER_COLLECTION, enabled_entries
                    )

                else:
                    pipeline_ok = True

            except Exception:
                pipeline_ok = False
                _LOGGER.exception("Unexpected error reading realtime data.")

        self.coordinator_metrics.on_data_read_result(pipeline_ok)
        # ----------------------------------
        # Modbus data read completed
        # ----------------------------------
        return pipeline_ok

    async def async_write_registers(self, register_values: list[RegisterValues]) -> bool:
        """Write register values to the inverter using contiguous register ranges."""

        if not self.register_writes_option_enabled:
            raise RuntimeError("Register write rejected because register writes are disabled in integration options.")

        if not register_values:
            raise ValueError("No register values were provided for writing.")

        # Flatten the register values into individual address/value pairs.
        values_by_address: dict[int, int] = {}

        for register_value in register_values:
            if not register_value.values:
                raise ValueError(f"No values provided for register entry at address {register_value.entry.address}.")

            for offset, value in enumerate(register_value.values):
                address = register_value.entry.address + offset

                if address in values_by_address:
                    raise ValueError(f"Register address {address} was provided more than once.")

                values_by_address[address] = value

        # Group the values into the minimum number of contiguous register ranges.
        sorted_registers = sorted(values_by_address.items())

        register_ranges: list[tuple[int, list[int]]] = []
        range_address: int | None = None
        range_values: list[int] = []
        previous_address: int | None = None

        for address, value in sorted_registers:
            if previous_address is None or address != previous_address + 1:
                if range_address is not None:
                    register_ranges.append((range_address, range_values))

                range_address = address
                range_values = []

            range_values.append(value)
            previous_address = address

        if range_address is not None:
            register_ranges.append((range_address, range_values))

        # Validate every contiguous range before writing anything.
        for address, values in register_ranges:
            self._ensure_register_write_allowed(address, values)

        modbus_client: SolArkModbusClient = self._runtime_data.modbus_client

        try:
            async with self._modbus_lock:
                for address, values in register_ranges:
                    _LOGGER.debug(
                        "Writing to registers starting at %d: %s",
                        address,
                        values,
                    )

                    result = await self.hass.async_add_executor_job(
                        modbus_client.write_registers,
                        address,
                        values,
                    )

                    if result.is_error:
                        _LOGGER.error(
                            "Failed to write registers starting at %d: %s",
                            address,
                            result,
                        )
                        return False

                # Read the data back from the inverter so the UI reflects fresh values.
                pipeline_ok = await self._async_read_registers_unlocked()
                if not pipeline_ok:
                    _LOGGER.error("Registers were written, but fresh readback failed")
                    return False

                map_processor = CoordinatorMapProcessor(self._runtime_data)
                await self.hass.async_add_executor_job(map_processor.post_process)
                self._runtime_data.cache_updated_data()
                await self.hass.async_add_executor_job(map_processor.post_process_metrics_maps)

                # Publish the freshly read data without using the cached-data fallback.
                return_data = (
                    self._runtime_data.register_map.data
                    | self._runtime_data.calculated_sensor_map.data
                    | self._runtime_data.metrics_map.data
                )
                self.coordinator_metrics.on_data_update_result(True)
                self.coordinator_metrics.on_return_realtime_data()
                self.async_set_updated_data(return_data)
                return True

        except Exception:
            _LOGGER.exception("Unexpected error writing or reading back registers")
            return False

    def _publish_partial_update(self, updates: dict[str, SensorValue]) -> None:
        """Publish partial updates and keep cached data synchronized."""

        # Update the current coordinator data.
        current = dict(self.data or {})
        current.update(updates)

        # Update the latest cached data, preserving its timestamp.
        cached = self._runtime_data.last_data_updated
        cached_values = dict(cached.data)
        cached_values.update(updates)

        self._runtime_data.last_data_updated = CoordinatorData(
            data=cached_values,
            timestamp=cached.timestamp,
        )

        # Publish the updated coordinator data.
        _LOGGER.debug("Publishing Time of Use update to coordinator listeners")
        self.async_set_updated_data(current)

    def _try_get_cached_data(self) -> dict[str, SensorValue]:
        """Use last successful data if it's not too old.

        Logs warnings or errors as needed.
        """

        cached_data: CoordinatorData = self._runtime_data.last_data_updated

        # Error: attempt to fallback to recent cached data
        if cached_data is None:
            # There is no cached data yet, so return
            _LOGGER.error("Returning no data. No successful data update since integration was started.")
            # Record the return of no data
            self.coordinator_metrics.on_return_no_cached_data()
            return {"faultmsg": "Cannot communicate with inverter"}

        # We have cached data, now test to see if the user config says it is too stale
        if cached_data.age.seconds >= self._runtime_data.config_data.max_stale_data_age_seconds:
            # Data is too stale, so log error
            _LOGGER.warning(
                "Returning no data. No recent cached data available. Last successful update: %s.",
                cached_data.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            )
            # Record the return of no recent cached data
            self.coordinator_metrics.on_return_no_recent_cached_data()
            return {"faultmsg": "Lost communication with inverter"}

        # We have recent cached data, so use it!
        _LOGGER.warning(
            "Returning recent cached data (%.1f seconds old) due to communication error.",
            cached_data.age.seconds,
        )
        self.coordinator_metrics.on_return_recent_cached_data()
        return cached_data.data

    async def async_stop(self, *_):
        """Stop coordinator updates and close the client."""
        try:
            async with self._modbus_lock:
                await self.hass.async_add_executor_job(self._runtime_data.modbus_client.close)
        # TODO - log the full exception here to try to catch the reason for the spurious failures.
        except Exception:
            _LOGGER.exception("Error stopping coordinator.")

        self.coordinator_metrics.on_shutdown()

    # TODO - Combine this with the other reads of MapEntryGroups.TIME_OF_USE_REGISTER_COLLECTION
    async def async_refresh_time_of_use_registers(self) -> bool:
        """Refresh only the Time of Use registers and their calculated sensors."""
        async with self._modbus_lock:
            register_map = self._runtime_data.register_map
            modbus_client = self._runtime_data.modbus_client

            # TODO - Fix this logic. enabled_register_entries does not currently filter anything out.
            enabled_entries = EntityRegistryHelper.enabled_register_entries(self._runtime_data.hass, self._runtime_data.config_entry)

            # Read and decode only the Time of Use register range.
            success = await self.hass.async_add_executor_job(
                modbus_client.read_register_collection, MapEntryGroups.TIME_OF_USE_REGISTER_COLLECTION, enabled_entries
            )

            if not success:
                _LOGGER.error("Failed to refresh Time of Use registers")
                return False

            # Recalculate derived sensor values.
            map_processor = CoordinatorMapProcessor(self._runtime_data)
            await self.hass.async_add_executor_job(map_processor.post_process)

            # Collect only the Time of Use entities.
            time_of_use_keys = {entry.key for entry in MapEntryGroups.TIME_OF_USE_REGISTER_COLLECTION}

            updates = {
                key: value
                for data in (register_map.data, self._runtime_data.calculated_sensor_map.data)
                for key, value in data.items()
                if key in time_of_use_keys
            }

            # Publish the partial update, preserving all other coordinator data.
            self._publish_partial_update(updates)

            _LOGGER.debug("Refreshed %d Time of Use entities", len(updates))
            return True

    @property
    def register_writes_option_enabled(self) -> bool:
        """Return whether register writes are enabled in the integration options."""
        return self._runtime_data.config_entry.options.get(CONF_OPTION_ENABLE_REGISTER_WRITES, False)

    def _ensure_register_write_allowed(self, address: int, values: list[int]) -> None:
        """Ensure that all register entries covered by a write are writable.

        Verify that the requested register range is completely covered by
        contiguous register map entries and that every entry is writable.

        Register entries may span multiple Modbus registers. Each entry must be
        included in its entirety; writes cannot start or end partway through a
        multi-register entry.

        Raises:
            ValueError: If the values list is empty, an entry has an invalid
                length, or the requested range contains unmapped registers.
            PermissionError: If any register entry is not writable.
        """

        # Reject writes that contain no register values.
        if not values:
            raise ValueError("Cannot write an empty register range.")

        # Calculate the exclusive end address of the requested write.
        end_address = address + len(values)

        # Track the next address that must be covered by a register map entry.
        next_address = address

        # Retrieve entries completely contained within the requested address range.
        for entry in self._runtime_data.register_map.entries_register_read_at_address_range(
            address,
            len(values),
        ):
            # Reject gaps, unmapped addresses, or writes that do not start at an entry boundary.
            if entry.address != next_address:
                raise RegisterWriteError(
                    entry.address, f"Register write rejected. No complete register entry covers address {next_address}."
                )

            # Reject entries that are not explicitly marked as writable.
            if not entry.writable:
                raise RegisterWriteError(entry.address, f"Register write rejected. Register entry '{entry.key}' is not writable.")

            # Reject entries that cannot represent a valid register range.
            if entry.register_length <= 0:
                raise RegisterWriteError(
                    entry.address,
                    f"Register write rejected. Register entry '{entry.key}' has invalid register length {entry.register_length}.",
                )

            # Advance by the full entry length to account for multi-register entries.
            next_address += entry.register_length

        # Reject incomplete coverage, including writes that end partway through
        # a multi-register entry.
        if next_address != end_address:
            raise ValueError(
                f"Register write rejected. Register entries do not completely cover address range {address}-{end_address - 1}."
            )

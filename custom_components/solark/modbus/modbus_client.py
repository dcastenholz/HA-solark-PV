"""Update the register map with the latest values read from the inverter and return a combined dictionary of all data.

Class is responsible for reading the data from the inverter and returning it as a dictionary.
The class maintains the last successful reading and timestamp, and if a read fails,
it will return the last known values if they are not too old, otherwise it will return an error message.

Philosopy here is  to perform a series of modbus reads, setting a single error flag for the whole dataset
on the failure of any read.
read, check for a successful read of all data, and return the last complete data.
If the read was not successful, then return the last known values if they are not too old, otherwise return an error message.
"""

from collections.abc import Iterator
import logging
import threading

from pymodbus.exceptions import ConnectionException, ModbusException, ModbusIOException

from .._entity_description.register_value_types import DataType
from ..config.config_connection_type import ConnectionType
from ..const import MODBUS_MAX_READ_REGISTER_COUNT
from ..map.entry.base_register_map_entry import BaseRegisterMapEntry
from ..map.entry.binary_sensor_entry import RegisterBoolEntry
from ..map.entry.register_entry import RegisterNumericEntry, StringEntry
from ..map.register_collection import RegisterCollection
from ..map.register_range import RegisterRange
from ..maps.solark_register_map import SolArkRegisterMap
from .binary_payload_decoder import BinaryPayloadDecoder
from .modbus_config import ModbusConfig
from .pymodbus_wrapper import ModbusClientWrapper, ModbusResponse, ModbusResponseError

_LOGGER = logging.getLogger(__name__)


class ModbusDecodeError(RuntimeError):
    """Raised when Modbus register decoding fails."""


class SolArkModbusClient:
    """Thread-safe wrapper for reading inverter data from Modbus using register dictionary."""

    def __init__(self, config: ModbusConfig, register_map: SolArkRegisterMap, max_registers_per_read: int) -> None:
        """Initialize the Modbus hub."""
        if config.connection_type == ConnectionType.TCP:
            self._client = ModbusClientWrapper(host=config.host, port=config.port)
        elif config.connection_type == ConnectionType.RTU:
            self._client = ModbusClientWrapper(serial_port=config.serial_port, baudrate=9600)

        self.device_id = config.device_id
        self._lock = threading.RLock()
        self._register_map = register_map
        self.max_registers_per_read = max_registers_per_read
        self._connected = False
        self._stopped = False

    # ---- Connection handling ----
    def _ensure_connected(self) -> None:
        """Ensure the Modbus client is connected.

        PyModbus attempts to handle reconnect in many situations, but not all.
        It is an undocumented feature. A failure in the pymodbus client creation
        used to leave the hub in an unrecoverable state. By explicitly handling it,
        we handle a failure at any point, as well as any reconnection attempt that
        pymodbus does not handle properly.
        """

        if self._client is None:
            raise ConnectionException("Modbus client is not initialized")

        if self._stopped:
            raise ConnectionException("Modbus client is stopped")

        if self._connected:
            return

        if not self._client.connect():
            raise ConnectionException("Modbus connection failed")

        self._connected = True

    # def read_modbus_inverter_data(self) -> bool:
    #     """Read the static inverter data from the inverter and store the results in the register map."""

    #     # TODO - Move this to a static data list and read once and save values.
    #     self._process_register_range(RegisterRange(self._register_map.SN, self._register_map.INFO_RATED_POWER))  # R5 - R16

    #     if self._register_map.is_error():
    #         _LOGGER.error("Reading inverter data failed!")

    #     return not self._register_map.is_error()

    # def read_modbus_realtime_data(self) -> bool:
    #     """Read the real-time data from the inverter and store the results in the register map."""
    #     self._process_register_range(self._register_map.INFO_MPPT_PHASE_COUNTS_RAW, self._register_map.SYSTEM_TIME_MS_RAW)  # R18 - R24

    #     # self._process_register_range(self.register_map.DAILYINV_E, self.register_map.GRIDFREQ)  # R60 - R79
    #     # self._process_register_range(self.register_map.DAILYLOAD_E, self.register_map.ACHSTempC)  # R84 - R91

    #     self._process_register_range(self._register_map.DAILYINV_E, self._register_map.ACHSTempC)  # R60 - R91

    #     # self._process_register_range(self._register_map.TOTALINV_E, self._register_map.DAILYPV_E)  # R96 - R108
    #     # self._process_register_range(self._register_map.PV1_V, self._register_map.PV3_C)  # R109 - R114

    #     self._process_register_range(self._register_map.TOTALINV_E, self._register_map.PV3_C)  # R96 - R114

    #     # self._process_register_range(self._register_map.GRIDL1N_V, self._register_map.GRIDLMTL1_P)  # R150 - R170
    #     # self._process_register_range(self._register_map.GRIDLMTL2_P, self._register_map.PV3_P)  # R171 - R188
    #     # self._process_register_range(self._register_map.BATT_P, self._register_map.GEN_FREQ)  # R190 - R196

    #     # self._process_register_range(self._register_map.GRIDL1N_V, self._register_map.GRID_RLY)  # R150 - R194
    #     # self._process_register_range(self._register_map.GEN_RLY_RAW)  # R195
    #     # self._process_register_range(self._register_map.GEN_FREQ)  # R196

    #     self._process_register_range(self._register_map.GRIDL1N_V, self._register_map.GEN_FREQ)  # R150 - R196

    #     self._process_register_range(self._register_map.BATT_MEASURE_MODE_RAW)  # R213
    #     self._process_register_range(self._register_map.BATT_CHARGE_CURRENT_LIMIT)  # R230

    #     self._process_register_range(self._register_map.TIMEOFUSE_ENABLED_RAW, self._register_map.TIMEOFUSE_6_CHARGE_SELL)  # R248 - R279

    #     self._process_register_range(self._register_map.BMS_CHARGING_VOLTAGE, self._register_map.BMS_TEMP)  # R312 - R319

    #     return not self._register_map.is_error()

    # def read_modbus_realtime_data(self) -> bool:
    #     """Read the real-time data from the inverter and store the results in the register map."""

    #     for register_range in BaseEntryList.READ_REALTIME_REGISTER_COLLECTION.get_read_ranges(self.max_registers_per_read):
    #         self._process_register_range(register_range)

    #         if self._register_map.is_error():
    #             return False

    #     return not self._register_map.is_error()

    # TODO - Remove if unused.
    # def read_register_entry(self, entry: BaseRegisterEntry) -> dict[str, SensorValue]:
    #     """Read one register-map entry and return its processed value."""
    #     self._register_map.init()
    #     self._process_register_range(RegisterRange(entry))

    #     if self._register_map.is_error() or entry.sensor_value is None:
    #         return {}

    #     entry.process_sensor_value(self._register_map.runtime_data)

    #     if entry.sensor_value is None:
    #         return {}

    #     return {entry.key: entry.sensor_value}

    def read_register_collection(self, register_collection: RegisterCollection, enabled_entries: list[BaseRegisterMapEntry]) -> bool:
        """Read the real-time data from the inverter and store the results in the register map."""

        for register_range in register_collection.get_read_ranges(self.max_registers_per_read, enabled_entries):
            self._read_modbus_register_range(register_range)

            if self._register_map.is_error():
                return False

        return not self._register_map.is_error()

    def _read_modbus_register_range(self, register_range: RegisterRange) -> bool:
        """Read and decode a specific range of holding registers."""

        address: int = register_range.start.address
        register_count: int = register_range.register_count

        if register_count < 1 or register_count > MODBUS_MAX_READ_REGISTER_COUNT:
            raise ValueError(f"Register count ({register_count}) must be between 1 and {MODBUS_MAX_READ_REGISTER_COUNT}")

        with self._lock:
            _LOGGER.debug(
                "Reading register range %d-%d (count=%d) from inverter",
                address,
                address + register_count - 1,
                register_count,
            )
            response = self._read_holding_registers(address=address, count=register_count)

            if response.is_error:
                _LOGGER.error(
                    "Reading register range %d-%d failed!",
                    address,
                    address + register_count - 1,
                )
                self._register_map.set_error()
                return False

            decoder = BinaryPayloadDecoder(response.registers)
            entries = self._register_map.entries_register_read_in_range(
                register_range.start,
                register_range.finish,
            )
            self._decode_register_map_entries(decoder, entries)

        return not self._register_map.is_error()

    # def _process_register_range(self, register_range: RegisterRange) -> None:
    #     """Read holding registers in configured-size chunks and decode the range."""

    #     start_register = register_range.start
    #     finish_register = register_range.finish

    #     register_count = finish_register.address + finish_register.register_length - start_register.address

    #     if register_count < MIN_MAX_REGISTERS_PER_READ or register_count > MAX_READ_REGISTER_COUNT:
    #         raise ValueError(f"Register count must be between {MIN_MAX_REGISTERS_PER_READ} and {MAX_READ_REGISTER_COUNT}")

    #     max_registers_per_read = max(MIN_MAX_REGISTERS_PER_READ, min(int(self.max_registers_per_read), MAX_READ_REGISTER_COUNT))
    #     last_address = start_register.address + register_count - 1
    #     registers: list[int] = []

    #     with self._lock:
    #         for address in range(start_register.address, last_address + 1, max_registers_per_read):
    #             count = min(max_registers_per_read, last_address - address + 1)

    #             response = self._read_holding_registers(address=address, count=count)
    #             if response.is_error:
    #                 _LOGGER.error("Processing registers %d-%d failed!", address, address + count - 1)
    #                 self._register_map.set_error()
    #                 return

    #             registers.extend(response.registers)

    #         try:
    #             decoder = BinaryPayloadDecoder(registers)
    #             entries = self._register_map.entries_register_read_in_range(start_register, finish_register)
    #             self._decode_register_map_entries(decoder, entries)
    #         except Exception as exc:
    #             _LOGGER.exception(
    #                 "Unexpected error decoding registers %d-%d: %s",
    #                 start_register.address,
    #                 last_address,
    #                 exc,
    #             )
    #             self._register_map.set_error()

    def _decode_register_map_entries(self, decoder: BinaryPayloadDecoder, entries: Iterator[BaseRegisterMapEntry]) -> None:
        """Decode the Modbus response registers and update the register map entries with the decoded values."""
        next_address: int | None = None
        current_address: int | None = None
        try:
            for entry in entries:
                current_address = entry.address
                # Skip if there is a gap in the registers we want to process.
                if next_address is not None and entry.address != next_address:
                    gap = entry.address - next_address
                    decoder.skip_registers(gap)

                if isinstance(entry, StringEntry):
                    self._decode_register_map_string_entry(decoder, entry)
                    if entry.sensor_value is None:
                        _LOGGER.error("Failed to decode register %s with data type string: value is None", entry.address)
                        self._register_map.set_error()
                elif isinstance(entry, RegisterBoolEntry):
                    self._decode_register_map_bool_entry(decoder, entry)
                    if entry.sensor_value is None:
                        _LOGGER.error("Failed to decode register %s with data type bool: value is None", entry.address)
                        self._register_map.set_error()
                elif isinstance(entry, RegisterNumericEntry):
                    self._decode_register_map_numeric_entry(decoder, entry)
                    if entry.sensor_value is None:
                        _LOGGER.error("Failed to decode register %s with data type %s: value is None", entry.address, entry.data_type)
                        self._register_map.set_error()
                else:
                    raise RuntimeError("Unhandled entry type: %s (entry=%s)" % (type(entry).__name__, entry))

                next_address = entry.address + entry.register_length
        except Exception as exc:
            _LOGGER.exception("Unexpected error decoding register %s: %s", current_address, exc)
            self._register_map.set_error()

    def _decode_register_map_string_entry(self, decoder: BinaryPayloadDecoder, entry: StringEntry) -> None:
        """Decode a single register map entry using the specified decoder, and store the value into the register entry."""

        entry.sensor_value = decoder.decode_string(entry.register_length * 2).decode("ascii")

    def _decode_register_map_bool_entry(self, decoder: BinaryPayloadDecoder, entry: RegisterBoolEntry) -> None:
        """Decode a single register map entry using the specified decoder, and store the value into the register entry."""

        entry.sensor_value = bool(decoder.decode_16bit_uint())

    def _decode_register_map_numeric_entry(self, decoder: BinaryPayloadDecoder, entry: RegisterNumericEntry) -> None:
        """Decode a single register map entry using the specified decoder, and store the value into the register entry."""

        int_value: int
        if entry.data_type == DataType.INT16:
            int_value = decoder.decode_16bit_int()
        elif entry.data_type == DataType.UINT16:
            int_value = decoder.decode_16bit_uint()
        elif entry.data_type == DataType.INT32:
            int_value = decoder.decode_32bit_int()
        elif entry.data_type == DataType.UINT32:
            int_value = decoder.decode_32bit_uint()
        elif entry.data_type == DataType.INT64:
            int_value = decoder.decode_64bit_int()
        elif entry.data_type == DataType.UINT64:
            int_value = decoder.decode_64bit_uint()
        else:
            raise ModbusDecodeError(f"Failed to decode register {entry.address} having data type {entry.data_type})")

        entry.sensor_value = int_value

    def _read_holding_registers(self, address: int, count: int) -> ModbusResponse:
        """Reads a block of holding registers from the inverter via Modbus.

        Catch and handle common exceptions by returning error.
        Should not return NONE, and bubbles up ONLY unexpected exceptions.
        """
        with self._lock:
            try:
                self._ensure_connected()
            except ConnectionException as exc:
                _LOGGER.error("Ensure connected failed: %s", exc)
                return ModbusResponseError(exc)

            assert self._client is not None

            try:
                response: ModbusResponse = self._client.read_holding_registers(address, count=count, device_id=self.device_id)
            except (ModbusIOException, ConnectionException, ModbusException, OSError) as exc:
                # Drop the connection rather than just clear the connected flag: connect() is a no-op while pymodbus still holds a socket.
                self._drop_connection()
                return ModbusResponseError(exc)

            if response.is_error:
                err = response.get_exception_string()
                _LOGGER.error("Failed to read holding registers starting at %d. Modbus error: %s", address, err)

            return response

    def write_registers(self, address: int, values: list[int]) -> ModbusResponse:
        """Writes a block of holding registers to the inverter via Modbus.

        Catch and handle common exceptions by returning error.
        Should not return NONE, and bubbles up ONLY unexpected exceptions.
        """
        with self._lock:
            try:
                self._ensure_connected()
            except ConnectionException as exc:
                _LOGGER.error("Ensure connected failed: %s", exc)
                return ModbusResponseError(exc)

            assert self._client is not None

            try:
                response: ModbusResponse = self._client.write_registers(address, values, device_id=self.device_id)
            except (ModbusIOException, ConnectionException, ModbusException, OSError) as exc:
                # Drop the connection rather than just clear the connected flag: connect() is a no-op while pymodbus still holds a socket.
                self._drop_connection()
                return ModbusResponseError(exc)

            if response.is_error:
                err = response.get_exception_string()
                _LOGGER.error("Failed to write to registers starting at %d. Modbus error: %s.", address, err)

            return response

    def write_register(self, address: int, value: int) -> ModbusResponse:
        """Writes a single register to the inverter via Modbus.

        Catch and handle common exceptions by returning error.
        Should not return NONE, and bubbles up ONLY unexpected exceptions.
        """
        return self.write_registers(address, [value])

    def close(self) -> None:
        """Close the Modbus client connection safely."""
        with self._lock:
            if self._client:
                self._drop_connection()
                self._client = None
            else:
                self._connected = False

    def _drop_connection(self) -> None:
        """Close the underlying client. The caller must hold the lock."""
        try:
            if self._client:
                self._client.close()
        except Exception as e:
            _LOGGER.exception("Error closing modbus client connection: %s", e)
        finally:
            self._connected = False

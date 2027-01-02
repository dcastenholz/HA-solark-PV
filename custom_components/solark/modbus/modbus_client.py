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

from .._dev._dev_options import DEV_WRITING_TO_REGISTERS_ALLOWED
from ..config.config_connection_type import ConnectionType
from ..const import MODBUS_MAX_READ_REGISTER_COUNT
from ..helpers.set_bit_values import SetBitValues
from ..map.entry.map_entry_data_type import DataType
from ..map.entry.register_entry import RegisterNumericEntry, StringEntry
from ..map.entry.register_map_entry import RegisterMapEntry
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

    def __init__(
        self, config: ModbusConfig, register_map: SolArkRegisterMap, max_registers_per_read: int, enable_writing: bool = False
    ) -> None:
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
        self._enable_writing = enable_writing

        # DEBUG ONLY
        if not DEV_WRITING_TO_REGISTERS_ALLOWED and enable_writing:
            self._enable_writing = False

            _LOGGER.error(
                "Modbus register writes are enabled in the config, but disabled in the code. "
                "Set DEV_WRITING_TO_REGISTERS_ALLOWED to True to enable writing."
            )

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

    def read_register_collection(self, register_collection: RegisterCollection, enabled_entries: list[RegisterMapEntry]) -> bool:
        """Read the real-time data from the inverter and store the results in the register map."""

        for register_range in register_collection.get_read_ranges(self.max_registers_per_read, enabled_entries):
            self._read_modbus_register_range(register_range)

            if self._register_map.is_error():
                return False

        return not self._register_map.is_error()

    def _read_modbus_register_range(self, register_range: RegisterRange) -> bool:
        """Read and decode a specific range of holding registers."""

        address: int = register_range.start_address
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

    def _decode_register_map_entries(self, decoder: BinaryPayloadDecoder, entries: Iterator[RegisterMapEntry]) -> None:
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
                    if self._register_map.values.get(entry) is None:
                        _LOGGER.error("Failed to decode register %s with data type string: value is None", entry.address)
                        self._register_map.set_error()
                elif isinstance(entry, RegisterNumericEntry):
                    self._decode_register_map_numeric_entry(decoder, entry)
                    if self._register_map.values.get(entry) is None:
                        _LOGGER.error("Failed to decode register %s with data type %s: value is None", entry.address, entry.data_type)
                        self._register_map.set_error()
                else:
                    _LOGGER.error("Unhandled register map entry type: %s (entry=%s)", type(entry).__name__, entry)
                    self._register_map.set_error()
                    return

                next_address = entry.address + entry.register_length
        except Exception as exc:
            _LOGGER.exception("Unexpected error decoding register %s: %s", current_address, exc)
            self._register_map.set_error()

    def _decode_register_map_string_entry(self, decoder: BinaryPayloadDecoder, entry: StringEntry) -> None:
        """Decode a single register map entry using the specified decoder, and store the value into the register entry."""

        self._register_map.values.set(entry, decoder.decode_string(entry.register_length * 2).decode("ascii"))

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

        self._register_map.values.set(entry, int_value)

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

        if not self._enable_writing:
            return ModbusResponseError(RuntimeError("Register writes are disabled in the Modbus client."))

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

    # TODO - eliminate if not used.
    def write_register_bits(self, address: int, bit_values: SetBitValues) -> ModbusResponse:
        """Read a register, update the specified bits, and write the result."""

        if not self._enable_writing:
            return ModbusResponseError(RuntimeError("Register writes are disabled in the Modbus client."))

        with self._lock:
            response = self._read_holding_registers(address, count=1)

            if response.is_error:
                return response

            if not response.registers:
                return ModbusResponseError(ModbusDecodeError(f"No register value returned for address {address}."))

            current_value = response.registers[0]
            new_value = bit_values.apply(current_value)

            if new_value == current_value:
                _LOGGER.debug("Register %d already contains the requested bit values.", address)
                return response

            _LOGGER.debug(
                "Updating register %d: current=0x%04X, new=0x%04X, mask=0x%04X",
                address,
                current_value,
                new_value,
                bit_values.bitmask,
            )

        return self.write_register(address, new_value)

    # TODO - eliminate if not used.
    def write_register(self, address: int, value: int) -> ModbusResponse:
        """Writes a single register to the inverter via Modbus.

        Catch and handle common exceptions by returning error.
        Should not return NONE, and bubbles up ONLY unexpected exceptions.
        """

        if not self._enable_writing:
            return ModbusResponseError(RuntimeError("Register writes are disabled in the Modbus client."))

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

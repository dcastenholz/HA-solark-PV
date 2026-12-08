"""Configuration schema."""

from typing import TYPE_CHECKING, Final

import probatio

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, CONF_SCAN_INTERVAL
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from ..const import (
    MAX_DEVICE_ID,
    MAX_PORT_NUMBER,
    MIN_DEVICE_ID,
    MIN_MAX_REGISTERS_PER_READ,
    MIN_PORT,
    MIN_SCAN_INTERVAL_SECONDS,
    MODBUS_MAX_READ_REGISTER_COUNT,
)
from .config_connection_type import CONF_CONNECTION_TYPE, CONNECTION_RTU, CONNECTION_TCP

if TYPE_CHECKING:
    from .config_data import ConfigData


CONF_TCP_HOST = "tcp_host"
CONF_TCP_PORT = "tcp_port"
CONF_RTU_PORT = "rtu_port"
CONF_DEVICE_ID = "device_id"
CONF_MAX_STALE_DATA_AGE_SECONDS: Final = "max_stale_data_age_seconds"
CONF_OPTION_MAX_REGISTERS_PER_READ = "max_registers_per_read"
CONF_OPTION_READ_TIME_OF_USE_REGISTERS = "read_time_of_use_registers"
CONF_OPTION_ENABLE_REGISTER_WRITES = "enable_register_writes"
CONF_OPTION_ENABLE_EXTENDED_DATA_METRICS = "enable_extended_data_metrics"

# User interface config options definitions.
OPTION_DEFINITIONS = (
    {
        "key": CONF_OPTION_READ_TIME_OF_USE_REGISTERS,
        "type": "boolean",
        "label": "Read time-of-use registers",
        "description": "Enable collection of TOU register data.",
        "default": False,
    },
    {
        "key": CONF_OPTION_ENABLE_REGISTER_WRITES,
        "type": "boolean",
        "label": "Enable register writes",
        "description": "Allow writing supported inverter registers.",
        "default": False,
    },
    {
        "key": CONF_OPTION_ENABLE_EXTENDED_DATA_METRICS,
        "type": "boolean",
        "label": "Extended data metrics",
        "description": "Collect additional inverter metrics.",
        "default": False,
    },
    {
        "key": CONF_OPTION_MAX_REGISTERS_PER_READ,
        "type": "number",
        "label": "Maximum registers per read",
        "description": "Maximum number of contiguous Modbus registers.",
        "default": MODBUS_MAX_READ_REGISTER_COUNT,
        "min": MIN_MAX_REGISTERS_PER_READ,
        "max": MODBUS_MAX_READ_REGISTER_COUNT,
    },
)


# ------------------------------------------------------------
# Config schema
# ------------------------------------------------------------
class SolArkConfigSchema:
    """Class that defines the schema for the config and reconfig flows."""

    config_data: ConfigData

    def __init__(self, config_data: ConfigData):
        """Initialize schema helpers with current config data."""
        self.config_data = config_data

    # ------------------------------------------------------------
    # Schemas
    # ------------------------------------------------------------

    def get_user_schema(self, readonly_name: bool) -> probatio.Schema:
        """Returns the common base config schema, including the connection type."""
        return probatio.Schema(
            {
                probatio.Required(CONF_NAME, default=self.config_data.name): TextSelector(TextSelectorConfig(read_only=readonly_name)),
                probatio.Required(CONF_SCAN_INTERVAL, default=self.config_data.scan_interval): probatio.All(
                    int, probatio.Range(min=MIN_SCAN_INTERVAL_SECONDS)
                ),
                probatio.Required(CONF_MAX_STALE_DATA_AGE_SECONDS, default=self.config_data.max_stale_data_age_seconds): probatio.All(
                    int, probatio.Range(min=MIN_SCAN_INTERVAL_SECONDS)
                ),
                probatio.Required(CONF_CONNECTION_TYPE, default=self.config_data.connection_type): SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": CONNECTION_TCP, "label": "TCP"},
                            {"value": CONNECTION_RTU, "label": "RTU"},
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )

    def get_tcp_schema(self) -> probatio.Schema:
        """Returns the tcp config schema based on the chosen connection type."""
        return probatio.Schema(
            {
                probatio.Required(CONF_TCP_HOST, default=self.config_data.tcp_host): str,
                probatio.Required(CONF_TCP_PORT, default=self.config_data.tcp_port): probatio.All(
                    int,
                    probatio.Range(min=1, max=MAX_PORT_NUMBER),
                    NumberSelector(NumberSelectorConfig(min=MIN_PORT, max=MAX_PORT_NUMBER, step=1, mode=NumberSelectorMode.BOX)),
                ),
                probatio.Required(CONF_DEVICE_ID, default=self.config_data.device_id): probatio.All(
                    int,
                    probatio.Range(min=1, max=MAX_DEVICE_ID),
                    NumberSelector(NumberSelectorConfig(min=MIN_DEVICE_ID, max=MAX_DEVICE_ID, step=1, mode=NumberSelectorMode.BOX)),
                ),
            }
        )

    def get_rtu_schema(self) -> probatio.Schema:
        """Returns the rtu config schema based on the chosen connection type."""
        return probatio.Schema(
            {
                probatio.Required(CONF_RTU_PORT, default=self.config_data.rtu_port): str,
                probatio.Required(CONF_DEVICE_ID, default=self.config_data.device_id): probatio.All(
                    int,
                    probatio.Range(min=1, max=MAX_DEVICE_ID),
                    NumberSelector(NumberSelectorConfig(min=MIN_DEVICE_ID, max=MAX_DEVICE_ID, step=1, mode=NumberSelectorMode.BOX)),
                ),
            }
        )


# ------------------------------------------------------------
# Options Flow Schema
# ------------------------------------------------------------
class SolArkOptionsFlowSchema:
    """Class that defines the schema for the options flows."""

    def get_options_schema(self, config_entry: ConfigEntry) -> probatio.Schema:
        """Returns the options config schema."""
        schema = {}
        for option in OPTION_DEFINITIONS:
            key = option["key"]
            selector = (
                NumberSelector(
                    NumberSelectorConfig(
                        min=option["min"],
                        max=option["max"],
                        step=1,
                        mode=NumberSelectorMode.BOX,
                    )
                )
                if option["type"] == "number"
                else BooleanSelector()
            )
            schema[probatio.Required(key, default=config_entry.options.get(key, option["default"]))] = selector
        return probatio.Schema(schema)

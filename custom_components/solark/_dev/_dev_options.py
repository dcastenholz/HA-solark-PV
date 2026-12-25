"""This file contains any design time or debug time manipulations."""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..config.config_data import ConfigData

DEV_USE_TEST_CONFIG_VALUES: bool = True
DEV_WRITING_TO_REGISTERS_ALLOWED: bool = False

_LOGGER = logging.getLogger(__name__)


class DevOptions_ConfigData_DebugValues:
    """Insert debugging values into the config data."""

    @staticmethod
    def modify_config_data_with_debug_values_v1(config_data: ConfigData) -> None:
        """Insert debugging values into the config data."""
        if not DEV_USE_TEST_CONFIG_VALUES:
            return

        _LOGGER.error("USING DEV CONFIG VALUES - Development only.")

        # config_data.scan_interval = 20
        # config_data.max_stale_data_age_seconds = 300
        config_data.tcp_host = "10.0.0.20"

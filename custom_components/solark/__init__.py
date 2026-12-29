"""The SolArk Modbus Integration."""

import logging
from pathlib import Path

from homeassistant.components import panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

# TODO - Only need config_versions if using PBix config.
from .config.config_versions import ConfigVersions
from .const import DOMAIN, PLATFORMS
from .coordinator.coordinator import SolArkCoordinator
from .data import SolArkData
from .helpers.entity_description_helper import EntityDescriptionHelper
from .ui_support.websocket.entity_data import register_commands as register_entity_data_commands
from .ui_support.websocket.options import register_commands as register_options_commands
from .ui_support.websocket.panel import register_commands as register_panel_commands
from .ui_support.websocket.time_of_use import register_commands as register_time_of_use_commands

_LOGGER = logging.getLogger(__name__)

# TODO - Complete version logic and delete this
ALLOW_VERSION_UPDATE: bool = False


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load configuration entry."""
    runtime_data = SolArkData(hass, entry)

    coordinator = SolArkCoordinator(runtime_data)
    runtime_data.coordinator = coordinator

    await runtime_data.on_load_entry()

    entry.runtime_data = runtime_data

    # Set the configured entities to be enabled by default
    EntityDescriptionHelper.set_entity_registry_enabled_defaults()

    # Make sure the first data read completes before adding entities. This prevents empty/None data
    await coordinator.async_config_entry_first_refresh()

    # Forward to the normal sensor platform
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload configuration entry."""

    runtime_data: SolArkData = entry.runtime_data

    # Save coordinator metrics
    await runtime_data.store_metrics()

    # Unload all the sensor entities
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if not unload_ok:
        _LOGGER.warning(
            "Unable to unload all platforms for Sol-Ark '%s'",
            runtime_data.name,
        )
        return False

    # Shutdown resources encapsulated in SolArkData
    await runtime_data.on_unload_entry()
    entry.runtime_data = None

    _LOGGER.debug("SolArk hub '%s' unloaded cleanly", runtime_data.name)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate configuration entry from older version to new version."""

    if not ALLOW_VERSION_UPDATE:
        return True

    await ConfigVersions.migrate(hass, entry)

    return True


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the Sol-Ark integration frontend panel."""

    _LOGGER.debug("Sol-Ark async_setup called")

    register_panel_commands(hass)
    register_options_commands(hass)
    register_entity_data_commands(hass)
    register_time_of_use_commands(hass)

    frontend_path = Path(__file__).parent / "ui"
    javascript_file = frontend_path / "solark-panel.js"
    static_url = f"/{DOMAIN}-panel-static"
    panel_version = javascript_file.stat().st_mtime_ns if javascript_file.is_file() else "not-built"
    panel_module_url = f"{static_url}/solark-panel.js?v={panel_version}"

    _LOGGER.debug("Frontend directory: %s", frontend_path)
    _LOGGER.debug("Frontend directory exists: %s", frontend_path.is_dir())
    _LOGGER.debug("Panel JavaScript exists: %s", javascript_file.is_file())
    _LOGGER.debug("Registering Sol-Ark frontend static directory: %s", frontend_path.resolve())
    _LOGGER.debug("Registering Sol-Ark panel JavaScript file: %s", javascript_file.resolve())

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                static_url,
                str(frontend_path),
                cache_headers=False,
            )
        ]
    )

    _LOGGER.debug("Registered Sol-Ark static path: %s", static_url)

    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="solark-panel",
        frontend_url_path="solark-panel",
        sidebar_title="Sol-Ark",
        sidebar_icon="mdi:solar-power",
        module_url=panel_module_url,
        embed_iframe=False,
        require_admin=False,
    )

    return True

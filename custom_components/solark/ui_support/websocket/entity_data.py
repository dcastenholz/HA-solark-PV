"""WebSocket commands for Sol-Ark entity data."""

import logging

import probatio

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.translation import async_get_translations

from ...const import DOMAIN, PLATFORMS

_LOGGER = logging.getLogger(__name__)


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/entity_data",
        probatio.Required("entry_id"): str,
    }
)
@websocket_api.async_response
async def websocket_get_entity_data(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, object],
) -> None:
    """Return registered Sol-Ark entities and state replacement translations."""

    if not connection.user.is_admin:
        raise HomeAssistantError("Administrator access is required to read entity data.")

    entry = hass.config_entries.async_get_entry(str(msg["entry_id"]))

    if entry is None or entry.domain != DOMAIN:
        raise HomeAssistantError("Sol-Ark config entry was not found.")

    registry = er.async_get(hass)

    registered_entities = [
        entity
        for entity in er.async_entries_for_config_entry(
            registry,
            entry.entry_id,
        )
        if entity.domain in PLATFORMS
    ]

    entities = [
        {
            "entity_id": entity.entity_id,
            "domain": entity.domain,
            "translation_key": entity.translation_key,
        }
        for entity in registered_entities
    ]

    # Only translation keys belonging to registered Sol-Ark entities
    # are relevant to this response.
    translation_keys = {(entity.domain, entity.translation_key) for entity in registered_entities if entity.translation_key is not None}

    raw_translations = await async_get_translations(
        hass,
        hass.config.language,
        "entity",
        {DOMAIN},
    )

    translations: dict[str, dict[str, dict[str, str]]] = {}

    for key, value in raw_translations.items():
        prefix = f"component.{DOMAIN}.entity."

        if not key.startswith(prefix):
            continue

        translation_path = key.removeprefix(prefix)

        # Expected format:
        # <entity_domain>.<translation_key>.state.<state>
        try:
            entity_domain, remainder = translation_path.split(".", 1)
            translation_key, state_path = remainder.split(".state.", 1)
        except ValueError:
            continue

        if (entity_domain, translation_key) not in translation_keys:
            continue

        # Only return state translations, not names, units, or attributes.
        if "." in state_path:
            continue

        translations.setdefault(entity_domain, {}).setdefault(
            translation_key,
            {},
        )[state_path] = value

    if not raw_translations:
        _LOGGER.warning(
            "No entity translations loaded for Sol-Ark (language: %s).",
            hass.config.language,
        )
    elif not translations:
        _LOGGER.warning(
            "Loaded %d entity translations for Sol-Ark, but none matched its registered entity translation keys: %s",
            len(raw_translations),
            translation_keys,
        )

    _LOGGER.debug(
        "Sol-Ark entity data: %d entities, %d raw translations, %d translation groups",
        len(entities),
        len(raw_translations),
        len(translations),
    )

    msg_id = msg["id"]
    assert isinstance(msg_id, int)
    connection.send_result(
        msg_id,
        {
            "entities": entities,
            "translations": translations,
        },
    )


def register_commands(hass: HomeAssistant) -> None:
    """Register entity data WebSocket commands."""

    websocket_api.async_register_command(hass, websocket_get_entity_data)

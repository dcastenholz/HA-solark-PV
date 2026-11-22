"""Config flow."""

from typing import Any

from homeassistant.config_entries import (
    ConfigFlowResult,
    OptionsFlow,
)

from .config.config_schema import (
    SolArkOptionsFlowSchema,
)


# ------------------------------------------------------------
# Options Flow
# ------------------------------------------------------------
class SolArkOptionsFlow(OptionsFlow):
    """Configure optional Sol-Ark sensors."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage integration options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        config_options_schema = SolArkOptionsFlowSchema()

        schema = config_options_schema.get_options_schema(self.config_entry)

        return self.async_show_form(step_id="init", data_schema=schema)

"""Configure a LEF Lighting Bluetooth dimmer."""

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_MAC, CONF_NAME, CONF_PIN
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .dimmer import DOMAIN, PIN_PATTERN

MAC_PATTERN = re.compile(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}")
PIN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class LefLightingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure one dimmer by its Bluetooth address and app PIN."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create an entry without writing to the dimmer."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input[CONF_MAC].strip().upper().replace("-", ":")
            pin = user_input[CONF_PIN]
            name = user_input[CONF_NAME].strip()
            if not MAC_PATTERN.fullmatch(address):
                errors[CONF_MAC] = "invalid_mac"
            if not PIN_PATTERN.fullmatch(pin):
                errors[CONF_PIN] = "invalid_pin"
            if not name:
                errors[CONF_NAME] = "invalid_name"
            if not errors:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name,
                    data={CONF_MAC: address, CONF_PIN: pin, CONF_NAME: name},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="Luce LEF"): TextSelector(),
                vol.Required(CONF_MAC): TextSelector(),
                vol.Required(CONF_PIN): PIN_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                schema,
                {key: value for key, value in (user_input or {}).items() if key != CONF_PIN},
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Replace the PIN after changing it in the LEF app."""
        errors: dict[str, str] = {}
        if user_input is not None:
            pin = user_input[CONF_PIN]
            if PIN_PATTERN.fullmatch(pin):
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(), data_updates={CONF_PIN: pin}
                )
            errors[CONF_PIN] = "invalid_pin"
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({vol.Required(CONF_PIN): PIN_SELECTOR}),
            errors=errors,
        )

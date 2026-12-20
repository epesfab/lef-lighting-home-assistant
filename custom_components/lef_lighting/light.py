"""Expose the LEF dimmer as a Home Assistant light."""

from datetime import timedelta
import logging
from typing import Any

from bleak.exc import BleakError

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .dimmer import DOMAIN, DimmerState, LefDimmer

SCAN_INTERVAL = timedelta(seconds=60)
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the dimmer's light."""
    async_add_entities([LefLight(entry)], update_before_add=True)


class LefLight(LightEntity):
    """Control one monocolor LEF light via Bluetooth."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_available = False

    def __init__(self, entry: ConfigEntry[LefDimmer]) -> None:
        address = entry.data[CONF_MAC]
        self._dimmer = entry.runtime_data
        self._attr_unique_id = address
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, address)},
            name=entry.data[CONF_NAME],
            manufacturer="LEF Lighting / Newlab",
        )

    def _apply_state(self, state: DimmerState) -> None:
        self._attr_is_on = state.is_on
        self._attr_brightness = state.brightness
        self._attr_available = True

    async def async_update(self) -> None:
        """Refresh state, including changes made from the LEF app."""
        try:
            self._apply_state(await self._dimmer.read())
        except (BleakError, TimeoutError, OSError) as exc:
            _LOGGER.warning(
                "Could not read the LEF dimmer over Bluetooth: %s: %s",
                type(exc).__name__,
                exc,
                exc_info=True,
            )
            self._attr_available = False

    async def _set_state(
        self, *, is_on: bool, brightness: int | None = None
    ) -> None:
        try:
            state = await self._dimmer.set_state(is_on=is_on, brightness=brightness)
        except (BleakError, TimeoutError, OSError) as exc:
            raise HomeAssistantError(
                "The LEF dimmer did not confirm the command. Check Bluetooth "
                "range, close the LEF app, and verify the configured PIN."
            ) from exc
        self._apply_state(state)
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, optionally setting an absolute brightness."""
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        if brightness is None:
            await self._set_state(is_on=True)
        elif brightness <= 0:
            await self._set_state(is_on=False)
        else:
            await self._set_state(is_on=True, brightness=min(brightness, 255))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off without overwriting the remembered brightness."""
        await self._set_state(is_on=False)

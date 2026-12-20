"""Local Bluetooth integration for LEF Lighting dimmers."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC, CONF_PIN, Platform
from homeassistant.core import HomeAssistant

from .dimmer import LefDimmer

PLATFORMS = [Platform.LIGHT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a configured dimmer."""
    entry.runtime_data = LefDimmer(hass, entry.data[CONF_MAC], entry.data[CONF_PIN])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the dimmer entities."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

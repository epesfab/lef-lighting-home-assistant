"""Read-only LEF diagnostics independent of the light's availability."""

from datetime import UTC, datetime, timedelta
from time import monotonic

from homeassistant.components import bluetooth
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .dimmer import DOMAIN, LefDimmer

SCAN_INTERVAL = timedelta(seconds=30)
RESULTS = ["ok", "timeout", "ble_error", "io_error"]
SENSORS = (
    SensorEntityDescription(
        key="last_phase", device_class=SensorDeviceClass.ENUM,
        options=["cleanup", "lookup", "connect", "services", "power",
                 "level", "auth", "write", "verify", "disconnect", "complete"],
    ),
    SensorEntityDescription(
        key="duration_ms", native_unit_of_measurement="ms",
        state_class=SensorStateClass.MEASUREMENT, icon="mdi:timer-outline",
    ),
    SensorEntityDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement="dBm",
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(key="source", icon="mdi:bluetooth"),
    SensorEntityDescription(key="last_seen", device_class=SensorDeviceClass.TIMESTAMP),
    SensorEntityDescription(key="last_success", device_class=SensorDeviceClass.TIMESTAMP),
    SensorEntityDescription(
        key="last_result", device_class=SensorDeviceClass.ENUM, options=RESULTS
    ),
    SensorEntityDescription(key="timeouts", icon="mdi:timer-alert-outline"),
    SensorEntityDescription(key="failures", icon="mdi:alert-circle-outline"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[LefDimmer],
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Attach diagnostics to the existing device."""
    async_add_entities((LefSensor(entry, desc) for desc in SENSORS), True)


class LefSensor(SensorEntity):
    """Sample cached announcements and operation results without BLE traffic."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, entry: ConfigEntry[LefDimmer], description: SensorEntityDescription
    ) -> None:
        self.entity_description = description
        self._address = entry.data[CONF_MAC]
        self._dimmer = entry.runtime_data
        self._attr_unique_id = f"{self._address}_{description.key}"
        self._attr_translation_key = description.key
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, self._address)})
        self._seen_time = None

    async def async_update(self) -> None:
        """Keep the original timestamp when the cached report is unchanged."""
        key = self.entity_description.key
        if key not in ("rssi", "source", "last_seen"):
            self._attr_native_value = getattr(self._dimmer, key)
            return
        info = bluetooth.async_last_service_info(self.hass, self._address, connectable=True)
        if key == "last_seen":
            if info is not None and info.time != self._seen_time:
                self._seen_time = info.time
                age = max(0, monotonic() - info.time)
                self._attr_native_value = datetime.now(UTC) - timedelta(seconds=age)
            return
        self._attr_native_value = getattr(info, key, None)

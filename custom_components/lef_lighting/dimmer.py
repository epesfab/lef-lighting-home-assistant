"""GATT protocol verified on the LEF Newlab dimmer."""

import asyncio
import logging
import re
import traceback
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import (
    clear_cache,
    close_stale_connections_by_address,
    establish_connection,
)

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

DOMAIN = "lef_lighting"
PIN_PATTERN = re.compile(r"[0-9]{4}")
LEVEL = "00001525-1212-efde-1523-785feabcd123"
POWER = "00001526-1212-efde-1523-785feabcd123"
AUTH = "00001527-1212-efde-1523-785feabcd123"
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class DimmerState:
    """State read back from the hardware."""

    is_on: bool
    brightness: int


class LefDimmer:
    """Serialize access to a single dimmer."""

    def __init__(self, hass: HomeAssistant, address: str, pin: str) -> None:
        if not isinstance(pin, str) or not PIN_PATTERN.fullmatch(pin):
            raise ValueError("A four-digit dimmer PIN is required")
        self._hass = hass
        self._address = address
        self._auth_payload = b"\x01" + pin.encode("ascii")
        self._lock = asyncio.Lock()
        self.timeouts = 0
        self.failures = 0
        self.last_success: datetime | None = None
        self.last_result: str | None = None
        self.last_phase: str | None = None
        self.duration_ms: int | None = None
        self._phase = "connect"
        self._timeout_streak = 0
        self._next_cleanup = 0.0

    async def _recover(self) -> None:
        """Only clean up this address, at most once every five minutes."""
        if monotonic() < self._next_cleanup:
            return
        self._next_cleanup = monotonic() + 300
        try:
            async with asyncio.timeout(5):
                await close_stale_connections_by_address(self._address)
                await clear_cache(self._address)
        except Exception:
            _LOGGER.warning("LEF Bluetooth cleanup failed", exc_info=True)

    @asynccontextmanager
    async def _monitor(self) -> AsyncIterator[None]:
        """Record completed operations, excluding cancellation during unload."""
        started = monotonic()
        self._phase = "cleanup"
        try:
            async with asyncio.timeout(25):
                yield
        except (BleakError, OSError) as exc:
            self.duration_ms = round((monotonic() - started) * 1000)
            self.last_phase = self._phase
            cause = exc
            for _ in range(8):
                if cause is None:
                    break
                if any(frame.name == "_wait_for_services_discovery"
                       for frame in traceback.extract_tb(cause.__traceback__)):
                    self.last_phase = "services"
                    break
                cause = cause.__cause__ or cause.__context__
            self.failures += 1
            self._timeout_streak = (
                self._timeout_streak + 1 if isinstance(exc, TimeoutError) else 0
            )
            if isinstance(exc, TimeoutError):
                self.timeouts += 1
                self.last_result = "timeout"
            elif isinstance(exc, BleakError):
                self.last_result = "ble_error"
            else:
                self.last_result = "io_error"
            if (self._timeout_streak >= 2 or self._phase == "disconnect"
                    or "not connected" in str(exc).lower()):
                await self._recover()
            raise
        else:
            self.duration_ms = round((monotonic() - started) * 1000)
            self.last_phase = "complete"
            self._timeout_streak = 0
            self.failures = 0
            self.last_success = datetime.now(UTC)
            self.last_result = "ok"

    @asynccontextmanager
    async def _connection(self) -> AsyncIterator[BleakClient]:
        async with self._lock, self._monitor():
            await close_stale_connections_by_address(self._address)
            self._phase = "lookup"
            device = bluetooth.async_ble_device_from_address(
                self._hass, self._address, connectable=True
            )
            if device is None:
                raise BleakError("Dimmer not reachable by a Bluetooth adapter")
            self._phase = "connect"
            client = await establish_connection(
                BleakClient, device, "LEF Lighting dimmer", max_attempts=1
            )
            try:
                yield client
                self._phase = "disconnect"
            finally:
                # Preserve the original failure if disconnect also fails.
                try:
                    async with asyncio.timeout(5):
                        await client.disconnect()
                except (BleakError, OSError):
                    if self._phase == "disconnect":
                        raise
                    _LOGGER.debug("LEF disconnect failed", exc_info=True)

    async def _read(self, client: BleakClient) -> DimmerState:
        self._phase = "power"
        power = await client.read_gatt_char(POWER)
        self._phase = "level"
        level = await client.read_gatt_char(LEVEL)
        if power not in (b"\x00", b"\x01") or len(level) != 16:
            raise BleakError("Unexpected dimmer status")
        self._phase = "complete"
        return DimmerState(power == b"\x01", level[0])

    async def _write(self, client: BleakClient, characteristic: str, value: int) -> None:
        self._phase = "auth"
        await client.write_gatt_char(AUTH, self._auth_payload, response=True)
        self._phase = "write"
        await client.write_gatt_char(
            characteristic, bytes((value, 0, 0, 0)), response=True
        )

    async def read(self) -> DimmerState:
        """Read power and PWM without changing the dimmer."""
        try:
            async with self._connection() as client:
                return await self._read(client)
        except (BleakError, OSError):
            # Leave the lock available for commands during backoff.
            await asyncio.sleep(min(4, max(1, self.failures)))
        async with self._connection() as client:
            return await self._read(client)

    async def set_state(
        self, *, is_on: bool, brightness: int | None = None
    ) -> DimmerState:
        """Set power and optional brightness, then verify the reported state."""
        async with self._connection() as client:
            current = await self._read(client)
            if current.is_on != is_on:
                await self._write(client, POWER, int(is_on))
            if is_on and brightness is not None and current.brightness != brightness:
                await self._write(client, LEVEL, brightness)
            for attempt in range(5):
                self._phase = "verify"
                if attempt:
                    await asyncio.sleep(0.35)
                current = await self._read(client)
                if current.is_on == is_on and (
                    not is_on or brightness is None or current.brightness == brightness
                ):
                    return current
            self._phase = "verify"
            raise BleakError("Dimmer did not report the requested state")

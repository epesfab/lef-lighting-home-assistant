"""Exercise the LEF retry policy without a Bluetooth adapter."""

import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.lef_lighting import dimmer as ble


async def _wait_for_services_discovery(*args, **kwargs):
    raise TimeoutError


class RecoveryTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.dimmer = ble.LefDimmer(None, "test", "0000")
        self.connect = AsyncMock(side_effect=_wait_for_services_discovery)
        self.clear = AsyncMock()
        self.sleep = AsyncMock()
        self.enterContext(patch.object(asyncio, "sleep", self.sleep))
        self.enterContext(patch.multiple(
            ble, establish_connection=self.connect, clear_cache=self.clear,
            close_stale_connections_by_address=AsyncMock(), bluetooth=Mock(),
        ))

    async def test_timeout_backoff_and_recovery(self):
        for count in (2, 4):
            with self.assertRaises(TimeoutError):
                await self.dimmer.read()
            self.assertEqual(self.dimmer.timeouts, count)
            self.assertEqual(self.dimmer.last_phase, "services")
            self.assertIsNotNone(self.dimmer.duration_ms)
            self.sleep.assert_awaited_with(count - 1)
        self.clear.assert_awaited_once_with("test")
        client = AsyncMock()
        client.read_gatt_char.side_effect = [bytes(1), bytes(16)]
        self.connect.side_effect = None
        self.connect.return_value = client
        await self.dimmer.read()
        self.assertEqual(self.dimmer.failures, 0)
        self.assertEqual(self.dimmer.last_phase, "complete")
        client.write_gatt_char.assert_not_awaited()

    async def test_write_never_replayed(self):
        client = AsyncMock()
        client.read_gatt_char.side_effect = [bytes(1), bytes(16)]
        client.write_gatt_char.side_effect = [None, TimeoutError()]
        self.connect.side_effect = None
        self.connect.return_value = client
        with self.assertRaises(TimeoutError):
            await self.dimmer.set_state(is_on=True)
        self.connect.assert_awaited_once()
        self.assertEqual(client.write_gatt_char.await_count, 2)
        self.assertEqual(self.dimmer.last_phase, "write")
        client.disconnect.assert_awaited_once()

    def test_invalid_pin_blocks_initialization(self):
        for value in (None, "", "123", "12345", "12a4", "１２３４", 1234):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ble.LefDimmer(None, "test", value)
        self.connect.assert_not_awaited()

    async def test_auth_failure_stops_command(self):
        client = AsyncMock()
        self.connect.side_effect = None
        self.connect.return_value = client
        client.write_gatt_char.side_effect = ble.BleakError("Write rejected")
        for address, pin in (("first", "0123"), ("second", "4567")):
            dimmer = ble.LefDimmer(None, address, pin)
            client.read_gatt_char.side_effect = [bytes(1), bytes(16)]
            with self.assertRaises(ble.BleakError):
                await dimmer.set_state(is_on=True)
            client.write_gatt_char.assert_awaited_once_with(
                ble.AUTH, bytes([1]) + pin.encode("ascii"), response=True
            )
            self.assertEqual(dimmer.last_phase, "auth")
            client.write_gatt_char.reset_mock()

    async def test_cancel(self):
        self.connect.side_effect = asyncio.CancelledError
        with self.assertRaises(asyncio.CancelledError):
            await self.dimmer.read()
        self.assertEqual(self.dimmer.failures, 0)
        self.sleep.assert_not_awaited()

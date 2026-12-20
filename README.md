<img src="custom_components/lef_lighting/brand/icon.png" width="88" alt="LEF Lighting BLE">

# LEF Lighting BLE for Home Assistant

[Guida in italiano](README.it.md) · [Release notes](CHANGELOG.md)

Control a single-channel LEF Lighting dimmer locally from Home Assistant. Turn the light on or off, adjust brightness and check the last successful Bluetooth connection.

**Beta.** Tested on one monochrome dimmer advertising as `Newlab` with Home Assistant 2026.12.2. Other models, RGB lights and multi-channel controllers are unverified. A matching Bluetooth name alone does not establish compatibility. Intermittent GATT service discovery timeouts have occurred on a Raspberry Pi 3.

## Install

Enable [Bluetooth](https://www.home-assistant.io/integrations/bluetooth/) in Home Assistant. Use a nearby adapter or an [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy/) that supports active connections.

- **HACS** — Open the ⋮ menu in HACS, choose **Custom repositories**, add `https://github.com/epesfab/lef-lighting-home-assistant` as an **Integration** and download LEF Lighting BLE. Enable beta releases if needed.
- **Manual** — Download the ZIP from [Releases](https://github.com/epesfab/lef-lighting-home-assistant/releases) and copy the `custom_components/lef_lighting` directory into your configuration folder. Check that `/config/custom_components/lef_lighting/manifest.json` exists.

Restart Home Assistant Core. Go to **Settings → Devices & services → Add integration → LEF Lighting BLE**. Enter a name, the Bluetooth address shown in Home Assistant and the four-digit PIN configured in the LEF app for this dimmer.

## PIN and privacy

Setup checks the PIN format only. Reading the state does not validate the PIN. The integration sends the configured PIN before each write and reads back the resulting state. A Bluetooth acknowledgement alone does not prove that the PIN was accepted.

To change the PIN, first change it in the LEF app, then open the ⋮ menu on the integration entry and choose **Reconfigure**. Home Assistant stores the PIN in the config entry. Keep backups private. Never post PINs, addresses, packet captures or unredacted logs in issues.

## Troubleshooting

Open the device's **Diagnostics** section. Nine sensors show the last signal, Bluetooth source, advertisement time, last success, result, final phase, duration, timeouts and consecutive failures. They refresh every 30 seconds from cached data. Counters reset when the entry reloads.

- **Unavailable** — Compare the last advertisement with the last successful read. A dimmer can advertise while service discovery fails. Close the phone app and try a closer adapter or proxy.
- **Commands fail** — Check the PIN and the final phase. A service discovery timeout occurs before authentication.
- **Repeated timeouts** — Background reads retry once with a delay of 1–4 seconds. The integration attempts address-specific cleanup after repeated timeouts, at most once every five minutes. It does not replay a failed write.

## License and independence

[MIT](LICENSE) covers the original project code. This independent project is not affiliated with, endorsed by or supported by LEF Lighting or Newlab. Trademarks belong to their respective owners. Use only with devices you are authorized to control.

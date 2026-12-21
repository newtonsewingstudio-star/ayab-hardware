# KH910 Rev B V30 · Stage 6 wireless bench firmware

December 21, 2026. ESP32-S3, 4 MB DIO flash. Machine outputs disabled. Bench only. Keep the machine and external supplies disconnected. API 6 information works over USB. Init, Start and Test return NOT_READY. Wi-Fi is station only. No hotspot, browser dashboard or wireless knitting control.

## Verified on the original board

USB installation, input snapshots, Wi-Fi reconnect after reset, UDP telemetry and the updater's already-current response. A real wireless image swap, MCP bus validation and USER switch transitions remain unverified. The previous Hall and supply readings were zero with no machine connected. Do not use the optional bus probe until pull-up voltages are checked.

## Windows desktop handoff

Use a short checkout path. Open PowerShell here with Python 3.11+ and Tk. Use the same Windows account for signing across sessions. The desktop must be on the same trusted LAN. The board targets the IPv4 address recorded during USB provisioning. Changing computers or DHCP addresses requires provisioning the destination again. Reserve the desktop address on the router if possible.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m serial.tools.list_ports -v
$env:AYAB_PORT = 'COM5'  # replace with the observed port
$env:AYAB_SERIAL = 'replace-with-USB-serial'
pio run
```

Only the public verification key is tracked. The original private key is protected by Windows DPAPI. Copying that file to a new Windows account generally will not work. If the matching key is already usable, skip key creation. Otherwise use a fresh desktop checkout and intentionally rotate the key once over USB. This replaces the trusted public key in the build. Keep the original checkout and key intact. No new key can authorize an update to the old firmware over Wi-Fi.

```powershell
python signing.py --new-usb-key
pio run
python install_usb.py
python test_ota.py
python install_usb.py --install
```

Installer saves a private 4 MB backup, checks layout and writes bootloader, partition table, empty OTA metadata and slot 0. NVS is retained. Setup then asks for Wi-Fi credentials locally. To change the laptop destination without reflashing run **python work/client.py** over USB and enter the network again. Use **python work/client.py status** to check the address. Do not commit credentials, local backups or signing keys.

## Wireless workflow

Run **pio run**, **python test_ota.py**, then **python update_board.py BOARD_IP**. The laptop temporarily listens on TCP 49107. Board polls every 15 seconds. Allow the updater on the trusted private network if prompted. UDP 49106 carries raw readings to the setup app. Transfers are signed, not encrypted. Default Arduino boot validation does not guarantee application-level rollback. Keep USB available for recovery.

## Contents

- src contains the active firmware and public key. The older bench.h is inactive.
- work contains the earlier USB, Stage 6 and AP snapshots, protocol checks and provisioning tool. Historical AP tooling is for the retired firmware only.
- diagnostic is a separate initial RAM test project. Do not upload it over the OTA layout.
- SHA256SUMS.txt records original laptop build hashes. Build outputs, logs, raw flash dumps and tool caches remain local. Desktop portability edits cover the build folder, serial selection, routing, installer layout check and explicit key creation. Desktop installation has not been hardware tested.

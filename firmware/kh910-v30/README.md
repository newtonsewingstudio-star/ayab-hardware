# KH910 Rev B V30 | Stage 6 wireless bench firmware

Keep the machine and external supplies disconnected. USB power only. No solenoid,
LED or buzzer drive. API 6 Init, Start and Test remain disabled. No AP or web server.
Use the original native ESP32-S3 USB serial 1C:29:04:CB:0B:FC.

## Desktop setup

From this directory in PowerShell, install Python 3.12 with Tk and run

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

The signer is a portable, **unencrypted** P-256 PKCS8 file. Keep it private.
Default location is %LOCALAPPDATA%\AYAB-V30\signer.pem under the current user.
For another computer, transfer the same file securely outside the checkout,
or set AYAB_SIGNING_KEY to its absolute path on a protected removable drive.
Keep an encrypted offline copy. Anyone with this file can authorize firmware.
Never commit the signer, Wi-Fi configuration or flash backups. The legacy DPAPI
file is unused. The public key is embedded in src/ota_pub.h.

Only for an intentional new trust root, run `python signing.py --new-usb-key`
before compiling. It creates a missing signer or reuses the selected file.
Changing the public key requires USB installation. For regular builds use

    pio run
    python install_usb.py
    python test_ota.py
    python test_discovery.py
    python test_stage6.py

The installer without flags checks the image and 4 MB layout offline. The tests
simulate host interactions. They cannot validate a physical board.

## USB migration and recovery

    python stage6.py status
    python stage6.py install

Install saves a private 4 MB dump under work, checks the prior partition table,
writes bootloader, table, cleared OTA metadata and slot 0, and preserves NVS.
Keep USB available. Automatic application rollback is not guaranteed. If an
image fails to boot, enter ROM download mode and use USB to reinstall a known
good validated build with the correct signer. Keep the matching full dump
offline for same-board recovery. Never flash the diagnostic project here.

Saved SSID and password are reused. The old host bytes are retained for NVS
compatibility and ignored. For a network change only, set AYAB_SERIAL and
AYAB_PORT from the status output, run `python work/client.py`, save the new
network and close the setup window before starting bench.py.

## Wireless

Run one host on the trusted LAN. Use `python bench.py` to see the board IP and
telemetry for three minutes. Use `--seconds 600` for ten minutes. The board
broadcasts a random challenge every five seconds to UDP 49108. A signed reply
to UDP 49109 binds the challenge and host IPv4. The host expires after 16 seconds.
Allow inbound UDP 49108 and 49106 and TCP 49107 on the trusted subnet only.
Broadcasts require a shared subnet without client isolation. Telemetry is
plaintext and unauthenticated. Confirm the board IP over USB before updating.

    python bench.py --board BOARD_IP --update

The board polls every 15 seconds. The sender checks the build and signs the
board challenge, length and SHA-256. The board verifies the signature, writes
the inactive 0x1d0000-byte slot, checks the digest and selects it for reboot.
A current-image response alone does not demonstrate a swap. Require staging,
a subsequent matching image report and resumed telemetry after uptime resets.

## Read-only Stage 6

Use `python stage6.py button` and press and release USER within 60 seconds.
After verifying the physical SDA/SCL pull-up voltages, use `python stage6.py bus`.
It reports direction, configuration, interrupt and pull-up registers and each
GPIO level when the firmware permits it. Separate controlled transitions are
needed to validate each channel. Disconnected analog readings do not establish
sensor health. SHA256SUMS.txt contains historical laptop hashes only.

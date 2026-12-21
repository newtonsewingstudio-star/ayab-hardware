# Rev B V30 Stage 6 | ArduinoOTA

This separate project continues the laptop Wi-Fi recovery firmware. Use only
on a board already running the matching password-protected ArduinoOTA build.
The older signed TCP poller cannot install this image. No change to the 4 MB
DIO partition layout. Keep the machine and external power disconnected.

Use Windows with Python 3.12, PlatformIO 6.2.0 and the pinned Espressif32
platform. Restore src/ota_config.h and work/ota-password.txt from the same
private recovery folder outside Git. Neither belongs in source control.
Copy tools/espota.py from the installed Arduino ESP32 3.3.12 framework into
this directory, or use the matching laptop recovery copy.

    pio run
    python test_wifi.py
    python v30_verify.py
    python v30_verify.py --send
    python v30_verify.py --monitor

The first three commands build and run offline checks. The sender verifies
the original board MAC in the Windows neighbor table, checks the image and
table, sends over ArduinoOTA and listens for the expected running digest.
Close other UDP 49106 listeners first. OTA uses UDP 3232 with a TCP callback
to 49108. Use a trusted LAN. This is password-authenticated OTA, without
the previous firmware signature scheme. Broadcast reports are unauthenticated.
Keep a working image and the private recovery files offline. Automatic
rollback is not guaranteed.

The original nine-field telemetry packet is unchanged. V30-STATUS-1 adds
uptime in ms, running slot, application validation digest and debounced
USER press and release totals since boot. Hold USER for about one second
then release. Check both totals increase within the same boot. A button
transition during a blocking OTA operation may be missed. Machine outputs
remain disabled.

## MCP23017 boot snapshot

After eight seconds and Wi-Fi association the bench build probes only 0x20
on GPIO 8/9 at 100 kHz. It selects register addresses for reading without
writing configuration or output data. The V30-MCP-1 packet repeats the
cached result every two seconds. Use python mcp_read.py BOARD_IP with
other listeners closed. Repeated packets are not independent measurements.

Rev B V30 physical bench results in ota_1 after wireless transfer

- Address 0x20 acknowledged. IODIRA and IODIRB both read 0xFF.
- IOCON, GPINTENA/B and GPPUA/B read zero. GPIOA/B read zero at 8000 ms.
- USER recorded one press and one release on the preceding ota_0 build.
- SDA/SCL pull-up voltage assumed from design, not measured.
- Individual channel transitions and output drive remain untested.

## Local indicator test

Keep the machine disconnected. A software restart, including a successful
Wi-Fi update, starts one sequence at 15 seconds uptime. Press and release
USER to run it again while idle. A normal power-on awaits USER. The LEDs
use open-drain active-low drive on GPIO 33, 34 and 35. Each lights for
1.6 seconds in red, green, yellow order with a 0.6 second gap. GPIO 38
drives two 160 ms PWM bursts at 2700 Hz. The pins then return to idle.
Avoid starting another upload or pressing USER during the sequence.

Run python panel_read.py BOARD_IP with other telemetry listeners closed.
The V30-PANEL-1 fields are uptime in ms, run number, step, low-level
readback mask (red 1, green 2, yellow 4), PWM burst count and driver error
count. A completed run reports step 9. Check the LEDs and sound directly.
A low GPIO reading or successful PWM call cannot confirm light or sound.

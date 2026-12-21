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
remain disabled. No automatic expander probe or output tests.

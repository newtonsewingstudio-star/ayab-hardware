# KH-910 Rev B and Stitch Studio • 2026-12-22 source snapshot

Use this branch for source recovery and offline simulation. The root firmware here is V30. V31 contains carriage rehearsal. V32 adds virtual machine setup. Keep solenoid outputs disabled. No USB flashing. The board artwork elsewhere in this repository still bears Rev A markings.

This snapshot replaces the private telemetry suffix with 0000 and the board MAC checks with a deliberately invalid value. Live board checks will fail closed. Original configuration, hardware identity, signing material, OTA tools from the ESP32 framework, images, catalogs, pairing material, credentials and private test records belong in the separate local backup. Do not deploy this snapshot. Historical setup and bench notes below describe the original private environment.

For offline checks with Python 3.12 and studio-requirements.txt installed, run these commands from this folder.

    python -B -m unittest test_patterns test_rehearsal test_machine32
    node test_transforms.js

Use studio.py for desktop editing. Both desktop and tablet editors expose Transform Studio under Design. Windows launchers assume the original private directory layout. The optional library and Wi-Fi features depend on local data. Virtual selections cannot validate physical wiring or needle alignment.

---
# Rev B V30 Stage 6 | ArduinoOTA

[Stitch Studio and Wi-Fi simulation](STUDIO.md) provides the standalone pattern editor and pass replay. Restore the private work/simulation.key for the existing board before running prepare_sim.py. Keep the generated header private.

This separate project continues the laptop Wi-Fi recovery firmware. Use only
on a board already running the matching password-protected ArduinoOTA build.
The older signed TCP poller cannot install this image. No change to the 4 MB
DIO partition layout. Keep the machine and external power disconnected.

Use Windows with Python 3.12, PlatformIO 6.2.0 and the pinned Espressif32
platform. Restore src/ota_config.h and work/ota-password.txt from the same
private recovery folder outside Git. Neither belongs in source control.
Copy tools/espota.py from the installed Arduino ESP32 3.3.12 framework into
this directory, or use the matching laptop recovery copy.

    python -m pip install -r studio-requirements.txt
    python prepare_sim.py
    pio run
    python test_wifi.py
    python v30_verify.py
    python v30_verify.py --send
    python v30_verify.py --monitor

The commands before --send are setup and offline checks. The sender verifies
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

## KH910 carriage and end-sensor capture

Rev A reached carriage and Hall sensing per the operator. Solenoid firing
was unavailable. This build keeps the expander in its original state and
adds passive inputs only. USER release now resets motion counters and
Hall extrema. The earlier indicator sequence is inactive.

Run python motion_read.py BOARD_IP --seconds 120 with other listeners closed.
The CSV under work contains cumulative counts per epoch at about 5 Hz.
A/B positive order is 00, 01, 11, 10 in B:A notation. Determine physical
direction from an observed pass. Counts are transitions, not needle indices.
Invalid counts record observed two-bit jumps. Belt phase edges are separate.
The abp field packs A, B, BP in bits 0, 1, 2. The kl field packs right
K and L in bits 0 and 1 with independent edge counts. Analog fields are
raw ADC samples and running minima/maxima. The right ADC is auxiliary
on KH910. Check maxGapMs for sampling pauses. Short pulses may be missed.
Each boot starts a fresh capture. No needle selection or solenoid actuation.



# KH910 carriage monitor

Run Carriage Monitor.cmd on the development desktop. Elsewhere, use Python
with Tk and run python monitor.py in the firmware directory. Live mode
needs the local PlatformIO motion firmware.bin for its expected digest.
Close any other listener on UDP 49106. The viewer never sends commands.

- Simulate pass uses artificial numbers and never creates a live capture.
- Live Wi-Fi accepts motion reports from the address reporting the expected
  firmware digest. This is a consistency check, not network authentication.
- With the carriage stationary, release USER to clear board counters and
  ADC ranges. Wait for the new epoch. Click Record CSV before moving.
- Stop recording saves under work. Open CSV replays at nominal five reports
  per second. Graphs use device timestamps and break at gaps over 350 ms.
- Displayed counts start at the first report in each session or epoch.
  CSV contains original board totals. Hall extrema and longest sampling gap
  are board values since boot or USER release, not recording-only values.
- A reversal counts a sign change between unambiguous movement intervals.
  Mixed intervals contain both polarities. Net zero can conceal activity.
  Neither direction sign nor edge count is calibrated to physical needles.

## AYAB Desktop compatibility

Target [Desktop 1.0.0](https://github.com/AllYarnsAreBeautiful/ayab-desktop/releases/tag/1.0.0)
and the [API v6 specification](https://manual.ayab-knitting.com/1.0/development/API/).
The [desktop transport](https://github.com/AllYarnsAreBeautiful/ayab-desktop/blob/1.0.0/src/main/python/main/ayab/engine/communication.py)
opens a 115200 baud serial port. V30 identifies over serial but rejects
Init, Start and Test. UDP motion reports cannot substitute for that link.

For a Wi-Fi integration keep pattern preparation, color handling and row
responses in Desktop. Add a separate reliable authenticated bidirectional
transport for SLIP frames. Keep the carriage state machine and time-critical
selection on the ESP32. Start with a simulated KH910 (machine type 0) and
confirm info, initialization, state, row requests, final row and quit
against Desktop before allowing any machine outputs. Do not load stock
controller firmware onto this custom PCB.


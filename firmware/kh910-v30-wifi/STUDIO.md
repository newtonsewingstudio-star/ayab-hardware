# Stitch Studio | V30 Wi-Fi pattern simulation

## Try a pattern

Start Stitch Studio.cmd on the configured desktop. For another installation
run python -m pip install -r studio-requirements.txt and python studio.py.
The local simulator needs neither a board nor AYAB Desktop.

1. Start with Diamonds. Dark stitches are selected. Click or drag to edit.
   New creates a blank chart. Mirror reverses columns and Flip reverses rows.
2. Choose Test on this PC to run the software model. Pick Send over Wi-Fi
   to transfer directly to the ESP32. Leave Board IP empty for discovery.
   If the carriage monitor has the telemetry port, enter the board IPv4
   address manually or close the monitor.
3. Look for the Wi-Fi address and a count of matched passes. The sender
   compares every returned 200-bit mask, pass number, alternating direction,
   selection count and final marker. A failed or cancelled transfer produces
   no verified replay. Start a new transfer to retry.
4. Use Play, Pause, Back, Next and the slider to inspect the results.
   The replay runs locally after the verification session ends. Speed only
   affects playback. These are simulated needle choices, with no actuation.
5. Save a .stitch file to keep your design. Edits invalidate previous results.

## Chart conventions

Use 2–200 stitches and 1–1024 rows. Images convert to two tones at threshold
128. Transparent areas become white. Large images shrink to fit. Text files
use one row per line with # for selected and . for empty. The independent
.stitch format is UTF-8 JSON with format "stitch/1" and a rows array of
those same strings, top row first. The first pass is the bottom row moving
right. Each pass reverses virtual travel without mirroring the design. Charts
are centered on a 200-position bed. Odd spare positions go on the right.
Positions are display coordinates only. No carriage calibration is implied.

## Controller boundary

UDP 49106 advertises the controller. Simulation uses a separate TCP connection
on port 49110, one client at a time. The V30 remains a station with no web
server. The simulation endpoint does not call the machine drivers. Existing
USB Init, Start and Test requests remain disabled. Disconnect, inactivity or
an invalid message discards the session. This is RAM-only storage. Save your
chart on the PC. Use a trusted LAN. HMAC authenticates frames but the pattern
is visible on the network.

Run python prepare_sim.py before compiling on a new workstation. The simulator
uses its own random 32-byte key, independent of OTA. For the already paired
board, first restore work/simulation.key privately from the original desktop.
Never publish that file, the generated src/pattern_key.h, a compiled image,
the OTA password or OTA configuration. Generating a different key requires
a matching firmware update. The local viewer and simulator require no keys.

## Compatibility and verification

The chart model and UI are independent of AYAB Desktop. The V30 adapter uses
a subset of [API v6](https://manual.ayab-knitting.com/1.0/development/API/).
It follows [Desktop 1.0.0's communication code](https://github.com/AllYarnsAreBeautiful/ayab-desktop/blob/1.0.0/src/main/python/main/ayab/engine/communication.py)
for color followed by flags, LSB-first masks and 8-bit row numbering.
Only a single selection mask per pass, color index zero and KH910 machine
type zero are supported. SimSerial can be injected as the serial transport
of the Python Communication class. It is not a system COM port or an installed
plugin for stock AYAB Desktop. It translates pending messages and consumes
the simulator's receipt. Studio sends exactly the displayed rows. A host
using a trailing blank pass must include it within the row limit.

The device supplies a fresh 32-byte nonce. Each SLIP envelope carries a
message plus HMAC-SHA256 over nonce, direction (C or S), little-endian
32-bit exchange number and message. Each request and response share one
number starting at zero. Extensions 0x70 and 0x71 fetch pending messages
and step the virtual controller. The device returns 0xF2 for the completed
upload and 0xF1 for each simulated pass. This transport is simulation-only.

Run python -m unittest -v test_patterns for offline checks. Run
python test_studio_ui.py for the Tk smoke test. Add --board to include
a live Wi-Fi test on the paired simulator.

## Bench results

A physical Rev B V30 returned all simulated masks for 48 × 32 diamonds,
a 200 × 1 edge-needle check and 200 × 260 checkerboard including row
number wrap. The editor returned 20 matching herringbone passes over Wi-Fi.
A separate Desktop 1.0.0 Communication test used the injected adapter and
three masks including escaped bytes and a trailing blank. This did not
exercise the full AYAB GUI or any mechanical knitting functions.


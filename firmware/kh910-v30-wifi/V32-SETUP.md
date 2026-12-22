# Stitch Studio • V32 machine setup

## Try it tonight

Restart desktop Studio or refresh the paired tablet editor. In Advanced Mode choose Setup · V32 on desktop or Machine setup · V32 on the web. Choose Try demo. No hardware connection is needed. The web editor uses the paired desktop service.

Advance through the sample readings. Finish demo, then choose Zero here at needle 1 to animate a pass. Click a channel or run 1–16. Choose a needle from 1–200 and use Map needle to highlight the repeating group. Orange marks the latest virtual channel and green marks verified sequence steps. Stop clears the selection. Close the window to release the session.

The virtual mapping repeats channels 1 through 16 from left to right. This is an illustrative mapping, not verified KH910 wiring. Channel tests check bit masks only. They cannot detect coil, connector, driver or wiring faults. There are no physical output commands.

## Live sensor checks after V32 installation

Use one client at a time. Close Carriage Monitor and any other tracking session. Select Connect to V32. Confirm the screen says Connected and shows the board address. The firmware reports raw Hall and power ADC counts, not volts. Until calibrated, direction is shown as encoder polarity.

1. With the carriage stationary near the middle, record the baseline.
2. Pass the left sensor. Align a repeatable reference on the carriage with needle 1 and mark it.
3. Move right to needle 200 using the same reference. Mark that position.
4. Move left to needle 1 and confirm. The wizard checks for opposite directions and comparable travel. It uses 199 intervals between 200 needles.
5. Pass the right sensor and check the readings. Review both Hall changes and the outbound and return edge counts. Only save repeatable measurements. If unsure, reset and repeat.
6. Align at needle 1 and choose Zero here. The marker shows an estimate based on the encoder. Re-zero after reconnecting. The separate full-travel rehearsal includes margins, so measure its complete pass separately.

The initial software checks require at least 64 raw counts of change per Hall sensor and return travel within 1% or two edges, whichever is larger. These are provisional checks, not factory specifications. Unexpected reversals, missing responses or encoder errors require investigation. USER resets the wizard. Stop ends virtual testing only.

Saved measurements live in work/kh910-calibration.json on the desktop. Both apps read that profile on connection. Demo values never overwrite it. Timestamped virtual results and faults are in work/kh910-virtual-tests.jsonl. Each entry distinguishes demo data from board data.

## Firmware

V32 was installed over Wi-Fi and verified after a restart. All 16 virtual channels and 32 pattern rows passed. Sensor calibration remains pending. V31 remains compatible with ordinary transfers and carriage rehearsal. V30 is preserved in slot 0, and the desktop retains the verified V31 and V32 images. The firmware checker verifies all three images and identifies the running version. Normal updates use the V30 recovery slot as the starting point and install into slot 1 over Wi-Fi. No USB updates.

For V30, run Return to V30 WiFi.cmd. For V31, first return to V30, wait at least 30 seconds after boot, then run Install V31 WiFi.cmd. Use Check firmware.cmd to confirm the running version.

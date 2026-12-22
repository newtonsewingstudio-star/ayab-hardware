# KH910 Rev B • V31 Wi-Fi rehearsal

This is the persistent rehearsal firmware for the original Rev B board. It contains no solenoid driver, MCP writes or physical knitting mode. All reported selections are virtual needle indices. No physical solenoid assignment, selector timing or Hall threshold has been calibrated.

## Check and recovery

Use the launchers in C:\AYAB-V30-WIFI-RECOVERY. Close Carriage Monitor first so UDP 49106 is free. Keep the machine disconnected from the actuators. Leave the board powered throughout an update.

- **Check firmware.cmd** checks both images and partition tables, then verifies board identity, the running slot and the authenticated simulator endpoint.
- **Return to V30 WiFi.cmd** requests an authenticated switch to the verified V30 recovery image in slot 0. V30 then stays selected until V31 is installed again.
- **Install V31 WiFi.cmd** installs the permanent V31 image over Wi-Fi from V30 after at least 30 seconds of uptime. Wait for confirmation that V31 is the default and V30 recovery is verified. A normal restart keeps V31 selected.
- To protect the V30 slot, V31 accepts the authenticated recovery command and does not accept direct uploads while that slot is intact. For future Wi-Fi firmware installations, first return to V30. Keep the checked images and recovery tool together.
- If contact is lost during a transfer, run Check firmware before retrying. The firmware check requires network access to the board.

The verified backup is in work/V30-frozen. Keep this directory private. Original V30 firmware SHA-256 is d707f4ebb058ccddf6290a2c7047cea77a48b8db440875f30680c380cfe47060. Do not substitute the different firmware.bin at the project root. The V31 build is in V31/.pio/build/v31_wifi. The approved build hashes are pinned in trial_wifi.py. Keep the V30 network identifiers for discovery and existing telemetry compatibility.

## Rehearsal after sensor hookup

1. Open a short, asymmetric pattern in Studio. Select Advanced Mode and Carriage · V31 on desktop, or V31 · Carriage rehearsal in the paired tablet editor. Use one client at a time.
2. Begin stationary on the left. Select Measure and wait for Measuring. Traverse once to the right, stop at the intended endpoint and select Stop. Note the edge count and polarity. Repeat to check consistency.
3. Return to the same left endpoint with tracking stopped. Select Track chart and wait for Tracking. Use the same endpoints. The first pass moves right and reads the bottom chart row. The next travels left. Centered chart selections are shown on the 200-position strip. The orange marker estimates travel across the full measured distance, including any margins. Hall values are raw measurements.
4. Stop ends the virtual job. The board USER button also stops active tracking. Encoder errors, a premature reversal, overtravel, 30 seconds without motion or 2.5 seconds without polling stop the virtual tracker. A closed session discards the job. Return to the left and start again after any fault.

These controls stop software rehearsal only. They are not a hardware emergency stop. Physical knitting remains disabled.

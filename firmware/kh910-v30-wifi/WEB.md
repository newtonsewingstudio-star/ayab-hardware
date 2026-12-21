# Stitch Studio on a tablet

Start Stitch Web.cmd on the configured Windows PC. Scan the QR from the
desktop-only pairing page at http://127.0.0.1:8765/pair with a tablet on
the same trusted Wi-Fi. Leave the PC awake. Use the new QR after an IP
change. The separate desktop editor can stay open. Avoid simultaneous
transfers. The receiver supports one client at a time.

Choose File → Stitch World library. Search by number, select a book,
favorite a design or open the source preview. Pick the colors to represent
selected stitches and set horizontal and vertical repeats. A one-column
repeat requires at least two copies. The result is a two-tone mask.
This is not a machine instruction book. Lace, tuck, weaving and color
changes require additional technique information. Simulate → Send over
Wi-Fi checks the masks against the paired ESP32. Outputs stay disabled.

The current draft and favorites stay in this browser. Save .stitch to
keep a named design or move it to the desktop. Download offline editor
saves the editing page for browsers that open local HTML. Library access
and transfers require the LAN server. Tablet HTTP is not a secure context
for offline service workers. No cloud service or public tunnel is used.

The site listens on loopback and the active private IPv4 interface on
port 8765. Clients must be on the same /24. The library and editor are
available to this subnet. A pairing token is required for simulation.
HTTP is not encrypted. Keep QR images and work/studio-pair.key private.
Use only on a trusted network. Never forward this port. To revoke tablet
access, stop the bridge, retire that pairing file, and restart.

Setup on another PC requires the existing desktop simulation project,
its private simulation key and Python dependencies plus waitress 3.0.2
and qrcode 8.3.1. Run python catalog.py PATH_TO_LOCAL_AYAB_PATTERNS
then python web_bridge.py. Source data comes from
[AYAB Patterns](https://github.com/AllYarnsAreBeautiful/ayab-patterns/tree/5a235e6cefcf68d59d1a469a6f98c6775c0a2607)
using StitchWorld, StitchWorld2, StitchWorld3 and StitchWorldExtras.
The generated collection stays local. The importer verifies every palette
index against the decoded source pixels. No scanned book data is used.

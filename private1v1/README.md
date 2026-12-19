## Two phones on one trusted Wi-Fi

Download the whole branch as a ZIP and extract it on a computer with Python 3.11+ and internet access. On Windows double-click private1v1/Host-Windows.cmd. On macOS or Linux run python3 private1v1/host.py. This creates an isolated .lan-env and installs websockets 16.0. Keep the computer awake. Use private network access only. Do not forward ports.

Open the printed http address on both phones in landscape. Create a match, then enter the displayed room code on phone two. Swipe the bottom shop horizontally for more units. Compare the Check values after the match. Close the terminal to stop. If neither phone loads, check the devices share a LAN, the host selected the correct network adapter, and guest Wi-Fi isolation is off on your trusted home network. The launcher uses the default network route.

# Private 1v1 experiment

Run in a SKYJINN checkout using Python 3.11+ with websockets==16.0 installed.
Run python private1v1/check.py to exercise the relay, then python private1v1/server.py.
Open http://127.0.0.1:8765/ in two landscape browser windows. Create in one and enter the code in the other. For trusted LAN testing set BIND to the computer's LAN IP and open that IP on both phones using port 8765. Keep this development server off the public internet.

Test Djinn (left) versus Verdant (right) on Dunes. Scroll the bottom strip to buy units, upgrade with ↑ or buy income. Each side starts at 300 gold. Verify each side spends only its own gold, rotate one device, and check both finish with the same result. Verify disconnect ends the session. Reload for another room.

The server injects client.js into the game closure in memory. The regular game stays unchanged. Both browsers submit their previous checkpoint and actions before each six-tick batch. The server assigns seats and checks agreement. A missing batch times out after 30 seconds. Slow clients stall both players. The server trusts clients, the fingerprint covers selected state only, and there is no reconnect, ranked validation, wish/shield control or faction picker. This is a two-window development test. Do not deploy as a public service.

Optional browser smoke test while server.py runs on localhost: install Playwright for Python and its Chromium binary, then run python private1v1/browser_check.py.

Run python private1v1/full_check.py with Node and websockets installed. Two independent Node processes load index.html using the stub DOM from tools/detcheck.js. They use the real WebSocket relay and battle functions, with scripted orders and accelerated timing. This exercises neither client.js nor browser rendering. The browser test now runs through the final result. Set REALTIME=1 for normal pacing or CHROMIUM to override the Playwright binary.

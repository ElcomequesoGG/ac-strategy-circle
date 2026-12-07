# Assetto Corsa Strategy Circle

## Usage

Strategist PC, '''strategy_server.py''' plus '''index.html''': a standard-library Python server that serves the circle display. It has a Relative to us view (us at 12 o'clock) and a Track position view. Pit-lane cars sit on an inner ring, lapped cars get a dashed outline, and the sidebar shows gaps and pit-stop counts.

Game PC, StrategyCircle/: the Lua app that posts every car's state to the server.

To try it:

1. Run python strategy_server.py --simulate and open http://localhost:8765. No AC needed.
2. Set static IPs on the ethernet link, for example 192.168.50.1 and .2.
3. Allow inbound TCP 8765 in the strategist PC's firewall.
4. Copy StrategyCircle/ to assettocorsa/apps/lua/ on the sim PC and set SERVER_URL in the .lua file.
5. Run the server without --simulate.

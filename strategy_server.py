#!/usr/bin/env python3
"""Strategy circle - strategist-PC side. Python 3.8+, standard library only.
   python strategy_server.py             # wait for the Lua app on the game PC
   python strategy_server.py --simulate  # fake 20-car race, no AC needed
Then open http://localhost:8765 (or http://<this-PC-ip>:8765 from another machine)."""
import argparse, json, os, random, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = threading.Lock()
STATE = {"cars": [], "trackLen": 0, "me": 0, "rx": 0.0}
PIT, STOPS = {}, {}

def ingest(d):
    with LOCK:
        for c in d["cars"]:
            i, p = c["i"], bool(c.get("pit"))
            if p and not PIT.get(i):
                STOPS[i] = STOPS.get(i, 0) + 1   # rising edge = pit-lane entry
            PIT[i] = p
        STATE.update(cars=d["cars"], trackLen=d.get("trackLen", 0), me=d.get("me", 0), rx=time.time())

def simulate():
    L, rnd = 4300.0, random.Random(7)
    cars = [dict(i=i, n="Team %02d" % (i + 1), d=L - i * 40.0, v=rnd.uniform(50, 55),
                 pit=rnd.choice((4, 5, 6)), done=False, hold=0.0) for i in range(20)]
    last = time.time()
    while True:
        time.sleep(0.1)
        now = time.time(); dt, last = now - last, now
        out = []
        for c in cars:
            s, lap = (c["d"] % L) / L, int(c["d"] // L)
            inpit = (s > 0.95 or s < 0.03) and lap + (s > 0.5) == c["pit"]
            if inpit and not c["done"]:
                c["done"], c["hold"] = True, 6.0
            v = c["v"] + rnd.uniform(-1, 1)
            if c["hold"] > 0: c["hold"] -= dt; v = 0.0
            elif inpit: v = 22.0
            c["d"] += v * dt
            out.append(dict(i=c["i"], n=c["n"], s=round((c["d"] % L) / L, 5), l=int(c["d"] // L),
                            pit=int(inpit), b=int(L / c["v"] * 1000)))
        ingest({"trackLen": L, "me": 9, "cars": out})

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/state"):
            with LOCK:
                s = dict(STATE, stops=dict(STOPS))
            s["age"] = round(time.time() - s.pop("rx"), 2) if STATE["rx"] else None
            self._send(200, json.dumps(s))
        elif self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, "{}")
    def do_POST(self):
        try:
            if self.path == "/ingest":
                ingest(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)))))
            elif self.path == "/reset":
                with LOCK: STOPS.clear(); PIT.clear()
            else:
                return self._send(404, "{}")
            self._send(200, '{"ok":1}')
        except Exception as e:
            self._send(400, json.dumps({"error": str(e)}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--simulate", action="store_true")
    a = ap.parse_args()
    if a.simulate:
        threading.Thread(target=simulate, daemon=True).start()
    try: ip = socket.gethostbyname(socket.gethostname())
    except OSError: ip = "<this-PC-ip>"
    print("Strategy circle: http://localhost:%d  (LAN: http://%s:%d)" % (a.port, ip, a.port))
    ThreadingHTTPServer(("0.0.0.0", a.port), H).serve_forever()

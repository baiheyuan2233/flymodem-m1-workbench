# -*- coding: utf-8 -*-
"""Wait for device Web port to open, then immediately launch 12 flood workers + monitor."""
import sys, time, re, threading, socket
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess

def port_open():
    try:
        so = socket.create_connection(("192.168.0.1", 80), timeout=0.25); so.close(); return True
    except Exception:
        return False

def snap(s):
    st = s.get("status1")
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    return (g("sys_mode"), g("wan_link_status"), g("network_name"), g("ipv4") or g("ip"), g("run_minutes") + "m" + g("run_seconds") + "s", fly)

def fmt(t):
    if t is None: return "DOWN"
    return f"mode={t[0]} link={t[1]} net={t[2]!r} ip={t[3]} run={t[4]} fly={t[5]}"

stop = threading.Event(); cnt = {"n": 0, "e": 0, "sess": 0}
def worker():
    s = None
    while not stop.is_set():
        if s is None:
            try:
                s = Sess(); cnt["sess"] += 1
            except Exception:
                time.sleep(0.1); continue
        try:
            s.raw("/m_getSatae?method=fm_get_fly_card"); cnt["n"] += 1
        except Exception:
            cnt["e"] += 1; s = None
            time.sleep(0.05)

t0 = time.time()
while time.time() - t0 < 90 and not port_open():
    time.sleep(0.1)
print(f"[{time.time()-t0:5.1f}s] port open")
# create main sess (retry)
s = None
while time.time() - t0 < 100:
    try:
        s = Sess(); d = snap(s); break
    except Exception:
        s = None; time.sleep(0.15)
if s is None:
    print("no sess"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB UP {fmt(d)}")
for i in range(12):
    threading.Thread(target=worker, daemon=True).start()
print(f"[{time.time()-t0:5.1f}s] 12 worker threads launched")
while time.time() - t0 < 150:
    time.sleep(0.25)
    try: d = snap(s)
    except Exception: d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} e={cnt['e']} sess={cnt['sess']}")
stop.set()

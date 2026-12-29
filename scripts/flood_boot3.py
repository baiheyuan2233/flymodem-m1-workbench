# -*- coding: utf-8 -*-
"""Pre-create sessions; reset; start 12 flood workers instantly when Web is back; track boot IP lifetime."""
import sys, time, re, threading, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess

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

stop = threading.Event(); go = threading.Event()
cnt = {"n": 0, "e": 0, "relogin": 0}
def worker(idx, sess):
    go.wait()
    while not stop.is_set():
        try:
            r = sess.raw("/m_getSatae?method=fm_get_fly_card")
            cnt["n"] += 1
        except Exception:
            cnt["e"] += 1
            # try relogin quickly
            try:
                sess2 = Sess(); sess = sess2; cnt["relogin"] += 1
            except Exception:
                time.sleep(0.05)

t0 = time.time()
s = Sess()
workers = []
for i in range(12):
    try:
        workers.append(Sess())
    except Exception as e:
        print("pre-sess fail", i, type(e).__name__)
print(f"[{time.time()-t0:5.1f}s] pre-created {len(workers)} worker sessions")
ths = []
for i, ws in enumerate(workers):
    th = threading.Thread(target=worker, args=(i, ws), daemon=True); th.start(); ths.append(th)

print("BEFORE:", fmt(snap(s)))
try: s.get("reset")
except Exception as e: print("reset exc", type(e).__name__)
# wait for down
down_t = None
while time.time() - t0 < 150:
    time.sleep(0.3)
    try:
        s.get("status1")
    except Exception:
        down_t = time.time() - t0
        print(f"[{down_t:5.1f}s] DOWN detected")
        break
if down_t is None:
    print("no down detected in 150s"); stop.set(); sys.exit(1)
# wait for web back
up = None
while time.time() - t0 < 240:
    try:
        s2 = Sess(); d = snap(s2)
        up = time.time() - t0
        break
    except Exception:
        time.sleep(0.15)
if up is None:
    print("web never returned"); stop.set(); sys.exit(1)
print(f"[{up:5.1f}s] WEB UP {fmt(d)}")
go.set()
print(f"[{time.time()-t0:5.1f}s] flood GO")
while time.time() - t0 < 240:
    time.sleep(0.25)
    try: d = snap(s2)
    except Exception: d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} e={cnt['e']} relogin={cnt['relogin']}")
stop.set()

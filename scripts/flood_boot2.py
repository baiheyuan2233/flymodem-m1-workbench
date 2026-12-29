# -*- coding: utf-8 -*-
"""Reset; after Web returns, launch 12 parallel AT+CSIM flood workers to keep guard's AT+CSIM timing out."""
import sys, time, re, threading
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

stop = threading.Event(); cnt = {"n": 0, "e": 0}; started = {"n": 0}
def worker(wid):
    try:
        sess = Sess()
    except Exception:
        cnt["e"] += 1; return
    started["n"] += 1
    while not stop.is_set():
        try:
            sess.raw("/m_getSatae?method=fm_get_fly_card"); cnt["n"] += 1
        except Exception:
            cnt["e"] += 1
            try: sess = Sess()
            except Exception: pass

t0 = time.time()
s0 = Sess()
try: s0.get("reset")
except Exception as e: print("reset exc", type(e).__name__)
print("reset sent")
# wait for down
down = False
while time.time() - t0 < 120:
    time.sleep(0.4)
    try:
        s0.get("status1")
    except Exception:
        down = True; break
print(f"[{time.time()-t0:5.1f}s] down={down}")
# wait for web up
s = None; d = None
while time.time() - t0 < 150:
    try:
        s = Sess(); d = snap(s); break
    except Exception:
        s = None; time.sleep(0.25)
if s is None:
    print("no web"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB BACK {fmt(d)}")
# launch workers in parallel
ths = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(12)]
for t in ths: t.start()
print(f"[{time.time()-t0:5.1f}s] workers launched (started={started['n']})")
while time.time() - t0 < 210:
    time.sleep(0.3)
    try: d = snap(s)
    except Exception: d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} err={cnt['e']} workers={started['n']}")
stop.set()

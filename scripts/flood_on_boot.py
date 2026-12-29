# -*- coding: utf-8 -*-
"""Wait for Web to come back, then immediately flood fly_card and watch boot IP."""
import sys, time, re, threading
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess

def snap(s):
    st = s.get("status1")
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    return (g("sys_mode"), g("wan_link_status"), g("network_name"), g("ipv4") or g("ip"), g("run_minutes") + "m" + g("run_seconds") + "s", g("run_seconds"), fly)

def fmt(t):
    if t is None: return "DOWN"
    return f"mode={t[0]} link={t[1]} net={t[2]!r} ip={t[3]} run={t[4]} fly={t[6]}"

stop = threading.Event(); cnt = {"n": 0, "e": 0}
def worker(sess):
    while not stop.is_set():
        try:
            sess.raw("/m_getSatae?method=fm_get_fly_card"); cnt["n"] += 1
        except Exception:
            cnt["e"] += 1

t0 = time.time()
s = None
while time.time() - t0 < 90:
    try:
        s = Sess(); d = snap(s); break
    except Exception:
        s = None; time.sleep(0.4)
if s is None:
    print("web never returned"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB BACK {fmt(d)}")
workers = []
for i in range(4):
    try:
        ws = Sess()
    except Exception as e:
        print("sess fail", e); continue
    th = threading.Thread(target=worker, args=(ws,), daemon=True); th.start(); workers.append(th)
print(f"[{time.time()-t0:5.1f}s] flood workers={len(workers)}")
print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} err={cnt['e']}")
while time.time() - t0 < 120:
    time.sleep(0.3)
    try: d = snap(s)
    except Exception: d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} err={cnt['e']}")
stop.set()

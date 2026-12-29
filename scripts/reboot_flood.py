# -*- coding: utf-8 -*-
"""Reboot (disconnectnetwork=0), then flood AT+CSIM via web fly_card calls around the guard check; watch if IP survives."""
import sys, time, re, threading, urllib.request, json
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

stop = threading.Event()
counts = {"fly": 0, "err": 0, "last": ""}

def worker(sess, wid, n=4):
    while not stop.is_set():
        try:
            r = sess.raw("/m_getSatae?method=fm_get_fly_card")
            counts["fly"] += 1
            counts["last"] = r[:80]
        except Exception:
            counts["err"] += 1

def snap(s):
    try: st = s.get("status1")
    except Exception: return None
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    return {"mode": g("sys_mode"), "link": g("wan_link_status"), "net": g("network_name"), "ip": g("ipv4") or g("ip"),
            "run": g("run_minutes") + "m" + g("run_seconds") + "s", "fly": fly, "run_s": g("run_seconds")}

def fmt(d):
    if d is None: return "DOWN"
    return f"mode={d['mode']} link={d['link']} net={d['net']!r} ip={d['ip']} run={d['run']} fly={d['fly']}"

s = Sess()
w = s.get("wan")
print("store: disc=", re.search(r"<disconnectnetwork>(\d+)</disconnectnetwork>", w).group(1),
      "auto_apn=", re.search(r"<auto_apn>(\d+)</auto_apn>", w).group(1))
print("BEFORE:", fmt(snap(s)))
print("RESET...")
try: s.get("reset")
except Exception as e: print("reset exc", type(e).__name__)
t0 = time.time()
s2 = None
while time.time() - t0 < 120:
    time.sleep(0.5)
    try:
        s2 = Sess()
        d = snap(s2)
        if d and d["run_s"] != "":
            break
    except Exception:
        s2 = None
if s2 is None:
    print("no web"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB UP: {fmt(d)}")
# start flood as soon as web is up
workers = []
for i in range(4):
    try:
        ws = Sess()
    except Exception as e:
        print("worker sess fail", e); continue
    th = threading.Thread(target=worker, args=(ws, i), daemon=True)
    th.start(); workers.append(th)
print("flood started with", len(workers), "workers")
last_print = 0
while time.time() - t0 < 110:
    time.sleep(0.35)
    try:
        d = snap(s2)
    except Exception:
        d = None
    ip = d["ip"] if d else ""
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | fly_calls={counts['fly']} errs={counts['err']} last={counts['last'][:40]!r}")
stop.set()
print("DONE counts", counts)

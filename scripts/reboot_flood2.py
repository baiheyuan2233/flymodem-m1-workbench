# -*- coding: utf-8 -*-
"""Restore band auto; reset; start AT+CSIM flooding as soon as Web is back; watch if boot-time IP survives."""
import sys, time, re, threading, urllib.request, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post_wan(s, inner):
    body = '<?xml version="1.0" encoding="US-ASCII"?><RGW>' + inner + '</RGW>'
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    try:
        with s.op.open(req, timeout=10) as r:
            return r.status, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, 0
    except Exception as e:
        return -1, str(e)[:60]

def snap(s):
    st = s.get("status1")
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    return {"mode": g("sys_mode"), "link": g("wan_link_status"), "net": g("network_name"), "ip": g("ipv4") or g("ip"),
            "run": g("run_minutes") + "m" + g("run_seconds") + "s", "run_s": g("run_seconds"), "fly": s.raw("/m_getSatae?method=fm_get_fly_card")}

def fmt(d):
    if d is None: return "DOWN"
    return f"mode={d['mode']} link={d['link']} net={d['net']!r} ip={d['ip']} run={d['run']} fly={d['fly']}"

stop = threading.Event()
cnt = {"n": 0, "e": 0}

def worker(sess):
    while not stop.is_set():
        try:
            sess.raw("/m_getSatae?method=fm_get_fly_card")
            cnt["n"] += 1
        except Exception:
            cnt["e"] += 1

s = Sess()
print("restore band:", post_wan(s, "<wan><cellular><Prefer_Band_Action>1</Prefer_Band_Action><Prefer_Band>0</Prefer_Band></cellular></wan>"))
time.sleep(0.5)
w = s.get("wan")
print("band=", re.search(r"<Prefer_Band>([^<]*)</Prefer_Band>", w).group(1),
      "disc=", re.search(r"<disconnectnetwork>([^<]*)</disconnectnetwork>", w).group(1),
      "auto_apn=", re.search(r"<auto_apn>([^<]*)</auto_apn>", w).group(1))
print("BEFORE:", fmt(snap(s)))
t0 = time.time()
try: s.get("reset")
except Exception as e: print("reset exc", type(e).__name__)
time.sleep(0.5)
# wait for reset to take effect (connection errors)
down = False
for i in range(60):
    time.sleep(0.4)
    try:
        d = snap(s)
        if down:
            print(f"[{time.time()-t0:5.1f}s] back? {fmt(d)}"); break
    except Exception:
        down = True
        print(f"[{time.time()-t0:5.1f}s] connection lost (reboot begins)")
if not down:
    print("no reboot detected")
    sys.exit(1)
# now wait for web to return with a fresh Sess
s2 = None
while time.time() - t0 < 90:
    try:
        s2 = Sess()
        d = snap(s2)
        break
    except Exception:
        s2 = None
        time.sleep(0.25)
if s2 is None:
    print("web not back"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB BACK: {fmt(d)}")
# Start flood immediately: 1 worker uses s2? no, create own sessions quickly
workers = []
for i in range(4):
    try:
        ws = Sess()
    except Exception as e:
        print("sess fail", e); continue
    th = threading.Thread(target=worker, args=(ws,), daemon=True); th.start(); workers.append(th)
print(f"[{time.time()-t0:5.1f}s] flood workers={len(workers)}")
d = snap(s2); print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} errs={cnt['e']}")
while time.time() - t0 < 135:
    time.sleep(0.3)
    try:
        d = snap(s2)
    except Exception:
        d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} errs={cnt['e']}")
stop.set()

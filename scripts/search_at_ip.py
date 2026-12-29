# -*- coding: utf-8 -*-
"""Wait for Web, poll status; when an IP appears, POST search_network and log result (runs alongside flood_wait)."""
import sys, time, re, socket, urllib.request, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def port_open():
    try:
        so = socket.create_connection(("192.168.0.1", 80), timeout=0.25); so.close(); return True
    except Exception: return False

t0 = time.time()
while time.time() - t0 < 60 and not port_open():
    time.sleep(0.05)
print(f"[{time.time()-t0:4.1f}s] port open")
s = None
while time.time() - t0 < 90:
    try:
        s = Sess(); break
    except Exception: time.sleep(0.1)
if s is None: sys.exit(1)
ip = ""
for i in range(80):
    try:
        st = s.get("status1")
        m = re.search(r"<ipv4>([^<]*)</ipv4>", st); ip = m.group(1) if m else ""
        r = re.search(r"<run_minutes>([^<]*)</run_minutes>.*?<run_seconds>([^<]*)</run_seconds>", st, re.S)
        print(f"[{time.time()-t0:4.1f}s] ip={ip!r} run={r.group(1) if r else '?'}m{r.group(2) if r else '?'}s")
        if ip and ip not in ("NA", ""):
            break
    except Exception as e:
        print("poll err", type(e).__name__)
    time.sleep(0.15)
if not ip or ip == "NA":
    print("no IP seen"); sys.exit(0)
body = '<?xml version="1.0" encoding="US-ASCII"?><RGW><wan><cellular><search_network>1</search_network></cellular></wan></RGW>'
req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode(),
    headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
print(f"[{time.time()-t0:4.1f}s] sending search_network POST")
try:
    with s.op.open(req, timeout=100) as r:
        print(f"[{time.time()-t0:4.1f}s] search POST HTTP {r.status} len={len(r.read())}")
except Exception as e:
    print(f"[{time.time()-t0:4.1f}s] search POST exc {type(e).__name__}: {str(e)[:100]}")
# keep watching IP via a fresh session
try:
    s2 = Sess()
    for i in range(60):
        time.sleep(0.5)
        try:
            st = s2.get("status1"); ip2 = re.search(r"<ipv4>([^<]*)</ipv4>", st).group(1) if re.search(r"<ipv4>([^<]*)</ipv4>", st) else ""
            fly = s2.raw("/m_getSatae?method=fm_get_fly_card")
            print(f"[{time.time()-t0:4.1f}s] after search: ip={ip2!r} fly={fly}")
        except Exception as e:
            print(f"[{time.time()-t0:4.1f}s] after search err {type(e).__name__}")
except Exception as e:
    print("post-search monitor err", e)

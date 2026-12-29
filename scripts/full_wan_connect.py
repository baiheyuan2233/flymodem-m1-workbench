# -*- coding: utf-8 -*-
"""Reboot, then (inside the guard's post-cut sleep window) trigger WAN connect via full wan XML and watch."""
import sys, time, re, json, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post_wan(s, body):
    d = body.encode("utf-8")
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=d,
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    with s.op.open(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")

def snap(s):
    try:
        st = s.get("status1")
    except Exception as e:
        return None
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    d = {k: g(k) for k in ["sys_mode", "wan_link_status", "network_name", "MSISDN", "ipv4", "ip", "auto_apn", "sim_status", "rssi", "run_seconds", "run_minutes"]}
    try: d["fly"] = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception as e: d["fly"] = "ERR"
    try: d["op"] = s.raw("/m_getSatae?method=fm_get_support_operator")
    except Exception as e: d["op"] = "ERR"
    return d

def fmt(d):
    if d is None: return "DOWN"
    return (f"mode={d['sys_mode']} link={d['wan_link_status']} net={d['network_name']!r} msisdn={d['MSISDN']!r} "
            f"ip={d['ipv4'] or d['ip']} auto_apn={d['auto_apn']} run={d['run_minutes']}m{d['run_seconds']}s "
            f"fly={d['fly']} op={d['op']}")

s = Sess()
wan = s.get("wan")
open(r"D:\AI_Workspace\飞猫m1\artifacts\wan_before_reboot_connect.xml", "w", encoding="utf-8").write(wan)
print("BEFORE:", fmt(snap(s)))
# build two bodies
def mod(xml, disconnect):
    x = re.sub(r"<disconnectnetwork_action>\d+</disconnectnetwork_action>", "<disconnectnetwork_action>1</disconnectnetwork_action>", xml)
    x = re.sub(r"<disconnectnetwork>\d+</disconnectnetwork>", f"<disconnectnetwork>{disconnect}</disconnectnetwork>", x)
    return x
body_disc = mod(wan, 1)
body_conn = mod(wan, 0)

print("Rebooting...")
try: s.get("reset")
except Exception as e: print("reset exc (expected):", type(e).__name__)
t0 = time.time()
s2 = None
while time.time() - t0 < 150:
    time.sleep(1.0)
    try:
        s2 = Sess()
        break
    except Exception:
        pass
if s2 is None:
    print("Web did not come back"); sys.exit(1)
tb = time.time() - t0
print(f"WEB BACK after {tb:.1f}s")
# try disconnect then connect quickly
for label, body in [("DISCONNECT", body_disc), ("CONNECT", body_conn)]:
    try:
        r = post_wan(s2, body)
        ok = "method" in r or "<RGW>" in r
        print(f"POST {label}: len={len(r)} ok={ok}")
    except Exception as e:
        print(f"POST {label} ERR: {type(e).__name__} {str(e)[:100]}")
        try: s2 = Sess()
        except Exception: pass
    time.sleep(1.5)
    print(f"  after {label}: {fmt(snap(s2))}")
# now watch
for i in range(150):
    time.sleep(0.8)
    d = snap(s2)
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)}")
    if d and (d.get("ipv4") not in ("", "NA", "0.0.0.0") or d.get("ip") not in ("", "NA", "0.0.0.0")):
        print("*** GOT IP ***")
        for j in range(20):
            time.sleep(1)
            print(f"[{time.time()-t0:5.1f}s] {fmt(snap(s2))}")
        break

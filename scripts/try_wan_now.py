# -*- coding: utf-8 -*-
"""Try to trigger WAN connect via full wan XML now (inside guard sleep window)."""
import sys, time, re, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post_wan(s, body):
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    with s.op.open(req, timeout=15) as r:
        return r.read().decode("utf-8", "replace")

def snap(s):
    try: st = s.get("status1")
    except Exception as e: return None
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    d = {k: g(k) for k in ["sys_mode", "wan_link_status", "network_name", "MSISDN", "ipv4", "ip", "auto_apn", "run_seconds", "run_minutes"]}
    try: d["fly"] = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: d["fly"] = "ERR"
    try: d["op"] = s.raw("/m_getSatae?method=fm_get_support_operator")
    except Exception: d["op"] = "ERR"
    return d

def fmt(d):
    if d is None: return "DOWN"
    return (f"mode={d['sys_mode']} link={d['wan_link_status']} net={d['network_name']!r} ip={d['ipv4'] or d['ip']} "
            f"auto_apn={d['auto_apn']} run={d['run_minutes']}m{d['run_seconds']}s fly={d['fly']} op={d['op']}")

s = Sess()
print("NOW:", fmt(snap(s)))
wan = s.get("wan")
open(r"D:\AI_Workspace\飞猫m1\artifacts\wan_at_try.xml", "w", encoding="utf-8").write(wan)
print("wan fields:", {k: (re.search(rf"<{k}>([^<]*)</{k}>", wan).group(1) if re.search(rf"<{k}>([^<]*)</{k}>", wan) else None) for k in ["disconnectnetwork_action","disconnectnetwork","auto_apn","auto_apn_action","connect_mode","Engineering_mode"]})

def mod(xml, disc=None, auto=None, eng=None):
    x = xml
    if disc is not None:
        x = re.sub(r"<disconnectnetwork_action>\d+</disconnectnetwork_action>", "<disconnectnetwork_action>1</disconnectnetwork_action>", x)
        x = re.sub(r"<disconnectnetwork>\d+</disconnectnetwork>", f"<disconnectnetwork>{disc}</disconnectnetwork>", x)
    if auto is not None:
        x = re.sub(r"<auto_apn>\d+</auto_apn>", f"<auto_apn>{auto}</auto_apn>", x, count=1)
        x = re.sub(r"<auto_apn_action>\d+</auto_apn_action>", "<auto_apn_action>1</auto_apn_action>", x, count=1)
    if eng is not None:
        x = re.sub(r"<Engineering_mode>\d+</Engineering_mode>", f"<Engineering_mode>{eng}</Engineering_mode>", x)
    return x

t0 = time.time()
def try_post(label, xml):
    try:
        r = post_wan(s, xml)
        print(f"[{time.time()-t0:5.1f}s] POST {label}: len={len(r)} head={r[:120]!r}")
    except Exception as e:
        print(f"[{time.time()-t0:5.1f}s] POST {label} ERR: {type(e).__name__} {str(e)[:120]}")
    time.sleep(0.4)
    print(f"[{time.time()-t0:5.1f}s] {fmt(snap(s))}")

# step 1: toggle disconnect=1 then connect=0 using action
try_post("disc=1", mod(wan, disc=1))
time.sleep(2.0); print(f"[{time.time()-t0:5.1f}s] after disc=1+2s: {fmt(snap(s))}")
try_post("conn=0", mod(wan, disc=0))
# observe 25s
for i in range(30):
    time.sleep(0.8)
    print(f"[{time.time()-t0:5.1f}s] {fmt(snap(s))}")
# if still no IP, try auto_apn + connect
print("---- try auto_apn=1 + connect")
try_post("auto+conn", mod(wan, disc=0, auto=1))
for i in range(25):
    time.sleep(0.8)
    print(f"[{time.time()-t0:5.1f}s] {fmt(snap(s))}")

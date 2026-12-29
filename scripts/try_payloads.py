# -*- coding: utf-8 -*-
"""Try several wan payload shapes to trigger wan_cellular_start_cm / CFUN=1."""
import sys, time, re, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post(s, body):
    if not body.startswith("<?xml"):
        body = '<?xml version="1.0" encoding="US-ASCII"?>' + body
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    try:
        with s.op.open(req, timeout=12) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}"

def snap(s):
    try: st = s.get("status1")
    except Exception: return None
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    try: op = s.raw("/m_getSatae?method=fm_get_support_operator")
    except Exception: op = "ERR"
    return (f"mode={g('sys_mode')} link={g('wan_link_status')} net={g('network_name')!r} ip={g('ipv4') or g('ip')} "
            f"run={g('run_minutes')}m{g('run_seconds')}s fly={fly} op={op}")

s = Sess()
print("START:", snap(s))
wan = s.get("wan")
item = re.search(r"<pdp_supported_list>.*?</pdp_supported_list>", wan, re.S)
item = item.group(0) if item else ""
full_conn = re.sub(r"<disconnectnetwork_action>\d+</disconnectnetwork_action>", "<disconnectnetwork_action>1</disconnectnetwork_action>", wan)
full_conn = re.sub(r"<disconnectnetwork>\d+</disconnectnetwork>", "<disconnectnetwork>0</disconnectnetwork>", full_conn)
payloads = [
 ("full_wan_connect", full_conn),
 ("auto_apn+action", "<RGW><wan><auto_apn>1</auto_apn><auto_apn_action>1</auto_apn_action></wan></RGW>"),
 ("apn_form", "<RGW><wan><auto_apn>1</auto_apn><auto_apn_check>1</auto_apn_check><cellular>" + item + "</cellular></wan></RGW>"),
 ("disconnect_action_0", "<RGW><wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan></RGW>"),
 ("connect_disconnect", "<RGW><wan><connect_disconnect>cellular</connect_disconnect><proto>cellular</proto><connect_mode>0</connect_mode></wan></RGW>"),
]
for name, body in payloads:
    st, r = post(s, body)
    print(f"\n=== POST {name}: HTTP {st} len={len(r)} head={r[:100]!r}")
    t0 = time.time(); hit = False
    for i in range(16):
        time.sleep(0.6)
        cur = snap(s)
        print(f"  [{time.time()-t0:4.1f}s] {cur}")
        if cur and "fly={\"Code\":200,\"data\":\"error\"}" not in cur:
            print("  *** fly changed! ***"); hit = True; break
        if cur and "ip=NA" not in cur and "ip=" in cur and not re.search(r"ip=(NA|\s)", cur):
            hit = True; break
    if hit:
        for i in range(10):
            time.sleep(0.8); print("  +", snap(s))
        break

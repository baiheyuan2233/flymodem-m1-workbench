# -*- coding: utf-8 -*-
"""Try to bring the radio/data up via Web WAN actions and watch for AT/dialer activity."""
import sys, time, re, json
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post(s, f, xml):
    body = f'<?xml version="1.0" encoding="US-ASCII"?><RGW>{xml}</RGW>'.encode("utf-8")
    import urllib.request
    req = urllib.request.Request(BASE + f"/xml_action.cgi?method=set&module=duster&file={f}", data=body,
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    with s.op.open(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")

def snapshot(s):
    try:
        st = s.get("status1")
    except Exception as e:
        return f"status ERR {type(e).__name__}"
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st)
        return m.group(1) if m else ""
    try:
        fc = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception as e:
        fc = f"ERR:{type(e).__name__}"
    try:
        op = s.raw("/m_getSatae?method=fm_get_support_operator")
    except Exception as e:
        op = f"ERR:{type(e).__name__}"
    return f"mode={g('sys_mode')} link={g('wan_link_status')} net={g('network_name')} ip={g('ipv4') or g('ip')} iccid={g('ICCID')[:8]} auto_apn={g('auto_apn')} | fly={fc} | op={op}"

s = Sess()
print("BEFORE:", snapshot(s))
mode = sys.argv[1] if len(sys.argv) > 1 else "connect"
if mode == "connect":
    xml = "<wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan>"
elif mode == "connect_apn":
    xml = "<wan><auto_apn>1</auto_apn><auto_apn_action>1</auto_apn_action><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan>"
elif mode == "disconnect":
    xml = "<wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>1</disconnectnetwork></cellular></wan>"
else:
    xml = mode
print("POST:", xml)
try:
    r = post(s, "wan", xml)
    print("RESP:", r[:400].replace("\n", " "))
except Exception as e:
    print("POST ERR:", e)
t0 = time.time()
for i in range(45):
    time.sleep(0.8)
    print(f"[{time.time()-t0:4.1f}s] {snapshot(s)}")

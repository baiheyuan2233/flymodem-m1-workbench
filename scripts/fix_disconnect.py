# -*- coding: utf-8 -*-
import sys, re, time, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

s = Sess()
KEYS = ["disconnectnetwork_action", "disconnectnetwork", "auto_apn", "auto_apn_action", "connect_mode",
        "version_flag", "version_flag_action", "Engineering_mode", "auto_switch", "auto_switch_action",
        "Prefer_Band", "Prefer_Band_Action", "NW_mode", "NW_mode_action"]

def fields():
    w = s.get("wan")
    return {k: (re.search(rf"<{k}>([^<]*)</{k}>", w).group(1) if re.search(rf"<{k}>([^<]*)</{k}>", w) else None) for k in KEYS}

def post(inner):
    body = '<?xml version="1.0" encoding="US-ASCII"?><RGW>' + inner + '</RGW>'
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    with s.op.open(req, timeout=12) as r:
        return r.status, r.read().decode("utf-8", "replace")[:160]

print("BEFORE", fields())
print(post("<wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan>"))
time.sleep(1)
print("AFTER", fields())
st = s.get("status1")
for t in ["run_minutes", "run_seconds", "wan_link_status", "network_name", "ipv4"]:
    m = re.search(rf"<{t}>([^<]*)</{t}>", st)
    print(t, m.group(1) if m else None)
print("fly", s.raw("/m_getSatae?method=fm_get_fly_card"))

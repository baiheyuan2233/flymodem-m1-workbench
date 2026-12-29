# -*- coding: utf-8 -*-
"""Battery of Web wan action payloads; watch for radio restore (fly flips, net/IP appears)."""
import sys, time, re, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post_wan(s, inner):
    body = '<?xml version="1.0" encoding="US-ASCII"?><RGW>' + inner + '</RGW>'
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    try:
        with s.op.open(req, timeout=12) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:160]
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}"

def snap(s):
    try: st = s.get("status1")
    except Exception: return None
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    return (g("sys_mode"), g("wan_link_status"), g("network_name"), g("ipv4") or g("ip"), g("run_minutes") + "m" + g("run_seconds") + "s", fly)

s = Sess()
print("START:", snap(s))
tests = [
 ("disc=1", "<wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>1</disconnectnetwork></cellular></wan>"),
 ("auto_switch", "<wan><auto_switch>1</auto_switch><auto_switch_action>1</auto_switch_action></wan>"),
 ("Prefer_Band3", "<wan><cellular><Prefer_Band_Action>1</Prefer_Band_Action><Prefer_Band>3</Prefer_Band></cellular></wan>"),
 ("NW_mode2", "<wan><cellular><NW_mode_action>1</NW_mode_action><NW_mode>2</NW_mode></cellular></wan>"),
 ("prefer_mode0", "<wan><cellular><prefer_mode_action>1</prefer_mode_action><prefer_mode>0</prefer_mode></cellular></wan>"),
 ("manual_net", "<wan><cellular><manual_network_start>1</manual_network_start><network_param>30</network_param><network_param_action>1</network_param_action></cellular></wan>"),
 ("search_network", "<wan><cellular><search_network>1</search_network></cellular></wan>"),
 ("auto_network", "<wan><cellular><auto_network_action>1</auto_network_action><auto_network>0</auto_network></cellular></wan>"),
 ("version_flag", "<wan><version_flag>2</version_flag><version_flag_action>1</version_flag_action></wan>"),
 ("auto_apn_plain", "<wan><auto_apn>1</auto_apn><auto_apn_check>1</auto_apn_check></wan>"),
 ("conn=0_after", "<wan><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan>"),
 ("conn_mode1", "<wan><connect_mode>1</connect_mode></wan>"),
 ("conn_mode0", "<wan><connect_mode>0</connect_mode></wan>"),
]
for name, inner in tests:
    st, r = post_wan(s, inner)
    msg = "HTTP %s" % st
    if st != 200:
        msg += " " + r[:80].replace("\n", " ")
    print(f"\n=== {name}: {msg} | body={inner[:110]}")
    t0 = time.time(); hit = False
    for i in range(12):
        time.sleep(0.45)
        cur = snap(s)
        if cur is None:
            print(f"  [{time.time()-t0:4.1f}s] DOWN"); continue
        print(f"  [{time.time()-t0:4.1f}s] mode={cur[0]} link={cur[1]} net={cur[2]!r} ip={cur[3]} run={cur[4]} fly={cur[5]}")
        if cur[5] != '{"Code":200,"data":"error"}' or (cur[3] not in ("", "NA", "0.0.0.0")):
            print("  *** RADIO CHANGE ***"); hit = True; break
    if hit:
        for i in range(12):
            time.sleep(0.8); c = snap(s)
            print("  +", c)

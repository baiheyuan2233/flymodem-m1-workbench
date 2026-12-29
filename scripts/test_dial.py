# -*- coding: utf-8 -*-
import hashlib, random, time, re, urllib.request, urllib.parse, http.cookiejar, json, sys
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def tags(body):
    out = {}
    for tag in ["version_num","wan_link_status","wan_conn_status","sys_mode","sys_submode","network_name","ICCID","ISP","ISP_name","lte_band","lte_rsrp","lte_sinr","lte_pci","ipv4","ip","gateway","dns1","auto_apn","sim_status","rssi","run_seconds","run_minutes","success","connect_disconnect","disconnectnetwork"]:
        m = re.search(rf'<{tag}>([^<]*)</{tag}>', body)
        if m: out[tag] = m.group(1)
    return out

def post(s, f, xml):
    body = f'<?xml version="1.0" encoding="US-ASCII"?><RGW>{xml}</RGW>'.encode("utf-8")
    req = urllib.request.Request(BASE + f"/xml_action.cgi?method=set&module=duster&file={f}", data=body,
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    with s.op.open(req, timeout=10) as r:
        return r.read().decode("utf-8", "replace")

s = Sess()
print("=== BEFORE ===")
st = s.get("status1")
print(json.dumps(tags(st), ensure_ascii=False, indent=1))
print("adv:", s.raw("/fm_get_device_adv_signal_info"))
print("speed:", s.raw("/fm_get_device_speed_info"))

# save current wan
wan_before = s.get("wan")
open(r"D:\AI_Workspace\飞猫m1\artifacts\wan_before_test.xml", "w", encoding="utf-8").write(wan_before)

mode = sys.argv[1] if len(sys.argv) > 1 else "dial"
if mode == "dial":
    print("\n=== POST wan: auto_apn=1, auto_apn_action=1, disconnectnetwork_action=1, disconnectnetwork=0 ===")
    try:
        r = post(s, "wan", "<wan><auto_apn>1</auto_apn><auto_apn_action>1</auto_apn_action><cellular><disconnectnetwork_action>1</disconnectnetwork_action><disconnectnetwork>0</disconnectnetwork></cellular></wan>")
        print("resp:", r[:300])
    except Exception as e:
        print("post err:", e)
elif mode == "reboot":
    print("\n=== reboot (file=reset) ===")
    try:
        print("resp:", s.get("reset")[:200])
    except Exception as e:
        print("reset err:", e)

print("\n=== POLL ===")
for i in range(25):
    time.sleep(1.5)
    try:
        st = s.get("status1")
        t = tags(st)
        try:
            adv = s.raw("/fm_get_device_adv_signal_info")
        except Exception as e:
            adv = f"ERR {e}"
        print(f"t+{(i+1)*1.5:4.1f}s: mode={t.get('sys_mode')} link={t.get('wan_link_status')} sim={t.get('sim_status')} rssi={t.get('rssi')} net={t.get('network_name')} ip={t.get('ipv4') or t.get('ip')} apn={t.get('auto_apn')} | {adv}")
    except Exception as e:
        print(f"t+{(i+1)*1.5:4.1f}s: ERR {e}")

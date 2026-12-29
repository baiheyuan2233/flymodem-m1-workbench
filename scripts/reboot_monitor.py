# -*- coding: utf-8 -*-
import sys, time, json, re, urllib.request
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def get_status(s):
    st = s.get("status1")
    d = {}
    for tag in ["version_num","wan_link_status","wan_conn_status","sys_mode","sys_submode","network_name","ICCID","ISP","ISP_name","lte_band","lte_rsrp","lte_sinr","lte_pci","ipv4","ip","auto_apn","sim_status","rssi","run_seconds","run_minutes","IMEI","MSISDN"]:
        m = re.search(rf'<{tag}>([^<]*)</{tag}>', st)
        if m: d[tag] = m.group(1)
    try:
        adv = s.raw("/fm_get_device_adv_signal_info")
    except Exception as e:
        adv = f"ERR:{e}"
    try:
        spd = s.raw("/fm_get_device_speed_info")
    except Exception as e:
        spd = f"ERR:{e}"
    return d, adv, spd

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "reboot"
    s = Sess()
    print("BEFORE:", json.dumps(get_status(s), ensure_ascii=False))
    if mode == "reboot":
        print("Sending soft reboot...")
        try:
            s.get("reset")
        except Exception as e:
            print("reset exception (expected):", type(e).__name__, str(e)[:100])
    t0 = time.time()
    for i in range(75):
        time.sleep(1.0)
        try:
            d, adv, spd = get_status(s)
            print(f"[{time.time()-t0:5.1f}s] mode={d.get('sys_mode')} sub={d.get('sys_submode')} link={d.get('wan_link_status')} sim={d.get('sim_status')} rssi={d.get('rssi')} net={d.get('network_name')} iccid={d.get('ICCID')} ip={d.get('ipv4') or d.get('ip')} run={d.get('run_seconds')} | ADV {adv} | SPD {spd}")
        except Exception as e:
            print(f"[{time.time()-t0:5.1f}s] ERR {type(e).__name__}: {str(e)[:120]}")

if __name__ == "__main__":
    main()

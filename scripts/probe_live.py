# -*- coding: utf-8 -*-
import hashlib, random, time, re, urllib.request, urllib.parse, http.cookiejar, sys, io

BASE = "http://192.168.0.1"
def md5(s): return hashlib.md5(s.encode("utf-8")).hexdigest()

class Sess:
    def __init__(self):
        cj = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
        hdr = ""
        try:
            with self.op.open(BASE + "/login.cgi", timeout=5) as r:
                hdr = r.headers.get("WWW-Authenticate", "")
        except urllib.error.HTTPError as e:
            hdr = e.headers.get("WWW-Authenticate", "")
        p = hdr.split(" ")[0]
        r = re.search(r'realm="([^"]+)"', hdr).group(1)
        n = re.search(r'nonce="([^"]+)"', hdr).group(1)
        q = re.search(r'qop="([^"]+)"', hdr).group(1)
        ha1 = md5(f"admin:{r}:admin")
        self.p, self.r, self.n, self.q, self.ha1 = p, r, n, q, ha1
        self.gn = 1
        cn = md5(f"{random.randint(0,99999)}{int(time.time()*1000)}")[:16]
        rl = md5(f"{ha1}:{n}:00000001:{cn}:{q}:{md5('GET:/cgi/protected.cgi')}")
        params = urllib.parse.urlencode({"Action":p,"userName":"admin","realm":r,"nonce":n,"response":rl,"qop":q,"cnonce":cn,"temp":"asr"})
        self.op.open(urllib.request.Request(BASE + "/login.cgi?" + params, headers={"Authorization": self.auth("GET"), "X-Requested-With": "XMLHttpRequest"}), timeout=5).read()
    def auth(self, m):
        nc = f"{self.gn:08X}"; self.gn += 1
        cn = md5(f"{random.randint(0,99999)}{int(time.time()*1000)}")[:16]
        resp = md5(f"{self.ha1}:{self.n}:{nc}:{cn}:{self.q}:{md5(m+':/cgi/xml_action.cgi')}")
        return f'{self.p} username="admin", realm="{self.r}", nonce="{self.n}", uri="/cgi/xml_action.cgi", response="{resp}", qop={self.q}, nc={nc}, cnonce="{cn}"'
    def get(self, f):
        req = urllib.request.Request(BASE + f"/xml_action.cgi?method=get&module=duster&file={f}", headers={"Authorization": self.auth("GET"), "X-Requested-With": "XMLHttpRequest"})
        with self.op.open(req, timeout=10) as resp:
            return resp.read().decode("utf-8", "replace")
    def raw(self, path):
        req = urllib.request.Request(BASE + path, headers={"Authorization": self.auth("GET"), "X-Requested-With": "XMLHttpRequest"})
        with self.op.open(req, timeout=10) as resp:
            return resp.read().decode("utf-8", "replace")

if __name__ == "__main__":
    s = Sess()
    out = []
    for path in ["/fm_get_device_adv_signal_info", "/fm_get_device_speed_info", "/fm_get_device_lockband_info"]:
        try:
            body = s.raw(path)
            print(f"\n=== {path} ===\n{body[:2000]}")
            out.append((path, body))
        except Exception as e:
            print(f"\n=== {path} ERR {e}")
    st = s.get("status1")
    open(r"D:\AI_Workspace\飞猫m1\artifacts\live_status1.xml", "w", encoding="utf-8").write(st)
    print("\n=== status1 saved, len", len(st))
    # print selected tags not printed before
    for tag in ["sim_status","pin_status","rssi","roaming","network_name","ISP","ISP_name","sys_mode","sys_submode","wan_link_status","wan_conn_status","IP","ipv4","lte_band","lte_rsrp","lte_sinr","lte_pci","ICCID","IMEI","auto_apn","disconnectnetwork","run_seconds","run_minutes","version_num","device_name","model_name"]:
        for m in re.finditer(rf'<{tag}>([^<]*)</{tag}>', st):
            print(f"  {tag}: {m.group(1)}")
    for f in ["sim_lock", "simlock", "fly_card", "card", "network", "eSIM", "esim", "unlock", "lock", "policy"]:
        try:
            body = s.get(f)
            print(f"\n=== file={f} ===\n{body[:800]}")
        except Exception as e:
            print(f"\n=== file={f} ERR {e}")

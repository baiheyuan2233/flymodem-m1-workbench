# -*- coding: utf-8 -*-
"""Check live device status via web API + diff all flash images."""
import hashlib, random, time, re, urllib.request, urllib.parse, http.cookiejar, os, sys, struct, zlib

BASE = "http://192.168.0.1"
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"

def md5(s): return hashlib.md5(s.encode("utf-8")).hexdigest()

def make_session():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    hdr = ""
    try:
        with op.open(BASE + "/login.cgi", timeout=5) as r:
            hdr = r.headers.get("WWW-Authenticate", "")
    except urllib.error.HTTPError as e:
        hdr = e.headers.get("WWW-Authenticate", "")
    p = hdr.split(" ")[0]
    r = re.search(r'realm="([^"]+)"', hdr).group(1)
    n = re.search(r'nonce="([^"]+)"', hdr).group(1)
    q = re.search(r'qop="([^"]+)"', hdr).group(1)
    ha1 = md5(f"admin:{r}:admin")
    gn = [1]
    def auth(m):
        nc = f"{gn[0]:08X}"; gn[0] += 1
        cn = md5(f"{random.randint(0,99999)}{int(time.time()*1000)}")[:16]
        resp = md5(f"{ha1}:{n}:{nc}:{cn}:{q}:{md5(m+':/cgi/xml_action.cgi')}")
        return f'{p} username="admin", realm="{r}", nonce="{n}", uri="/cgi/xml_action.cgi", response="{resp}", qop={q}, nc={nc}, cnonce="{cn}"'
    cn = md5(f"{random.randint(0,99999)}{int(time.time()*1000)}")[:16]
    rl = md5(f"{ha1}:{n}:00000001:{cn}:{q}:{md5('GET:/cgi/protected.cgi')}")
    params = urllib.parse.urlencode({"Action":p,"userName":"admin","realm":r,"nonce":n,"response":rl,"qop":q,"cnonce":cn,"temp":"asr"})
    op.open(urllib.request.Request(BASE + "/login.cgi?" + params, headers={"Authorization": auth("GET"), "X-Requested-With": "XMLHttpRequest"}), timeout=5).read()
    return op, auth

def api_get(op, auth, f, timeout=8):
    req = urllib.request.Request(BASE + f"/xml_action.cgi?method=get&module=duster&file={f}", headers={"Authorization": auth("GET"), "X-Requested-With": "XMLHttpRequest"})
    with op.open(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")

def main():
    print("=== LIVE DEVICE STATUS ===")
    try:
        op, auth = make_session()
        for f in ["status1", "device_management", "wan", "custom_fw"]:
            try:
                body = api_get(op, auth, f)
                print(f"\n--- {f} ---")
                print(body[:3000])
            except Exception as e:
                print(f"\n--- {f} ERROR: {e}")
    except Exception as e:
        print("WEB ERROR:", repr(e))

    print("\n\n=== IMAGE DIFFS ===")
    files = ["m1_orig_backup_readonly.bin", "m1_anticloud_readback.bin", "m1_anti_cloud_unlock.bin",
             "m1_safe_unlock_readback.bin", "m1_signed_safe_unlock.bin", "m1_no_eos_readback.bin",
             "m1_patched_no_eos.bin", "m1_restore_readback.bin", "m1_anti_cloud_unlock.bin"]
    imgs = {}
    for f in files:
        p = os.path.join(R, f)
        if os.path.exists(p):
            imgs[f] = open(p, "rb").read()
    orig = imgs["m1_orig_backup_readonly.bin"]
    for f, data in imgs.items():
        if f == "m1_orig_backup_readonly.bin": continue
        if len(data) != len(orig):
            print(f"{f}: length differs"); continue
        diffs = [i for i in range(len(orig)) if orig[i] != data[i]]
        ranges = []
        for i in diffs:
            if ranges and i <= ranges[-1][1] + 16:
                ranges[-1][1] = i
            else:
                ranges.append([i, i])
        print(f"\n{f} vs orig: {len(diffs)} bytes differ, {len(ranges)} ranges")
        for a, b in ranges[:40]:
            print(f"  0x{a:06X}..0x{b:06X} ({b-a+1} B): orig={orig[a:b+1].hex()[:64]} new={data[a:b+1].hex()[:64]}")

if __name__ == "__main__":
    main()

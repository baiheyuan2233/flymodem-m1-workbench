# -*- coding: utf-8 -*-
import sys, re, time, json, hashlib, random, urllib.request, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE, md5

def auth_uri(s, method, uri):
    nc = f"{s.gn:08X}"; s.gn += 1
    cn = md5(f"{random.randint(0,99999)}{int(time.time()*1000)}")[:16]
    resp = md5(f"{s.ha1}:{s.n}:{nc}:{cn}:{s.q}:{md5(method + ':' + uri)}")
    return f'{s.p} username="admin", realm="{s.r}", nonce="{s.n}", uri="{uri}", response="{resp}", qop={s.q}, nc={nc}, cnonce="{cn}"'

def post_json(s, path, obj):
    data = json.dumps(obj).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Authorization": auth_uri(s, "POST", path), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/json"}, method="POST")
    try:
        with s.op.open(req, timeout=12) as r:
            return r.status, r.read().decode("utf-8", "replace")[:300]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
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
    return f"mode={g('sys_mode')} link={g('wan_link_status')} net={g('network_name')!r} ip={g('ipv4') or g('ip')} fly={fly} op={op} run={g('run_minutes')}m{g('run_seconds')}s"

s = Sess()
print("START:", snap(s))
for val in ["0200", "0100", "0300"]:
    st, r = post_json(s, "/fm_set_operator", {"operator": val})
    print(f"POST /fm_set_operator {val}: HTTP {st} {r!r}")
    for i in range(8):
        time.sleep(0.6)
        print("  ", snap(s))

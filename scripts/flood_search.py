# -*- coding: utf-8 -*-
"""Reboot via version_flag action; at Web-up launch 12 flood workers; when IP appears, fire search_network too."""
import sys, time, re, threading, socket, urllib.request, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

def post_wan(s, inner, timeout=60):
    body = '<?xml version="1.0" encoding="US-ASCII"?><RGW>' + inner + '</RGW>'
    req = urllib.request.Request(BASE + "/xml_action.cgi?method=set&module=duster&file=wan", data=body.encode("utf-8"),
        headers={"Authorization": s.auth("POST"), "X-Requested-With": "XMLHttpRequest", "Content-Type": "application/xml"}, method="POST")
    try:
        with s.op.open(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return -1, f"{type(e).__name__}: {str(e)[:80]}"

def port_open():
    try:
        so = socket.create_connection(("192.168.0.1", 80), timeout=0.25); so.close(); return True
    except Exception:
        return False

def snap(s):
    st = s.get("status1")
    def g(t):
        m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
    try: fly = s.raw("/m_getSatae?method=fm_get_fly_card")
    except Exception: fly = "ERR"
    return (g("sys_mode"), g("wan_link_status"), g("network_name"), g("ipv4") or g("ip"), g("run_minutes") + "m" + g("run_seconds") + "s", fly)

def fmt(t):
    if t is None: return "DOWN"
    return f"mode={t[0]} link={t[1]} net={t[2]!r} ip={t[3]} run={t[4]} fly={t[5]}"

stop = threading.Event(); go = threading.Event()
cnt = {"n": 0, "e": 0, "sess": 0}
def worker():
    s = None
    go.wait()
    while not stop.is_set():
        if s is None:
            try:
                s = Sess(); cnt["sess"] += 1
            except Exception:
                time.sleep(0.1); continue
        try:
            s.raw("/m_getSatae?method=fm_get_fly_card"); cnt["n"] += 1
        except Exception:
            cnt["e"] += 1; s = None; time.sleep(0.05)

t0 = time.time()
s = Sess()
print("BEFORE:", fmt(snap(s)))
print("reboot via version_flag_action:", post_wan(s, "<wan><version_flag>2</version_flag><version_flag_action>1</version_flag_action></wan>", timeout=10))
down_t = None
while time.time() - t0 < 120:
    time.sleep(0.3)
    try:
        s.get("status1")
    except Exception:
        down_t = time.time() - t0; print(f"[{down_t:5.1f}s] DOWN"); break
if down_t is None:
    print("no down yet; sending reset fallback")
    try: s.get("reset")
    except Exception: pass
    while time.time() - t0 < 260:
        time.sleep(0.4)
        try: s.get("status1")
        except Exception:
            down_t = time.time() - t0; print(f"[{down_t:5.1f}s] DOWN(after reset)"); break
if down_t is None:
    print("never down"); sys.exit(1)

# wait for port open
while time.time() - t0 < 300 and not port_open():
    time.sleep(0.08)
print(f"[{time.time()-t0:5.1f}s] port open")
s2 = None
while time.time() - t0 < 310:
    try:
        s2 = Sess(); d = snap(s2); break
    except Exception:
        s2 = None; time.sleep(0.12)
if s2 is None:
    print("no web"); sys.exit(1)
print(f"[{time.time()-t0:5.1f}s] WEB UP {fmt(d)}")
for i in range(12):
    threading.Thread(target=worker, daemon=True).start()
go.set()
print(f"[{time.time()-t0:5.1f}s] 12 workers GO")

search_sent = False
search_thread = None
def do_search():
    global search_thread
    ss = Sess()
    print(f"[{time.time()-t0:5.1f}s] SEARCH POST sending")
    st, r = post_wan(ss, "<wan><cellular><search_network>1</search_network></cellular></wan>", timeout=90)
    print(f"[{time.time()-t0:5.1f}s] SEARCH POST done: {st} {r[:120]!r}")
search_thread = threading.Thread(target=do_search, daemon=True)

while time.time() - t0 < 260:
    time.sleep(0.25)
    try: d = snap(s2)
    except Exception: d = None
    print(f"[{time.time()-t0:5.1f}s] {fmt(d)} | calls={cnt['n']} e={cnt['e']} sess={cnt['sess']}")
    if d and d[3] not in ("", "NA", "0.0.0.0") and not search_sent:
        search_sent = True
        print(f"[{time.time()-t0:5.1f}s] IP seen -> launching search_network")
        search_thread.start()
stop.set()

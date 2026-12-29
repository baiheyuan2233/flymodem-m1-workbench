# -*- coding: utf-8 -*-
"""Send AT+RESET over M1 network AT (8090), then monitor Web status + AT channel through boot.
Usage: python after_reset_watch.py [watch_seconds=95]
Writes transcript to artifacts/prod_mode_boot_<ts>.txt
"""
import sys, time, re, socket, os, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe_live import Sess

HOST = "192.168.0.1"
ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
outpath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "artifacts", f"prod_mode_boot_{ts}.txt")
WATCH = int(sys.argv[1]) if len(sys.argv) > 1 else 95
lines = []
def P(s=""):
    print(s, flush=True)
    lines.append(str(s))

def read_until(sock, wait=0.4, maxw=3.0):
    end = time.time() + maxw; last = time.time(); buf = b""
    while time.time() < end:
        try:
            d = sock.recv(4096)
            if not d: break
            buf += d; last = time.time()
        except socket.timeout:
            if buf and time.time() - last > wait: break
    return buf

def port_open(port, timeout=0.45):
    try:
        s = socket.create_connection((HOST, port), timeout=timeout); s.close(); return True
    except Exception:
        return False

def g(st, t):
    m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""

# --- send reset ---
try:
    s = socket.create_connection((HOST, 8090), timeout=3)
    s.settimeout(0.3)
    try: s.recv(1024)
    except Exception: pass
    s.sendall(b"AT+RESET\r\n")
    r = read_until(s, 0.4, 2.5)
    P(f"AT+RESET -> {r!r}")
    try: s.close()
    except Exception: pass
except Exception as e:
    P(f"send reset failed: {type(e).__name__}: {e}")

t0 = time.time()
P(f"reset sent at {datetime.datetime.now().strftime('%H:%M:%S')}")
last_state = None
seen_down = False
sess = None
next_status = 0.0
while time.time() - t0 < WATCH:
    el = time.time() - t0
    p80 = port_open(80, 0.35)
    p8090 = port_open(8090, 0.35)
    state = (p80, p8090)
    if state != last_state:
        P(f"[{el:5.1f}s] port80={p80} port8090={p8090}")
        last_state = state
    if not p80 and not p8090:
        seen_down = True
        time.sleep(0.5)
        continue
    if seen_down and p80 and el >= next_status:
        try:
            if sess is None:
                sess = Sess()
            st = sess.get("status1")
            d = {k: g(st, k) for k in ["run_seconds", "run_minutes", "sys_mode", "wan_link_status", "network_name", "MSISDN", "ipv4", "sim_status", "version_num", "auto_apn", "disconnectnetwork"]}
            try: d["fly"] = sess.raw("/m_getSatae?method=fm_get_fly_card")
            except Exception as e: d["fly"] = "ERR:" + type(e).__name__
            try: d["op"] = sess.raw("/m_getSatae?method=fm_get_support_operator")
            except Exception as e: d["op"] = "ERR"
            P(f"[{el:5.1f}s] run={d['run_minutes']}m{d['run_seconds']}s mode={d['sys_mode']} link={d['wan_link_status']} net={d['network_name']!r} ip={d['ipv4']} fly={d['fly']} op={d['op']} ver={d['version_num']}")
        except Exception as e:
            P(f"[{el:5.1f}s] WEB status err {type(e).__name__}: {str(e)[:80]}")
            sess = None
        next_status = time.time() + 1.2
    time.sleep(0.3)

P("WATCH DONE")
open(outpath, "w", encoding="utf-8").write("\n".join(lines) + "\n")
P(outpath)

# -*- coding: utf-8 -*-
"""FlyModem M1 (FM_MA803E, ASR1803) own-SIM unlock helper via TCP 8090 "network AT".

Verified working chain (2026-12-17):
  * normal boot: phase3 creates fm_card_check guard -> it sends AT+CFUN=0 for non-FM SIM.
  * AT*PROD=1 sets the persistent FBF 'Prod_Flag' -> on next boot phase3 sees
    InProduction_Mode()!=0 and SKIPS creating fm_card_check.
  * While booted in factory mode, standard network commands are held off; clearing the
    flag at runtime (AT*PROD=0) does NOT re-create the guard (it is only created at
    phase3). Then AT+CFUN=1 brings the radio + auto-dial back; data stays up.
This script automates the full cycle:
   - if currently normal boot (AT*PROD?=0): AT*PROD=1 -> AT+RESET -> wait for 8090 back
   - then AT*PROD=0 (runtime clear) -> AT+CFUN=1
   - poll Web status until LTE connected with IP for a verification period.

Usage:
  python -X utf8 m1_enable.py            # do full unlock cycle
  python -X utf8 m1_enable.py --status   # only print current state
  python -X utf8 m1_enable.py --verify 30
"""
import socket, sys, time, re, os, datetime, json

HOST = "192.168.0.1"
AT_PORT = 8090
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from probe_live import Sess  # Digest Web session helper

TS = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
ART = os.path.join(os.path.dirname(HERE), "artifacts")
LOG_PATH = os.path.join(ART, f"m1_enable_{TS}.log")
_lines = []
def log(msg=""):
    print(msg, flush=True)
    _lines.append(str(msg))
    try:
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(_lines) + "\n")
    except Exception:
        pass

# ---------------- network AT client ----------------
class AT:
    def __init__(self, host=HOST, port=AT_PORT, timeout=4):
        self.host, self.port = host, port
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(0.12)
        self.buf = b""
    @staticmethod
    def _is_final(buf):
        txt = buf.decode("utf-8", "replace")
        # final result codes seen from this firmware: OK / ERROR / +CME ERROR: xx
        return bool(re.search(r"(^|\r\n)(OK|ERROR|\+CME ERROR:[^\r\n]*)\s*\r?\n", txt))
    def read(self, maxwait=2.5, quiet=0.25):
        end = time.time() + maxwait
        last = time.time()
        out = b""
        while time.time() < end:
            try:
                d = self.sock.recv(4096)
                if not d:
                    break
                out += d
                last = time.time()
                if self._is_final(out):
                    # grab trailing bytes if any arrive briefly
                    time.sleep(0.03)
                    try: out += self.sock.recv(4096)
                    except Exception: pass
                    break
            except socket.timeout:
                if out and time.time() - last > quiet:
                    break
        self.buf += out
        return out
    def drain(self, t=0.2):
        end = time.time() + t
        out = b""
        while time.time() < end:
            try:
                d = self.sock.recv(4096)
                if not d: break
                out += d
            except socket.timeout:
                pass
        self.buf += out
        return out
    def cmd(self, command, maxwait=3.0):
        self.drain(0.05)
        self.sock.sendall(command.encode("ascii", "replace") + b"\r\n")
        return self.read(maxwait=maxwait).decode("utf-8", "replace")
    def close(self):
        try: self.sock.close()
        except Exception: pass

def at_value(resp, prefix):
    """Return text after the colon on the matching line, e.g. '*PROD: 0' -> '0'."""
    for line in resp.replace("\r", "").split("\n"):
        if line.startswith(prefix):
            v = line[len(prefix):].strip()
            if v.startswith(":"):
                v = v[1:].strip()
            return v
    return None

def port_up(port=AT_PORT, timeout=0.4):
    try:
        s = socket.create_connection((HOST, port), timeout=timeout); s.close(); return True
    except Exception:
        return False

def wait_port(up=True, timeout=150):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if port_up() == up:
            return time.time() - t0
        time.sleep(0.35)
    return None

# ---------------- Web status ----------------
def web_status(sess=None):
    """Return dict with selected fields, or None on failure."""
    for attempt in range(2):
        try:
            if sess is None:
                sess = Sess()
            st = sess.get("status1")
            def g(t):
                m = re.search(rf"<{t}>([^<]*)</{t}>", st); return m.group(1) if m else ""
            d = {k: g(k) for k in ["run_hours", "run_minutes", "run_seconds", "curconntime", "totalconntime",
                                    "sys_mode", "wan_link_status",
                                    "wan_conn_status", "network_name", "ipv4", "sim_status", "version_num",
                                    "lte_rsrp", "lte_band", "rssi"]}
            try: d["fly"] = sess.raw("/m_getSatae?method=fm_get_fly_card")
            except Exception as e: d["fly"] = "ERR:" + type(e).__name__
            try: d["op"] = sess.raw("/m_getSatae?method=fm_get_support_operator")
            except Exception as e: d["op"] = "ERR"
            d["_sess"] = sess
            return d
        except Exception as e:
            sess = None
            if attempt == 1:
                return None
            time.sleep(0.5)
    return None

def fmt_status(d):
    if not d:
        return "DOWN"
    return (f"run={d.get('run_hours','?')}h{d['run_minutes']}m{d['run_seconds']}s mode={d['sys_mode']} link={d['wan_link_status']} "
            f"net={d['network_name']!r} ip={d['ipv4']} fly={d.get('fly')} op={d.get('op')}")

def has_ip(d):
    return bool(d) and d.get("sys_mode") == "17" and d.get("ipv4") not in ("", "NA", "0.0.0.0", None)

def do_status():
    log(f"# status {datetime.datetime.now().strftime('%H:%M:%S')}  host={HOST}:{AT_PORT}")
    if not port_up():
        log("AT port 8090: DOWN")
        return 1
    try:
        a = AT()
        for c in ["AT*PROD?", "AT+CFUN?", "AT+CPIN?", "AT+CGSN"]:
            log(f">>> {c}\n{a.cmd(c).strip()}")
        a.close()
    except Exception as e:
        log(f"AT error: {type(e).__name__}: {e}")
    d = web_status()
    log("WEB: " + fmt_status(d))
    return 0

# ---------------- main unlock ----------------
def unlock(verify_seconds=25):
    log(f"# FlyModem M1 own-SIM unlock  {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"# log={LOG_PATH}")
    if not port_up():
        log("8090 not reachable, waiting up to 20s ...")
        if wait_port(True, 20) is None:
            log("ERROR: 8090 not reachable. Is M1 connected via USB RNDIS or joined via WiFi?")
            return 2
    a = AT()
    prod = at_value(a.cmd("AT*PROD?"), "*PROD")
    cfun = at_value(a.cmd("AT+CFUN?"), "+CFUN")
    log(f"initial: *PROD={prod}  +CFUN={cfun}")

    # Always set the persistent flag and reboot.  Seeing *PROD=1 in the current boot is
    # NOT enough: the skip happens only when phase3 reads the flag during boot.
    log("[1/3] setting AT*PROD=1 + reboot (so phase3 skips fm_card_check)")
    r = a.cmd("AT*PROD=1")
    log("  AT*PROD=1 -> " + " | ".join(x.strip() for x in r.splitlines() if x.strip()))
    p2 = at_value(a.cmd("AT*PROD?"), "*PROD")
    log(f"  verify *PROD={p2}")
    if p2 != "1":
        log("ERROR: AT*PROD=1 did not stick; abort")
        a.close(); return 3
    r = a.cmd("AT+RESET", maxwait=3)
    log("  AT+RESET -> " + " | ".join(x.strip() for x in r.splitlines() if x.strip()))
    a.close()
    down = wait_port(False, 20)
    log(f"  port down after {down}s" if down is not None else "  warning: port never appeared down")
    up = wait_port(True, 150)
    if up is None:
        log("ERROR: 8090 did not come back after reset (<=150s)"); return 4
    log(f"  port back after {up:.1f}s")
    time.sleep(0.6)
    a = AT()
    prod = at_value(a.cmd("AT*PROD?"), "*PROD")
    cfun = at_value(a.cmd("AT+CFUN?"), "+CFUN")
    log(f"after boot: *PROD={prod}  +CFUN={cfun}")
    if prod != "1":
        log("WARNING: *PROD is not 1 after boot; guard may have run. Continuing anyway.")

    # wait for web to be ready / run >= 20s to let AP init settle
    log("[2/3] waiting for Web/AP ready ...")
    sess = None
    d = None
    t0 = time.time()
    while time.time() - t0 < 90:
        d = web_status(sess)
        if d:
            sess = d["_sess"]
            log("  " + fmt_status(d))
            try:
                if int(d.get("run_seconds") or 0) >= 20 or int(d.get("run_minutes") or 0) >= 1:
                    break
            except Exception:
                pass
        time.sleep(1.0)
    else:
        log("WARNING: Web never became ready; continuing with AT only")

    log("[3/3] runtime: AT*PROD=0 (exit factory mode, guard stays absent) -> AT+CFUN=1")
    for c in ["AT*PROD=0", "AT+CFUN=1"]:
        r = a.cmd(c)
        log(f"  {c} -> " + " | ".join(x.strip() for x in r.splitlines() if x.strip()))
    p = at_value(a.cmd("AT*PROD?"), "*PROD"); cf = at_value(a.cmd("AT+CFUN?"), "+CFUN")
    log(f"  verify: *PROD={p}  +CFUN={cf}")
    a.close()
    if p != "0":
        log("ERROR: *PROD is not 0 after runtime clear"); return 5

    # wait for IP
    log("waiting for LTE IP ...")
    t0 = time.time(); ip = None; d = None
    while time.time() - t0 < 45:
        d = web_status(sess)
        if d:
            sess = d["_sess"]
            log("  " + fmt_status(d))
            if has_ip(d):
                ip = d["ipv4"]; break
        time.sleep(1.0)
    if not ip:
        log("ERROR: no IP after CFUN=1 within 45s"); return 6

    # verify it stays up (guard would have cut ~20s after CFUN=1 on a normal boot)
    log(f"IP {ip}: verifying stability for {verify_seconds}s ...")
    t0 = time.time(); bad = 0
    while time.time() - t0 < verify_seconds:
        time.sleep(1.2)
        d = web_status(sess)
        if d:
            sess = d["_sess"]
            if has_ip(d):
                log(f"  [{time.time()-t0:4.1f}s] OK ip={d['ipv4']} mode={d['sys_mode']} fly={d['fly']} op={d['op']}")
            else:
                bad += 1
                log(f"  [{time.time()-t0:4.1f}s] LOST: " + fmt_status(d))
                if bad >= 2:
                    break
        else:
            bad += 1
            log(f"  [{time.time()-t0:4.1f}s] web unavailable")
            if bad >= 3:
                break
    if bad:
        log("RESULT: FAILED (connection lost/unstable)"); return 7
    log("RESULT: SUCCESS — own SIM LTE data is active and stable; fm_card_check was skipped at boot.")
    return 0

def main():
    args = sys.argv[1:]
    if "--status" in args:
        return do_status()
    verify = 25
    if "--verify" in args:
        try: verify = int(args[args.index("--verify") + 1])
        except Exception: pass
    return unlock(verify)

if __name__ == "__main__":
    sys.exit(main())

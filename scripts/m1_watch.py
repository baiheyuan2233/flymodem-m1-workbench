# -*- coding: utf-8 -*-
"""Keep the M1 own-SIM unlock alive automatically across M1 reboots/power cycles.

Run this on a PC that can reach the M1 at 192.168.0.1:8090 (USB RNDIS, or WiFi if
the AT service listens there).  It watches the device: whenever the device comes
up (or is running normally with the guard active / no IP), it runs m1_enable.unlock().
After a successful unlock it idles while the link stays up.

Usage:  python -X utf8 m1_watch.py
Stop with Ctrl+C.
"""
import sys, os, time, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import m1_enable as E

def now():
    return datetime.datetime.now().strftime("%H:%M:%S")

def log(msg):
    print(f"[{now()}] {msg}", flush=True)

def quick_state(sess):
    """Return (cfun, prod, web_dict, sess) or (None, None, None, sess)."""
    try:
        a = E.AT()
        try:
            cfun = E.at_value(a.cmd("AT+CFUN?"), "+CFUN")
            prod = E.at_value(a.cmd("AT*PROD?"), "*PROD")
        finally:
            a.close()
    except Exception as e:
        return None, None, None, sess
    d = E.web_status(sess)
    if d:
        sess = d.get("_sess")
    return cfun, prod, d, sess

def main():
    # If the desktop console backend is alive, its built-in watcher already does
    # this job; refuse to run a second watcher (avoids duplicate unlock cycles).
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:8799/api/ping", timeout=0.6) as r:
            if b'"ok"' in r.read():
                log("M1 console backend is running at http://127.0.0.1:8799/ — use its built-in auto-watch; exiting.")
                return 0
    except Exception:
        pass
    log("M1 auto-unlock watcher started (Ctrl+C to stop)")
    sess = None
    unknown_web = 0
    while True:
        try:
            if not E.port_up():
                unknown_web = 0
                time.sleep(2)
                continue
            cfun, prod, d, sess = quick_state(sess)
            if cfun is None:
                time.sleep(2)
                continue
            active = (cfun == "1" and E.has_ip(d))
            if active:
                unknown_web = 0
                log(f"active: +CFUN=1 *PROD={prod} ip={d['ipv4']} run={d['run_minutes']}m{d['run_seconds']}s")
                time.sleep(5)
                continue
            if d is None:
                unknown_web += 1
                log(f"AT up (+CFUN={cfun} *PROD={prod}) but Web not ready ({unknown_web})")
                time.sleep(2)
                if unknown_web < 5:
                    continue
            log(f"not active (+CFUN={cfun} *PROD={prod} web={'ok' if d else 'down'}) -> running unlock cycle")
            rc = E.unlock(verify_seconds=20)
            log(f"unlock cycle rc={rc}")
            # If the cycle failed because the device is still rebooting, give it a moment.
            time.sleep(8)
        except KeyboardInterrupt:
            log("stopped by user")
            return 0
        except Exception as e:
            log(f"watcher error: {type(e).__name__}: {e}")
            time.sleep(5)

if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""Probe the ASR M1 'network AT' service on TCP 8090 (192.168.0.1 by default).
Read-only probes first: AT, ATI, AT*PROD?, AT+CFUN?, AT+CGMR, AT+CGSN, AT+CPIN?, AT+CSIM...
Writes a hex+text transcript to artifacts/netat_probe_<ts>.txt and prints it.
Usage: python netat_probe.py [host] [port] [--cmds "AT|AT*PROD?|..."]
"""
import socket, sys, time, os, datetime, codecs, re

HOST = "192.168.0.1"
PORT = 8090
CMDS = ["AT", "ATI", "AT*PROD?", "AT+CFUN?", "AT+CGMR", "AT+CGMM", "AT+CPIN?", "AT+CSIM=10,0B5AFA0005", "AT+CIMI", "AT+CGSN"]

def hexdump(b):
    out = []
    for i in range(0, len(b), 16):
        chunk = b[i:i+16]
        h = " ".join(f"{x:02X}" for x in chunk)
        a = "".join(chr(x) if 32 <= x < 127 else "." for x in chunk)
        out.append(f"{i:04X}  {h:<47}  {a}")
    return "\n".join(out)

class Conn:
    def __init__(self, host, port, timeout=3.0):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.s.settimeout(0.35)
        self.buf = b""
    def drain(self, total=1.0):
        end = time.time() + total
        got = b""
        while time.time() < end:
            try:
                d = self.s.recv(4096)
                if not d:
                    got += b"<EOF>"
                    break
                got += d
                end = time.time() + 0.25
            except socket.timeout:
                pass
        self.buf += got
        return got
    def send(self, data):
        self.s.sendall(data)
    def close(self):
        try: self.s.close()
        except Exception: pass

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    host = args[0] if len(args) > 0 else HOST
    port = int(args[1]) if len(args) > 1 else PORT
    cmds = CMDS
    for i, a in enumerate(sys.argv):
        if a == "--cmds" and i + 1 < len(sys.argv):
            cmds = [c for c in sys.argv[i+1].split("|") if c]
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    outpath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "artifacts", f"netat_probe_{ts}.txt")
    lines = []
    def log(s=""):
        print(s)
        lines.append(s)
    log(f"# host={host}:{port} time={ts}")
    try:
        c = Conn(host, port)
    except Exception as e:
        log(f"CONNECT FAIL: {type(e).__name__}: {e}")
        open(outpath, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        return 1
    log("CONNECTED")
    g = c.drain(1.5)
    log(f"[greeting {len(g)} bytes]\n{hexdump(g)}\nREPR={g!r}")
    for cmd in cmds:
        for termname, term in [("CRLF", b"\r\n")]:
            c.send(cmd.encode("ascii", "replace") + term)
            r = c.drain(1.8)
            log(f"\n>>> {cmd!r} + {termname} -> {len(r)} bytes")
            log(hexdump(r))
            log(f"REPR={r!r}")
            # try decode gb18030/utf-8 for Chinese noise
            for enc in ("utf-8", "gb18030"):
                try:
                    txt = r.decode(enc, "replace")
                    log(f"TEXT({enc}): {txt!r}")
                except Exception:
                    pass
            if r:
                break
    # post-probe drain
    r = c.drain(1.0)
    if r:
        log(f"\n[tail {len(r)}]\n{hexdump(r)}")
    c.close()
    log("\nDONE")
    open(outpath, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log(outpath)
    return 0

if __name__ == "__main__":
    sys.exit(main())

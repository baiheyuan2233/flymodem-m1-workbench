# -*- coding: utf-8 -*-
"""Tiny network-AT client for ASR M1 TCP 8090.
Usage: python netat.py "AT" "AT*PROD?" ...
Each arg is one AT command (without CRLF). Prints response text.
"""
import socket, sys, time

def one(sock, cmd, wait=0.45, maxwait=4.0):
    sock.sendall(cmd.encode("ascii", "replace") + b"\r\n")
    end = time.time() + maxwait
    last = time.time()
    buf = b""
    while time.time() < end:
        try:
            d = sock.recv(4096)
            if not d:
                break
            buf += d
            last = time.time()
        except socket.timeout:
            if buf and time.time() - last > wait:
                break
    return buf

def main():
    args = sys.argv[1:]
    host = "192.168.0.1"; port = 8090
    if args and args[0].startswith("@"):
        host = args[0][1:]; args = args[1:]
    if args and args[0].isdigit():
        port = int(args[0]); args = args[1:]
    s = socket.create_connection((host, port), timeout=4)
    s.settimeout(0.15)
    try:
        s.recv(1024)  # drain greeting if any
    except Exception:
        pass
    for cmd in args:
        t0 = time.time()
        r = one(s, cmd)
        txt = r.decode("utf-8", "replace")
        print(f"\n>>> {cmd}   [{len(r)} bytes, {time.time()-t0:.1f}s]")
        print(txt.replace("\r", "\\r").replace("\n", "\\n\n") if False else txt.rstrip("\r\n"))
    s.close()

if __name__ == "__main__":
    main()

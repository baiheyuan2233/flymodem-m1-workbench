# -*- coding: utf-8 -*-
"""Verify that Internet traffic really flows through the M1 RNDIS interface.

Why: this PC has a Mihomo TUN with many more-specific routes, so ordinary curl/ping
will NOT prove M1's cellular data path.  We force a TCP socket out of the RNDIS
interface with Windows IP_UNICAST_IF and bind the RNDIS source IP, then fetch an
HTTP page from an IP resolved separately (AliDNS DoH). HTTP 200 from Baidu = real
end-to-end data via M1's own SIM.
"""
import socket, struct, json, urllib.request, subprocess, sys, time

def ps(cmd):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, timeout=12)
        b = r.stdout or b""
        for enc in ("utf-8", "gb18030", "utf-16-le"):
            try:
                return b.decode(enc).strip().lstrip("\ufeff")
            except Exception:
                pass
        return b.decode("gb18030", "replace").strip()
    except Exception:
        return ""

def get_rndis():
    out = ps("Get-NetAdapter | Where-Object {$_.InterfaceDescription -like '*Remote NDIS*' -and $_.Status -eq 'Up'} | Select-Object -First 1 | ForEach-Object { \"$($_.ifIndex)|$($_.Name)\" }")
    if not out:
        return None, None
    idx, name = out.split("|", 1)
    ip = ps(f"Get-NetIPAddress -InterfaceIndex {idx} -AddressFamily IPv4 | Select-Object -First 1 -ExpandProperty IPAddress")
    return int(idx), ip

def resolve(name):
    url = "https://dns.alidns.com/resolve?name=" + name + "&type=A"
    with urllib.request.urlopen(url, timeout=8) as r:
        j = json.loads(r.read())
    return [a["data"] for a in j.get("Answer", []) if a.get("type") == 1]

def main():
    ifidx, local = get_rndis()
    if not ifidx:
        print("FAIL: no up Remote NDIS adapter found"); return 2
    print(f"RNDIS interface: ifIndex={ifidx} local_ip={local}")
    IP_UNICAST_IF = 31
    for name in ["www.baidu.com", "www.qq.com"]:
        try:
            ips = resolve(name)
        except Exception as e:
            print(f"DoH resolve {name} failed: {e}"); continue
        print(f"{name} -> {ips[:4]}")
        for ip in ips[:2]:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(8)
            try:
                s.setsockopt(socket.IPPROTO_IP, IP_UNICAST_IF, struct.pack("I", socket.htonl(ifidx)))
                if local.startswith("192.168."):
                    s.bind((local, 0))
                t = time.time(); s.connect((ip, 80))
                s.sendall(f"GET / HTTP/1.1\r\nHost: {name}\r\nUser-Agent: curl/8\r\nConnection: close\r\n\r\n".encode())
                d = s.recv(300); line = d.split(b"\r\n", 1)[0].decode("latin1", "replace")
                print(f"  via M1 {ip}:80 -> {line}  ({round((time.time()-t)*1000)} ms, src {s.getsockname()[0]})")
                if " 200 " in line or line.endswith(" 200 OK"):
                    print("RESULT: OK — HTTP 200 through M1 cellular data path"); return 0
            except Exception as e:
                print(f"  via M1 {ip}:80 ERR {type(e).__name__}: {str(e)[:70]}")
            finally:
                s.close()
    print("RESULT: FAILED"); return 1

if __name__ == "__main__":
    sys.exit(main())

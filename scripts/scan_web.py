# -*- coding: utf-8 -*-
import glob, re, os
U = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\web"
files = [f for f in glob.glob(U + r"\**\*.*", recursive=True) if f.lower().endswith((".js", ".html", ".htm"))]
print("files:", len(files), files[:5])
urls = set(); fm = set(); kws = set()
for f in files:
    b = open(f, "rb").read().decode("utf-8", "ignore")
    for m in re.finditer(r"""["'`]((?:/|\.\./)[A-Za-z0-9_\-./?=&%{}:]+)["'`]""", b):
        u = m.group(1)
        if len(u) < 140: urls.add(u)
    for m in re.finditer(r"fm_[A-Za-z0-9_]+", b): fm.add(m.group(0))
    for kw in ["ping","traceroute","diagnos","debug","atcmd","at_cmd","terminal","shell","serial","usb",
               "factory","restore","upgrade","firmware","telnet","ssh","logcat","m_getSatae","xml_action"]:
        if re.search(kw, b, re.I): kws.add(kw)
print("--- fm_ methods:"); print("\n".join(sorted(fm)))
print("--- keywords:", sorted(kws))
print("--- interesting urls:")
for u in sorted(urls):
    if any(k in u.lower() for k in ["xml_action","m_getsatae","file","upgrade","upload","diag","ping","debug","log","usb","restore","config","backup","method"]):
        print(" ", u)

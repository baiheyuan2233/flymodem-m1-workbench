# -*- coding: utf-8 -*-
import glob, re, os, sys
W = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\web"
kws = sys.argv[1:] or ["disconnectnetwork", "auto_apn", "connect_disconnect", "xml_action", "file=wan", "setWan", "dial"]
for f in sorted(glob.glob(W + r"\*.js")):
    b = open(f, encoding="utf-8", errors="ignore").read()
    for kw in kws:
        for m in re.finditer(re.escape(kw), b):
            s = b[max(0, m.start() - 240):m.end() + 320].replace("\n", " ")
            print(f"--- {os.path.basename(f)} [{kw}] @{m.start()}")
            print(s[:560])
            break

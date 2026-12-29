# -*- coding: utf-8 -*-
import glob, re, os
U = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\web"
for f in glob.glob(U + r"\**\*.*", recursive=True):
    if not f.lower().endswith((".js", ".html")): continue
    b = open(f, "rb").read().decode("utf-8", "ignore")
    for kw in ["file=reset", "reboot", "restart", "power_off", "reset_action", "resetButton", "rebootDevice"]:
        for m in re.finditer(kw, b):
            print(os.path.basename(f), kw, ":", b[max(0, m.start() - 200):m.start() + 300].replace("\n", " ")[:480])
            break

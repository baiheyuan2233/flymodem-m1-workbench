# -*- coding: utf-8 -*-
import os
U = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\web"
for f in ["apn.js", "index6.js", "index.js"]:
    b = open(os.path.join(U, f), "rb").read().decode("utf-8", "ignore")
    print("===", f, "len", len(b))
    if f != "index.js":
        i = b.find("auto_apn")
        print(b[max(0, i - 400):i + 1800])
        print("--- call site / post")
        for pat in ["Ee(", "await Ee", "post:", "post=", "XMLHttpRequest", "Content-Type", "method:\"POST\""]:
            j = b.find(pat)
            if j >= 0:
                print("PAT", pat, "at", j, ":", b[max(0, j - 200):j + 500].replace("\n", " ")[:700])
    else:
        for pat in ["XMLHttpRequest", "post:", "post=", "Content-Type", "method:\"POST\"", "JSON.stringify"]:
            j = b.find(pat)
            if j >= 0:
                print("PAT", pat, "at", j, ":", b[max(0, j - 300):j + 700].replace("\n", " ")[:1000])

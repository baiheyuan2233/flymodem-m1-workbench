# -*- coding: utf-8 -*-
import os, sys
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
f = sys.argv[1] if len(sys.argv) > 1 else "m1_orig_backup_readonly.bin"
raw = open(os.path.join(R, f), "rb").read()
for name, off, n in [
    ("IMSILIST hdr+data", 0x053CC0, 0x100),
    ("ModelName", 0x0539C0, 0x60),
    ("autonetflag", 0x053D7C, 0x30),
    ("0x050000 region", 0x050000, 0x60),
]:
    print("===", name, "===")
    d = raw[off:off+n]
    for i in range(0, len(d), 16):
        c = d[i:i+16]
        hexs = " ".join(f"{x:02X}" for x in c)
        asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
        print(f"0x{off+i:06X}: {hexs:<48} {asc}")

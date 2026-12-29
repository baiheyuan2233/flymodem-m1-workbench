# -*- coding: utf-8 -*-
import re, struct, os
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
obmi = raw[0x6000:0x2CFEC]
for kw in [b"LOAD_TABLE", b"RW_CPZ", b"CP_EXEC", b"CP_LOAD", b"IMG_END", b"DTIM1", b"DTIM2", b"IMAP", b"IMAGE", b"ImageID", b"ImageType"]:
    hits = [m.start() for m in re.finditer(kw, obmi)]
    print(kw, len(hits), [(hex(0x7800000 + h), obmi[h:h+40]) for h in hits[:6]])

print("--- TIMH 0xE80..0xF20 ---")
d = raw[0xE80:0xF20]
for i in range(0, len(d), 16):
    c = d[i:i+16]
    print(f"0x{0xE80+i:06X}: {c.hex(' '):<48} " + "".join(chr(x) if 32 <= x < 127 else "." for x in c))

print("--- TIMH 0xE00..0xE80 ---")
d = raw[0xE00:0xE80]
for i in range(0, len(d), 16):
    c = d[i:i+16]
    print(f"0x{0xE00+i:06X}: {c.hex(' '):<48} " + "".join(chr(x) if 32 <= x < 127 else "." for x in c))

# -*- coding: utf-8 -*-
import struct, hashlib, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(R + r"\m1_orig_backup_readonly.bin", "rb").read()
OBMI_OFF, OBMI_BASE, OBMI_LEN = 0x6000, 0x07800000, 0x26FEC
obmi = raw[OBMI_OFF:OBMI_OFF+OBMI_LEN]

print("=== OBMI head 0x000..0x140 ===")
for off in range(0, 0x140, 16):
    d = obmi[off:off+16]
    asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in d)
    print(f'0x{off:05X} (va 0x{OBMI_BASE+off:08X}): {d.hex(" "):<48} {asc}')

print("\n=== OBMI strings (len>=4) with flash/VA offsets ===")
seen = {}
for m in re.finditer(rb'[\x20-\x7e]{4,}', obmi):
    s = m.group(0).decode('ascii', 'ignore')
    off = m.start()
    # only print strings that look meaningful; keep all but dedupe? print all
    print(f'0x{off:05X} va=0x{OBMI_BASE+off:08X}: {s[:140]}')

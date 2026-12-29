# -*- coding: utf-8 -*-
import struct, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(R + r"\m1_orig_backup_readonly.bin", "rb").read()
OBMI_OFF, OBMI_BASE, OBMI_LEN = 0x6000, 0x07800000, 0x26FEC
obmi = raw[OBMI_OFF:OBMI_OFF+OBMI_LEN]

# collect strings
strs = []
for m in re.finditer(rb'[\x20-\x7e]{4,}', obmi):
    strs.append((OBMI_BASE + m.start(), m.group(0).decode('ascii', 'ignore')))

# find all pointers into string region 0x07824000..0x07827100
lo, hi = 0x07824000, 0x07827100
ptrs = {}
for off in range(0, OBMI_LEN-3, 4):
    v = struct.unpack_from('<I', obmi, off)[0]
    if lo <= v < hi:
        ptrs.setdefault(v, []).append(off)

print("=== string xrefs ===")
for va, s in strs:
    if va in ptrs:
        locs = ', '.join(f'0x{OBMI_BASE+o:08X}' for o in ptrs[va][:8])
        print(f'0x{va:08X} <- {locs} | {s[:110]}')

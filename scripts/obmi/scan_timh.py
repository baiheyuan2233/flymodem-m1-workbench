# -*- coding: utf-8 -*-
import struct, hashlib, sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(R + r"\m1_orig_backup_readonly.bin", "rb").read()
T = raw[:0x11FC]
known = ["TIMH","HMIT","OBMI","ILBR","IBRG","NBFR","HTPO","TRAU","SWTL","UFRT","WFRT","ESUF","PDIC","IRBT","DDR1","TIM1","TIM2","KCNE","1MIT","2MIT","1RDD"]
print("=== 4-byte ASCII tags/known strings in TIMH ===")
for m in re.finditer(rb'[A-Z0-9]{4,}', T):
    s = m.group(0).decode('ascii','ignore')
    if s[:4] in known or s in known or s[::-1][:4] in known or m.start() < 0x100:
        print(f"0x{m.start():04X}: {s}")

print("\n=== Nonzero ranges in TIMH ===")
i = 0
while i < len(T):
    if T[i] != 0:
        j = i
        while j < len(T) and (T[j] != 0 or (j+8 < len(T) and any(T[j:j+8]))):
            j += 1
        print(f"  0x{i:04X}..0x{j:04X} (len 0x{j-i:X})")
        i = j
    else:
        i += 1

print("\n=== TIMH 0x1A0..0x2B0 ===")
for off in range(0x1A0, 0x2B0, 16):
    d = T[off:off+16]
    asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in d)
    print(f'{off:04X}: {d.hex(" "):<48} {asc}')

print("\n=== TIMH 0x0E00..0x11FC ===")
for off in range(0xE00, 0x11FC, 16):
    d = T[off:off+16]
    if not any(d):
        continue
    asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in d)
    print(f'{off:04X}: {d.hex(" "):<48} {asc}')

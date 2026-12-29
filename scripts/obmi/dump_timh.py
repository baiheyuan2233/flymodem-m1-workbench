# -*- coding: utf-8 -*-
import struct, hashlib, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(R + r"\m1_orig_backup_readonly.bin", "rb").read()
print("len", len(raw), "sha256", hashlib.sha256(raw).hexdigest())

print("=== TIMH 0x000000..0x0011FC non-empty 16B rows ===")
for off in range(0, 0x1200, 16):
    d = raw[off:off+16]
    if d == b'\xff' * 16 or d == b'\x00' * 16:
        continue
    asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in d)
    print(f'{off:06X}: {d.hex(" "):<48} {asc}')

print("\n=== u32 words 0x00..0x1200 ===")
for off in range(0, 0x1200, 16):
    d = raw[off:off+16]
    w = struct.unpack('<4I', d)
    print(f'{off:06X}: ' + ' '.join(f'{x:08X}' for x in w))

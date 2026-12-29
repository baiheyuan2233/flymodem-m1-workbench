# -*- coding: utf-8 -*-
import struct, hashlib, os, re
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()

def hx(off, n):
    d = raw[off:off+n]
    for i in range(0, len(d), 16):
        c = d[i:i+16]
        asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
        print(f'0x{off+i:06X}: {c.hex(" "):<48} {asc}')

# Validate OBMI hash in TIMH at 0x0B4
for name, off, hoff, hlen, hash_off in [
    ("OBMI", 0x6000, 0x26FEC, 0x26FEC, 0xB4),
    ("GRBI?", 0x3B0000, 0, 0, 0),
]:
    if hoff:
        calc = hashlib.sha256(raw[off:off+hlen]).digest()
        stored = raw[hash_off:hash_off+32]
        print(f"{name}: sha256 = {calc.hex()}")
        print(f"  stored@{hex(hash_off)} = {stored.hex()} match={calc==stored}")

print("\n=== TIMH 0x38..0x300 ===")
hx(0x38, 0x2C8)
print("\n=== TIMH 0x300..0x11FC tags/ascii ===")
blk = raw[0x300:0x11FC]
for m in re.finditer(rb'[\x20-\x7e]{4,}', blk):
    print(f"  0x{0x300+m.start():06X}: {m.group(0).decode('ascii','ignore')[:90]}")

print("\n=== OSLO metadata 0x061700..0x061F00 ===")
hx(0x61700, 0x800)

print("\n=== OSLO metadata ascii 0x061400..0x062000 ===")
blk = raw[0x61400:0x62000]
for m in re.finditer(rb'[\x20-\x7e]{4,}', blk):
    print(f"  0x{0x61400+m.start():06X}: {m.group(0).decode('ascii','ignore')[:100]}")

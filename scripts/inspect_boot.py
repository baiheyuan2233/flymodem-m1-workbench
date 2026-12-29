# -*- coding: utf-8 -*-
import struct, hashlib, zlib, os, re, sys
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()

def hx(off, n, base=None):
    d = raw[off:off+n]
    for i in range(0, len(d), 16):
        c = d[i:i+16]
        asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
        print(f'0x{off+i:06X}: {c.hex(" "):<48} {asc}')

for title, off, n in [
    ("TIMH 0x000000", 0, 0x100),
    ("TIMH tail 0x0011C0", 0x11C0, 0x60),
    ("OBMI head 0x006000", 0x6000, 0x200),
    ("0x005F00", 0x5F00, 0x100),
    ("OSLO head 0x060000", 0x60000, 0x200),
    ("0x061000", 0x61000, 0x100),
    ("0x061F00", 0x61F00, 0x100),
    ("0x2CE000", 0x2CE000, 0x200),
    ("OSLO end 0x2D0000", 0x2D0000, 0x100),
    ("TIM1 0x5C0000", 0x5C0000, 0x180),
    ("TIM2 0x5D0000", 0x5D0000, 0x100),
]:
    print(f"\n=== {title} ===")
    hx(off, n)

print("\n=== Header interpretations ===")
for name, off in [("TIMH", 0), ("OBMI", 0x6000), ("OSLO", 0x60000), ("TIM1", 0x5C0000), ("TIM2", 0x5D0000)]:
    d = raw[off:off+0x100]
    print(f"\n-- {name} @ 0x{off:06X} --")
    print("hex[:64]:", d[:64].hex(" "))
    print("u32s:", [hex(x) for x in struct.unpack_from("<16I", d, 0)])
    # print printable strings in first 0x100
    strs = re.findall(rb'[\x20-\x7e]{4,}', d)
    print("strings:", [s.decode() for s in strs])

print("\n=== Strings near OSLO 0x060000..0x062000 ===")
blk = raw[0x60000:0x62000]
for m in re.finditer(rb'[\x20-\x7e]{6,}', blk):
    print(f"  0x{0x60000+m.start():06X}: {m.group(0).decode('ascii', 'ignore')[:100]}")

print("\n=== Strings near 0x2C0000..0x2D0000 ===")
blk = raw[0x2C0000:0x2D0000]
for m in re.finditer(rb'[\x20-\x7e]{8,}', blk):
    print(f"  0x{0x2C0000+m.start():06X}: {m.group(0).decode('ascii', 'ignore')[:100]}")

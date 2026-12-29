# -*- coding: utf-8 -*-
import struct
p = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked\lzma_0x10B000.bin"
b = open(p, "rb").read()
base = 0x063A2000

def s(va):
    if base <= va < base + len(b):
        e = b.find(b"\x00", va - base, va - base + 100)
        if e > va - base:
            return b[va - base:e].decode("ascii", "ignore")
    return ""

off = 0x06465104 - base
print("=== HTTP route table @ 0x06465104 ===")
for i in range(24):
    a, b2, c = struct.unpack_from("<3I", b, off + i * 12)
    print(f"entry{i}: 0x{a:08X} {s(a)!r:40s} | 0x{b2:08X} {s(b2)!r:30s} | 0x{c:08X}")

print("\n=== Other candidate tables near 0x06465000..0x06466000 ===")
for o in range(0x06464E00, 0x06466000, 16):
    vals = struct.unpack_from("<4I", b, o - base)
    # print if first word looks like a pointer into segment and string at it
    if base <= vals[0] < base + len(b):
        st = s(vals[0])
        if st and st.isprintable() and len(st) > 3 and "/" in st or (st and st.startswith("fm_")):
            print(f"0x{o:08X}: {[hex(v) for v in vals]} str={st!r}")

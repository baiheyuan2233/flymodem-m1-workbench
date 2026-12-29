# -*- coding: utf-8 -*-
import sys, os, re, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

def strings_in(va0, va1, minlen=3):
    off0, off1 = va0 - base, va1 - base
    i = off0
    while i < off1:
        if 32 <= b[i] < 127:
            j = i
            while j < off1 and 32 <= b[j] < 127:
                j += 1
            if j - i >= minlen:
                print(f"  0x{base+i:08X}: {b[i:j].decode('ascii','ignore')}")
            i = j + 1
        else:
            i += 1

print("=== Strings 0x06631280..0x06631600 ===")
strings_in(0x06631280, 0x06631600)

print("\n=== Strings 0x065ED3C0..0x065ED700 ===")
strings_in(0x065ED3C0, 0x065ED700)

print("\n=== Strings 0x065EDA80..0x065EDE00 ===")
strings_in(0x065EDA80, 0x065EDE00)

print("\n=== Strings 0x0661B700..0x0661B880 ===")
strings_in(0x0661B700, 0x0661B880)

print("\n=== Resolve table at 0x0661B740..0x0661B7C8 ===")
off = 0x0661B740 - base
for k in range(0, 0x88, 4):
    val = struct.unpack_from("<I", b, off + k)[0]
    va = 0x0661B740 + k
    note = ""
    if 0x06592000 <= val < 0x06592000 + len(b):
        note = cstr(b, val, base) or ""
    print(f"  0x{va:08X}: 0x{val:08X}  {note}")

print("\n=== Search literal refs to key strings ===")
targets = [0x0663134b, 0x06631362, 0x06631379, 0x066313a0, 0x0663138c, 0x06631499, 0x066314a7, 0x0663148c, 0x066314de, 0x066314fa, 0x066314c9, 0x06631514, 0x0663152b, 0x0663153e, 0x066314b4]
for fn in sorted(SEGS):
    blob = load(fn)
    bs, label, kind = SEGS[fn]
    if kind != "code":
        continue
    for t in targets:
        refs = litrefs(blob, bs, t)
        if refs:
            print(f"  {label}: 0x{t:08X} -> {[hex(x) for x in refs]}")

# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

def refs_to(blob, bs, targets):
    out = {}
    for t in targets:
        r = litrefs(blob, bs, t)
        if r:
            out[t] = r
    return out

def annotate_around(blob, bs, ref, before=0xC0, after=0x40):
    va0 = (ref - before) & ~1
    va1 = ref + after
    print(f"\n----- around ref 0x{ref:08X} (0x{va0:08X}..0x{va1:08X}) -----")
    print(disasm(blob, bs, va0, va1))

print("### A. refs to flymodem version strings")
targs = [0x065EDABC, 0x065EDB0C, 0x065EDB90, 0x065EDBD4, 0x065EDBF8, 0x065EDC1C, 0x065EDC34, 0x065EDC38, 0x065EDC64, 0x065EDC6C]
for t, rs in refs_to(b, base, targs).items():
    print(f"0x{t:08X} -> {[hex(x) for x in rs]}")
    for r in rs:
        annotate_around(b, base, r)

print("\n\n### B. refs to 0x066314d8.. tables / 0x80F2EE strings")
targs2 = [0x065ED4D8, 0x065ED4F0, 0x065ED508, 0x065ED520, 0x065ED528, 0x065ED540, 0x065ED558, 0x065ED57C, 0x065ED5D8, 0x065ED5F8]
for t, rs in refs_to(b, base, targs2).items():
    print(f"0x{t:08X} -> {[hex(x) for x in rs]}")

print("\n\n### C. refs to 0x0661B758 table and 0x06618DB8 table")
for t in [0x0661B758, 0x0661B740, 0x0661B770, 0x0661B7D4, 0x0661B7EE, 0x0661B803, 0x06618DB8]:
    rs = litrefs(b, base, t)
    print(f"0x{t:08X} -> {[hex(x) for x in rs]}")
    for r in rs:
        annotate_around(b, base, r, before=0x100, after=0x40)

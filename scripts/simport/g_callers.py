# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

def cstrs(va0, va1):
    off0, off1 = va0 - base, va1 - base
    out = []
    for m in re.finditer(rb"[\x20-\x7e]{2,}", b[off0:off1]):
        out.append(f"0x{va0+m.start():08X}: {m.group().decode()}")
    print("\n".join(out))

print("=== bytes/strings 0x065EDC40..0x065EDCA0 ===")
print(b[0x065EDC40-base:0x065EDCA0-base].hex())
cstrs(0x065EDC40, 0x065EDCA0)

print("\n=== disasm 0x065EDC98..0x065EDDBC (tail of fm_get_support_operator / cardtype) ===")
print(disasm(b, base, 0x065EDC98, 0x065EDDBC))

print("\n=== disasm 0x065ED6A0..0x065ED6EE (tail of get_flymodem_card_version) ===")
print(disasm(b, base, 0x065ED6A0, 0x065ED6EE))

print("\n=== callers of 0x065ED99A (fm_get_support_operator) ===")
for c in [0x065B00C6, 0x065E1572]:
    print(f"\n--- around 0x{c:08X} ---")
    print(disasm(b, base, c - 0x140, c + 0x60))

print("\n=== caller of 0x065ED0C6 (AT+CSIM 01/02/03) at 0x065B57D0 ===")
print(disasm(b, base, 0x065B5760, 0x065B5880))

print("\n=== callers of 0x065ED150 (AT+CSIM 91/92/93/94) ===")
for c in [0x0659D4C6, 0x065B1476, 0x065B2A5C]:
    print(f"\n--- around 0x{c:08X} ---")
    print(disasm(b, base, c - 0x100, c + 0x60))

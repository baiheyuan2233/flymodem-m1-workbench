# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

def strings_in(va0, va1, minlen=4):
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

print("=== strings 0x065ECB00..0x065ED0C8 ===")
strings_in(0x065ECB00, 0x065ED0C8)

print("\n=== clean disasm 0x065ED0C6..0x065ED1D0 ===")
print(disasm(b, base, 0x065ED0C6, 0x065ED1D0))

print("\n=== find function start: search push {..lr} before 0x065ED0C6? ===")
# dump strings 0x065ED600..0x065ED700 & 0x065EDA00..0x065EDC80 to see function layout
print("\n=== disasm 0x065ED970..0x065EDB20 (probably get_flymodem_card_version / is_valid) ===")
print(disasm(b, base, 0x065ED970, 0x065EDB20))

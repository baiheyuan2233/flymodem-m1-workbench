# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

ents = [0x065ECA28, 0x065ECAB0, 0x065ECB18, 0x065ECBAE, 0x065ECC42, 0x065ECCD4,
        0x065ED0C6, 0x065ED150, 0x065ED1F0, 0x065ED28C, 0x065ED344, 0x065ED6EE,
        0x065ED812, 0x065ED83C, 0x065ED96A, 0x065ED99A, 0x065EDDBC, 0x065EDDDE]
for i, fn in enumerate(ents[:-1]):
    nxt = ents[i + 1]
    cs = thumb_bl_callers(b, base, fn)
    print(f"\n{'='*100}\nFUNC 0x{fn:08X} .. 0x{nxt:08X}  (len 0x{nxt-fn:X})  callers={[hex(c) for c in cs]}")
    print(disasm(b, base, fn, nxt))

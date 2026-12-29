# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

# find candidate function starts in 0x065ECA00..0x065EDF00
print("=== candidate push prologues in 0x065ECA00..0x065EDF00 ===")
va0, va1 = 0x065ECA00, 0x065EDF00
for off in range(va0 - base, va1 - base, 2):
    hw = struct.unpack_from("<H", b, off)[0]
    va = base + off
    is_push = False
    if (hw & 0xFF00) == 0xB500 and (hw & 0x0100):  # push {...,lr}
        is_push = True
    if hw == 0xE92D:
        hw2 = struct.unpack_from("<H", b, off + 2)[0]
        if hw2 & 0x4000:  # lr in reglist
            is_push = True
    if is_push:
        print(f"  0x{va:08X}")

print("\n=== table region 0x0661B7C0..0x0661B900 ===")
for i in range(0x0661B7C0, 0x0661B900, 16):
    chunk = b[i - base:i - base + 16]
    print(f"  0x{i:08X}: {chunk.hex()}  |{''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}|")

print("\n=== table 0x06618D80..0x06618E20 ===")
for i in range(0x06618D80, 0x06618E20, 16):
    chunk = b[i - base:i - base + 16]
    vals = struct.unpack("<4I", chunk) if len(chunk) == 16 else ()
    print(f"  0x{i:08X}: {chunk.hex()}  |{''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}|  {[hex(v) for v in vals]}")

print("\n=== code refs to 0x0660C214 and 0x06618DB8 ===")
for addr in [0x0660C214, 0x06618DB8]:
    print(addr, pc_refs(b, base, addr))
    for t, c in pc_refs(b, base, addr):
        print(f"--- disasm around 0x{c:08X} ---")
        print(disasm(b, base, c - 0x80, c + 0x20))

print("\n=== callers of candidate functions (BL) ===")
for fn in [0x065ED0C6, 0x065ED150, 0x065ED99A, 0x065ECB36]:
    cs = thumb_bl_callers(b, base, fn)
    print(f"  0x{fn:08X}: {[hex(c) for c in cs]}")

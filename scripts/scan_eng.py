# -*- coding: utf-8 -*-
import re, os, struct, glob
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
b = open(os.path.join(R, "lzma_0x10B000.bin"), "rb").read()
base = 0x063A2000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.skipdata = True
pat = struct.pack("<I", 0x06B4BAF8)
for m in re.finditer(re.escape(pat), b):
    off = m.start()
    print(f"\n=== literal 0x06B4BAF8 at file 0x{off:X} (VA 0x{base+off:08X}) ===")
    start = max(0, off - 0x60)
    for insn in md.disasm(b[start:off+0x40], base + start):
        mark = " <-- LIT" if insn.address == base + off else ""
        print(f"  0x{insn.address:08X}: {insn.mnemonic:8s} {insn.op_str}{mark}")

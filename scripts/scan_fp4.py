# -*- coding: utf-8 -*-
import os, re, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
b = open(os.path.join(R, "lzma_0x10B000.bin"), "rb").read()
base = 0x063A2000
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.skipdata = True
start = int(sys.argv[1], 16) - base
end = int(sys.argv[2], 16) - base
pat = sys.argv[3] if len(sys.argv) > 3 else "[fp, #4]"
for insn in md.disasm(b[start:end], base + start):
    if pat in insn.op_str or pat in insn.mnemonic:
        print(f"0x{insn.address:08X}: {insn.mnemonic:8s} {insn.op_str}")

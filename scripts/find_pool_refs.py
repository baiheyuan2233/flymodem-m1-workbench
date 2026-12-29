# -*- coding: utf-8 -*-
"""Find Thumb LDR-literal instructions whose target is in a pool address range."""
import sys, struct, re, os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}
seg = sys.argv[1]
lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16)
base = SEG[seg]
b = open(f"{R}\\lzma_{seg}.bin", "rb").read()
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.skipdata = True
# Try decoding at every 2-byte boundary only where first halfword looks like LDR literal (01001xxx) or Thumb2
for i in range(0, len(b) - 8, 2):
    hw = struct.unpack_from("<H", b, i)[0]
    # quick filter: Thumb-1 ldr literal: 0x4800-0x4FFF; Thumb-2 ldr.w: 0xF8DF
    if not (0x4800 <= hw <= 0x4FFF or hw == 0xF8DF):
        continue
    insns = list(md.disasm(b[i:i+4 if hw != 0xF8DF else i+4], base + i))
    if not insns:
        continue
    ins = insns[0]
    if ins.mnemonic.startswith("ldr") and "[pc" in ins.op_str:
        m = re.search(r"\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]", ins.op_str)
        if not m:
            continue
        imm = int(m.group(1), 0)
        tgt = (ins.address + 4) & ~3
        tgt += imm
        if lo <= tgt <= hi:
            val = struct.unpack_from("<I", b, tgt - base)[0] if base <= tgt < base + len(b) - 4 else None
            print(f"0x{ins.address:08X}: {ins.mnemonic} {ins.op_str} -> pool 0x{tgt:08X} value=0x{val:08X}" if val is not None else f"0x{ins.address:08X}: ->0x{tgt:08X}")

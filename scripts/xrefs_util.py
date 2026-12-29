# -*- coding: utf-8 -*-
"""Find code refs (literal pool or ADR) to target VAs in a Thumb segment."""
import sys, struct, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}

def scan(seg, targets, mode="thumb"):
    base = SEG[seg]
    b = open(f"{R}\\lzma_{seg}.bin", "rb").read()
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    # literal refs
    for t in targets:
        pat = struct.pack("<I", t)
        for m in re.finditer(re.escape(pat), b):
            i = m.start()
            where = f"VA 0x{base+i:08X}"
            # guess pool alignment and preceding code
            print(f"  LIT target 0x{t:08X} at {where} (off 0x{i:06X})")
    # ADR scan at every even offset (only if target in segments)
    for i in range(0, len(b) - 4, 2):
        insns = list(md.disasm(b[i:i+4], base + i))
        if not insns:
            continue
        ins = insns[0]
        if ins.mnemonic == "adr" and "#" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[1], 0)
                pc = (ins.address + 4) & ~3
                tgt = pc + imm
            except Exception:
                continue
            if tgt in targets:
                print(f"  ADR target 0x{tgt:08X} at VA 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}")

if __name__ == "__main__":
    seg = sys.argv[1]
    targets = set(int(x, 16) for x in sys.argv[2:])
    print(f"=== refs in {seg} ===")
    scan(seg, targets)

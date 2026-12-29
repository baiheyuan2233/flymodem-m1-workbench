# -*- coding: utf-8 -*-
"""Disassemble OBMI ARM ranges with literal/string annotations."""
import sys, re, struct, os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
B = raw[0x6000:0x2CFEC]
BASE = 0x07800000

def read_cstr(va, maxlen=160):
    if BASE <= va < BASE + len(B):
        off = va - BASE
        end = B.find(b"\x00", off, min(len(B), off + maxlen))
        if end > off:
            s = B[off:end]
            try:
                t = s.decode("ascii")
                if all(32 <= ord(c) < 127 or c in "\t\r\n" for c in t):
                    return t
            except Exception:
                pass
    return None

def dis(start, end, mode=CS_MODE_ARM):
    md = Cs(CS_ARCH_ARM, mode)
    md.skipdata = True
    for insn in md.disasm(B[start - BASE:end - BASE], start):
        note = ""
        if insn.mnemonic in ("ldr", "ldr.w") and "[pc" in insn.op_str:
            m = re.search(r"\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]", insn.op_str)
            if m:
                imm = int(m.group(1), 0)
                tgt = (insn.address + 8 + imm) if mode == CS_MODE_ARM else ((insn.address + 4) & ~3) + imm
                if BASE <= tgt < BASE + len(B) - 4:
                    val = struct.unpack_from("<I", B, tgt - BASE)[0]
                    cs = read_cstr(val)
                    note = f" ; [0x{tgt:08X}]=0x{val:08X}" + (f' "{cs}"' if cs else "")
        elif insn.mnemonic == "adr":
            m = re.search(r"#(-?0x[0-9a-fA-F]+|-?\d+)", insn.op_str)
            if m:
                imm = int(m.group(1), 0)
                tgt = (insn.address + 8 + imm) if mode == CS_MODE_ARM else ((insn.address + 4) & ~3) + imm
                cs = read_cstr(tgt)
                note = f" ; 0x{tgt:08X}" + (f' "{cs}"' if cs else "")
        print(f"0x{insn.address:08X}: {insn.bytes.hex():8s} {insn.mnemonic:8s} {insn.op_str}{note}")

if __name__ == "__main__":
    start = int(sys.argv[1], 16)
    end = int(sys.argv[2], 16)
    mode = CS_MODE_ARM if (len(sys.argv) < 4 or sys.argv[3] != "thumb") else 0
    dis(start, end, mode)

# -*- coding: utf-8 -*-
"""Disassemble a Thumb range with annotated strings/literals.

Usage: python dump.py <seg> <start_va> <end_va> [--noref]
"""
import sys, struct, re, os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}

def read_cstr(b, base, va, other=None, maxlen=160):
    for bb, bs in [(b, base)] + ([other] if other else []):
        if bs <= va < bs + len(bb):
            off = va - bs
            end = bb.find(b"\x00", off, min(len(bb), off + maxlen))
            if end > off:
                try:
                    t = bb[off:end].decode("ascii")
                    if all(32 <= ord(c) < 127 or c in "\t\r\n" for c in t):
                        return t
                except Exception:
                    pass
    return None

def main():
    seg = sys.argv[1]
    start = int(sys.argv[2], 16)
    end = int(sys.argv[3], 16)
    mode = CS_MODE_ARM if "--arm" in sys.argv else CS_MODE_THUMB
    base = SEG[seg]
    b = open(os.path.join(R, f"lzma_{seg}.bin"), "rb").read()
    all_segs = {}
    for s, bs in SEG.items():
        try:
            all_segs[s] = (open(os.path.join(R, f"lzma_{s}.bin"), "rb").read(), bs)
        except Exception:
            pass
    md = Cs(CS_ARCH_ARM, mode)
    md.skipdata = True
    for ins in md.disasm(b[start-base:end-base], start):
        note = ""
        if ins.mnemonic in ("ldr", "ldr.w", "ldr.n") and "[pc" in ins.op_str:
            m = re.search(r"\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]", ins.op_str)
            if m:
                imm = int(m.group(1), 0)
                pc = (ins.address + 4) & ~3 if mode == CS_MODE_THUMB else ins.address + 8
                tgt = pc + imm
                if base <= tgt < base + len(b) - 4:
                    val = struct.unpack_from("<I", b, tgt - base)[0]
                    st = ""
                    # check string in any seg
                    for s2, (bb, bs) in all_segs.items():
                        x = read_cstr(bb, bs, val)
                        if x:
                            st = f' "{x}"'; break
                    note = f" ; [0x{tgt:08X}]=0x{val:08X}{st}"
        elif ins.mnemonic == "adr" and "#" in ins.op_str:
            try:
                imm = int(ins.op_str.split("#")[1].split(",")[0], 0)
                tgt = ((ins.address + 4) & ~3) + imm
                st = ""
                for s2, (bb, bs) in all_segs.items():
                    x = read_cstr(bb, bs, tgt)
                    if x:
                        st = f' "{x}"'; break
                note = f" ; 0x{tgt:08X}{st}"
            except Exception:
                pass
        print(f"0x{ins.address:08X}: {ins.bytes.hex():10s} {ins.mnemonic:8s} {ins.op_str}{note}")

if __name__ == "__main__":
    main()

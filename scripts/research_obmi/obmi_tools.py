# -*- coding: utf-8 -*-
"""Capstone-based helpers for OBMI static analysis (research_obmi).
Usage:
  python -X utf8 obmi_tools.py dis <start> <end> [outfile]
  python -X utf8 obmi_tools.py refs <addr> [<addr> ...]      # literal-pool / data refs
  python -X utf8 obmi_tools.py callers <addr> [<addr> ...]   # B/BL target scan
  python -X utf8 obmi_tools.py hexdump <flash_off> <len>
  python -X utf8 obmi_tools.py str <va>
"""
import sys, os, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_OP_IMM, CS_OP_MEM, CS_OP_REG

R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
RAW = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
B = RAW[0x6000:0x2CFEC]
BASE = 0x07800000
FLASH_OBMI = 0x6000


def read_cstr_va(va, maxlen=200):
    if BASE <= va < BASE + len(B):
        off = va - BASE
        end = B.find(b"\x00", off, min(len(B), off + maxlen))
        if end > off:
            s = B[off:end]
            if all(32 <= c < 127 or c in (9, 10, 13) for c in s):
                return s.decode("ascii", "replace")
    return None


def read_cstr_off(off, maxlen=200):
    end = B.find(b"\x00", off, min(len(B), off + maxlen))
    if end > off:
        s = B[off:end]
        if all(32 <= c < 127 or c in (9, 10, 13) for c in s):
            return s.decode("ascii", "replace")
    return None


def dis(start, end, mode=CS_MODE_ARM):
    md = Cs(CS_ARCH_ARM, mode)
    md.detail = True
    for insn in md.disasm(B[start - BASE:end - BASE], start):
        note = ""
        if insn.mnemonic in ("ldr", "ldr.w") and "[pc" in insn.op_str:
            m = re.search(r"\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]", insn.op_str)
            if m:
                imm = int(m.group(1), 0)
                tgt = insn.address + 8 + imm
                if BASE <= tgt < BASE + len(B) - 4:
                    val = struct.unpack_from("<I", B, tgt - BASE)[0]
                    cs = read_cstr_va(val)
                    note = f" ; [0x{tgt:08X}]=0x{val:08X}" + (f' "{cs}"' if cs else "")
                else:
                    note = f" ; [0x{tgt:08X}] (outside OBMI)"
        elif insn.mnemonic == "adr":
            m = re.search(r"#(-?0x[0-9a-fA-F]+|-?\d+)", insn.op_str)
            if m:
                tgt = insn.address + 8 + int(m.group(1), 0)
                cs = read_cstr_va(tgt)
                note = f" ; 0x{tgt:08X}" + (f' "{cs}"' if cs else "")
        elif insn.mnemonic in ("b", "bl", "blx", "b.w", "bl.w", "beq", "bne", "bhi", "bls", "bgt", "ble", "bcs", "bcc", "bge", "blt", "bmi", "bpl", "bvs", "bvc"):
            note = " ; --> target"
        raw = insn.bytes.hex()
        print(f"0x{insn.address:08X}: {raw:8s} {insn.mnemonic:8s} {insn.op_str}{note}")


def find_literal_refs(val):
    pat = struct.pack("<I", val)
    out = []
    i = B.find(pat)
    while i != -1:
        out.append(BASE + i)
        i = B.find(pat, i + 1)
    return out


def find_code_refs(target):
    """Find B/BL instructions (A32) and literal-pool words pointing at target."""
    out = []
    for off in range(0, len(B) - 3, 4):
        va = BASE + off
        w = struct.unpack_from("<I", B, off)[0]
        # B/BL immediate A320: bits 27:25 = 101
        if (w & 0x0E000000) == 0x0A000000:
            imm24 = w & 0xFFFFFF
            if imm24 & 0x800000:
                imm24 -= 0x1000000
            tgt = (va + 8 + (imm24 << 2)) & 0xFFFFFFFF
            if tgt == target:
                op = "BL" if (w & 0x01000000) else "B"
                cond = (w >> 28) & 0xF
                out.append((va, op if cond == 0xE else op + f"(cond={cond:X})"))
    for lit in find_literal_refs(target):
        out.append((lit, "LITERAL"))
    return out


def main():
    cmd = sys.argv[1]
    if cmd == "dis":
        s = int(sys.argv[2], 0)
        e = int(sys.argv[3], 0)
        out = sys.argv[4] if len(sys.argv) > 4 else None
        if out:
            old = sys.stdout
            sys.stdout = open(out, "w", encoding="utf-8")
            dis(s, e)
            sys.stdout.close()
            sys.stdout = old
            print("wrote", out)
        else:
            dis(s, e)
    elif cmd == "refs":
        for a in sys.argv[2:]:
            v = int(a, 0)
            rs = find_literal_refs(v)
            print(f"0x{v:08X}: literal occurrences at {[hex(x) for x in rs]}")
    elif cmd == "callers":
        for a in sys.argv[2:]:
            v = int(a, 0)
            rs = find_code_refs(v)
            print(f"0x{v:08X}: refs {[(hex(x), k) for x, k in rs]}")
    elif cmd == "hexdump":
        off = int(sys.argv[2], 0)
        ln = int(sys.argv[3], 0)
        for i in range(0, ln, 16):
            chunk = RAW[off + i: off + i + 16]
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)
            print(f"{off + i:08X}: {chunk.hex(' '):47s}  {asc}")
    elif cmd == "str":
        va = int(sys.argv[2], 0)
        print(repr(read_cstr_va(va)))


if __name__ == "__main__":
    main()

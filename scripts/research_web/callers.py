# -*- coding: utf-8 -*-
"""Find BL/B callers of a target VA in a Thumb segment (heuristic scan at 2-byte boundaries).

Usage:
  python callers.py <seg> <target_va>              # callers of target
  python callers.py <seg> --callees <start> <end>  # calls inside a range
  python callers.py <seg> --any                     # list all call-like targets
"""
import sys, struct, re, os
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}
_cache = {}

def load(seg):
    if seg not in _cache:
        base = SEG[seg]
        b = open(os.path.join(R, f"lzma_{seg}.bin"), "rb").read()
        _cache[seg] = (b, base)
    return _cache[seg]

def scan_branches(seg):
    key = ("br", seg)
    if key in _cache:
        return _cache[key]
    b, base = load(seg)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    out = []
    n = len(b)
    for i in range(0, n - 4, 2):
        hw = struct.unpack_from("<H", b, i)[0]
        if not (0xF000 <= hw <= 0xF7FF or 0xE000 <= hw <= 0xE7FF or 0x9000 <= hw <= 0x9FFF or 0xD000 <= hw <= 0xDFFF):
            continue
        # Dxxx/9xxx are conditional branch B<cond>; capstone emits b<cond> with target
        insns = list(md.disasm(b[i:i+4], base + i, count=1))
        if not insns:
            continue
        ins = insns[0]
        if ins.mnemonic.startswith(("bl", "b.")) or ins.mnemonic in ("bl", "b", "blx"):
            if "#" in ins.op_str:
                try:
                    tgt = int(ins.op_str.split("#")[1], 0)
                except Exception:
                    continue
                out.append((ins.address, ins.mnemonic, tgt))
    _cache[key] = out
    return out

if __name__ == "__main__":
    seg = sys.argv[1]
    if sys.argv[2] == "--callees":
        s, e = int(sys.argv[3], 16), int(sys.argv[4], 16)
        for ia, m, t in scan_branches(seg):
            if s <= ia <= e and m.startswith("bl"):
                print(f"0x{ia:08X} {m} -> 0x{t:08X}")
        sys.exit(0)
    target = int(sys.argv[2], 16)
    cs = [(ia, m, t) for ia, m, t in scan_branches(seg) if t == target and m.startswith("bl")]
    print(f"target 0x{target:08X}: {len(cs)} BL callers")
    for ia, m, t in cs:
        print(f"  0x{ia:08X} {m}")

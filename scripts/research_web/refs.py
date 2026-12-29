# -*- coding: utf-8 -*-
"""Heuristic Thumb xref scanner for an unpacked segment (ADR + literal pool LDR).

Usage:
  python refs.py <seg> str <substring>
  python refs.py <seg> va <0xVA> [<0xVA>...]
  python refs.py <seg> near <start_va> <end_va>   # list refs to strings in a VA range

Scans every 2-byte aligned halfword. False positives possible from data, but
real code shows up because target must resolve to the requested VA.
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

def read_cstr(b, base, va, maxlen=200):
    if base <= va < base + len(b):
        off = va - base
        end = b.find(b"\x00", off, min(len(b), off + maxlen))
        if end > off:
            try:
                t = b[off:end].decode("ascii")
                if all(32 <= ord(c) < 127 or c in "\t\r\n" for c in t):
                    return t
            except Exception:
                pass
    return None

def scan_all_refs(seg):
    """Return list of (insn_addr, kind, target_va)."""
    key = ("refs", seg)
    if key in _cache:
        return _cache[key]
    b, base = load(seg)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    out = []
    n = len(b)
    i = 0
    while i < n - 4:
        hw = struct.unpack_from("<H", b, i)[0]
        ln = 4
        kind = None
        if 0x4800 <= hw <= 0x4FFF or hw == 0xF8DF:
            kind = "ldr"
        elif 0xA000 <= hw <= 0xA7FF or hw == 0xF20F or hw == 0xF6AF:
            kind = "adr"
        else:
            # Thumb2 adr.w can be 0xF20F / 0xF6AF (adr.w) only
            i += 2
            continue
        insns = list(md.disasm(b[i:i+ln], base + i, count=1))
        if insns:
            ins = insns[0]
            if ins.mnemonic.startswith("ldr") and "[pc" in ins.op_str:
                m = re.search(r"\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]", ins.op_str)
                if m:
                    imm = int(m.group(1), 0)
                    pool = ((ins.address + 4) & ~3) + imm
                    if base <= pool < base + n - 4:
                        val = struct.unpack_from("<I", b, pool - base)[0]
                        out.append((ins.address, "ldr", val, pool))
            elif ins.mnemonic == "adr" and "#" in ins.op_str:
                try:
                    imm = int(ins.op_str.split("#")[1].split(",")[0], 0)
                except Exception:
                    imm = None
                if imm is not None:
                    tgt = ((ins.address + 4) & ~3) + imm
                    out.append((ins.address, "adr", tgt, None))
        i += 2
    _cache[key] = out
    return out

def refs_to_va(seg, va):
    b, base = load(seg)
    hits = [(ia, kind, pool) for ia, kind, val, pool in scan_all_refs(seg) if val == va]
    return hits

def fmt_hit(seg, ins_addr, kind, pool=None):
    b, base = load(seg)
    if kind == "ldr":
        val = struct.unpack_from("<I", b, pool - base)[0]
        s = read_cstr(b, base, val)
        return f"0x{ins_addr:08X} LDR pool=0x{pool:08X} -> 0x{val:08X} {repr(s) if s else ''}"
    # adr: recompute target
    return f"0x{ins_addr:08X} ADR"

if __name__ == "__main__":
    seg = sys.argv[1]
    mode = sys.argv[2]
    if mode == "str":
        b, base = load(seg)
        sub = sys.argv[3]
        seen = set()
        for m in re.finditer(rb"[\x20-\x7e]{4,}", b):
            s = m.group().decode()
            if sub in s and m.start() not in seen:
                seen.add(m.start())
                va = base + m.start()
                hits = refs_to_va(seg, va)
                print(f"STR 0x{va:08X} {s[:120]!r} refs={len(hits)}")
                for ia, kind, pool in hits[:20]:
                    print(f"     {fmt_hit(seg, ia, kind, pool)}")
    elif mode == "va":
        for a in sys.argv[3:]:
            va = int(a, 16)
            hits = refs_to_va(seg, va)
            print(f"=== VA 0x{va:08X} refs={len(hits)}")
            for ia, kind, pool in hits[:60]:
                print(f"     {fmt_hit(seg, ia, kind, pool)}")

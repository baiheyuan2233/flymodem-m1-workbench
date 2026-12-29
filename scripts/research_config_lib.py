# -*- coding: utf-8 -*-
"""Static analysis helpers for the config-only bypass research (CODE_PL/OSLO, Thumb-2)."""
import os, struct, re, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

ROOT = r'<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research'
UNP = os.path.join(ROOT, 'unpacked')
RAW = os.path.join(ROOT, 'm1_orig_backup_readonly.bin')

# only the main OSLO executable segments (bases confirmed by call/literal targets)
SEGS = [
    ('CODE_PS',   'lzma_0x062000.bin', 0x06002000),
    ('CODEPSB',   'lzma_0x0B8000.bin', 0x060E2000),
    ('CODEPSC',   'lzma_0x0CF000.bin', 0x061C2000),
    ('CODEPSD',   'lzma_0x0F3000.bin', 0x062C2000),
    ('CODE_AP',   'lzma_0x10B000.bin', 0x063A2000),
    ('CODE_NT',   'lzma_0x173000.bin', 0x064A2000),
    ('CODE_PL',   'lzma_0x1E9000.bin', 0x06592000),
    ('CODEPLB',   'lzma_0x23A000.bin', 0x06772000),
    ('AREMAIN',   'lzma_0x2C1000.bin', 0x0688B294),
]
# non-executable unpacked blobs: mapping unknown, scan raw content only
OTHER_SEGS = ['lzma_0x3B1000.bin','lzma_0x3FE000.bin','lzma_0x444000.bin','lzma_0x45E000.bin',
              'lzma_0x471000.bin','lzma_0x477000.bin','lzma_0x48E9A0.bin','lzma_0x491528.bin',
              'lzma_0x4C6230.bin','lzma_0x4C74E4.bin','lzma_0x4C82DC.bin','lzma_0x4C9AD0.bin',
              'lzma_0x4D375C.bin','lzma_0x4D67C4.bin','lzma_0x4D7944.bin','lzma_0x4D8160.bin',
              'lzma_0x4DB410.bin','lzma_0x4DCD80.bin','lzma_0x4E2C80.bin','lzma_0x4E411C.bin',
              'lzma_0x4E505C.bin','lzma_0x4E57E0.bin','lzma_0x4E5F08.bin','lzma_0x4E8650.bin',
              'lzma_0x4EA498.bin','lzma_0x50009C.bin','lzma_0x5046A4.bin','lzma_0x520000.bin']

_cache = {}

def seg_bytes(fn):
    if fn not in _cache:
        _cache[fn] = open(os.path.join(UNP, fn), 'rb').read()
    return _cache[fn]

def seg_by_name(name):
    for n, fn, base in SEGS:
        if n == name:
            return fn, base, seg_bytes(fn)
    raise KeyError(name)

def read_file(fn):
    return seg_bytes(fn)

def seg_of(va):
    for n, fn, base in SEGS:
        b = seg_bytes(fn)
        if base <= va < base + len(b):
            return n, fn, base
    return None

def cstr(va, maxlen=200):
    s = seg_of(va)
    if not s:
        return None
    _, fn, base = s
    b = seg_bytes(fn)
    off = va - base
    end = b.find(b'\x00', off, min(len(b), off + maxlen))
    if end <= off:
        return None
    raw = b[off:end]
    if all(32 <= c < 127 or c in (9, 10, 13) for c in raw):
        return raw.decode('ascii', 'ignore')
    return None

def u32_at(va):
    s = seg_of(va)
    if not s:
        return None
    _, fn, base = s
    b = seg_bytes(fn)
    o = va - base
    if o < 0 or o + 4 > len(b):
        return None
    return struct.unpack_from('<I', b, o)[0]

def find_literals(value, exact=True, lo=None, hi=None, code_only=True, align=4):
    """Find literal pool words equal to value (or inside [lo,hi)) in code segments.
    Returns list of (seg, va_of_literal, value)."""
    res = []
    if lo is None:
        lo = hi = value
    for n, fn, base in SEGS:
        b = seg_bytes(fn)
        start = 0
        if align == 4:
            start = (-base) & 3
        for o in range(start, len(b) - 3, align):
            v = struct.unpack_from('<I', b, o)[0]
            if lo <= v <= hi:
                res.append((n, base + o, v))
    return res

def decode_callers(target, names=None):
    """Find Thumb BL/BLX immediate call sites to target in code segs."""
    res = []
    for n, fn, base in SEGS:
        if names and n not in names:
            continue
        b = seg_bytes(fn)
        for o in range(0, len(b) - 4, 2):
            hw1, hw2 = struct.unpack_from('<HH', b, o)
            if (hw1 & 0xF800) != 0xF000 or (hw2 & 0xC000) != 0xC000:
                continue
            S = (hw1 >> 10) & 1; imm10 = hw1 & 0x3FF
            J1 = (hw2 >> 13) & 1; J2 = (hw2 >> 11) & 1; imm11 = hw2 & 0x7FF
            I1 = 1 ^ (J1 ^ S); I2 = 1 ^ (J2 ^ S)
            imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
            if S: imm -= (1 << 25)
            dest = (base + o + 4 + imm) & 0xFFFFFFFF
            if dest == target or (target is not None and abs(dest - target) < 2):
                res.append((n, base + o, dest))
    return res

MD = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
MD.detail = True

def _annot(ins, fn, base):
    note = ''
    b = seg_bytes(fn)
    try:
        if ins.mnemonic == 'adr':
            tgt = ins.address + 4 + ins.operands[1].imm
            s = cstr(tgt)
            note = f' ; 0x{tgt:08X}' + (f' "{s}"' if s else '')
        elif ins.mnemonic.startswith('ldr') and '[pc' in ins.op_str:
            disp = None
            for op in ins.operands:
                if op.type == 3:
                    disp = op.mem.disp
            if disp is not None:
                lit = ((ins.address + 4) & ~3) + disp
                o = lit - base
                if 0 <= o <= len(b) - 4:
                    val = struct.unpack_from('<I', b, o)[0]
                    note = f' ; [0x{lit:08X}]=0x{val:08X}'
                    s = cstr(val)
                    if s:
                        note += f' "{s}"'
    except Exception:
        pass
    return note

def disasm(va_start, va_end, seg_name=None, out=print, annotate=True):
    """Disassemble [va_start, va_end) inside one segment (default locate by start)."""
    found = None
    if seg_name:
        for n, fn, base in SEGS:
            if n == seg_name:
                found = (n, fn, base); break
    if found is None:
        s = seg_of(va_start)
        if s:
            n, fn, base = s
            found = (n, fn, base)
    if found is None:
        raise ValueError(f'no segment for 0x{va_start:X}')
    n, fn, base = found
    b = seg_bytes(fn)
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
    md.detail = True
    lines = []
    for ins in md.disasm(b[va_start - base:va_end - base], va_start):
        note = _annot(ins, fn, base) if annotate else ''
        lines.append(f'0x{ins.address:08X}: {ins.bytes.hex():10s} {ins.mnemonic:8s} {ins.op_str}{note}')
        if out:
            out(lines[-1])
    return lines

def hexdump(va, n):
    s = seg_of(va)
    if not s:
        return ''
    _, fn, base = s
    b = seg_bytes(fn)
    o = va - base
    return b[o:o+n].hex(' ')

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'lit':
        lo = int(sys.argv[2], 0); hi = int(sys.argv[3], 0) if len(sys.argv) > 3 else lo
        for n, va, v in find_literals(None, lo=lo, hi=hi):
            print(f'{n:9s} lit@0x{va:08X} = 0x{v:08X}')
    elif cmd == 'callers':
        t = int(sys.argv[2], 0)
        for n, va, d in decode_callers(t):
            print(f'{n:9s} call@0x{va:08X} -> 0x{d:08X}')
    elif cmd == 'dis':
        a = int(sys.argv[2], 0); z = int(sys.argv[3], 0)
        sn = sys.argv[4] if len(sys.argv) > 4 else None
        disasm(a, z, sn)

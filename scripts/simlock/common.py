# -*- coding: utf-8 -*-
"""Shared helpers for CODE_PL / OSLO segment analysis (capstone, Thumb-2)."""
import struct, os, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT = r'<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research'
UNPACKED = os.path.join(ROOT, 'unpacked')

# segment name -> (file, load base, size)
SEGS = {
    'CODE_PS':   ('lzma_0x062000.bin', 0x06002000, 0x56000),
    'CODEPSB':   ('lzma_0x0B8000.bin', 0x060E2000, 0x17000),
    'CODEPSC':   ('lzma_0x0CF000.bin', 0x061C2000, 0x24000),
    'CODEPSD':   ('lzma_0x0F3000.bin', 0x062C2000, 0x18000),
    'CODE_AP':   ('lzma_0x10B000.bin', 0x063A2000, 0x68000),
    'CODE_NT':   ('lzma_0x173000.bin', 0x064A2000, 0x76000),
    'CODE_PL':   ('lzma_0x1E9000.bin', 0x06592000, 0x51000),
    'CODEPLB':   ('lzma_0x23A000.bin', 0x06772000, 0x87000),
}
BASE_PL = 0x06592000
BASE_AP = 0x063A2000
BASE_NT = 0x064A2000
BASE_PLB = 0x06772000

_cache = {}

def seg_bytes(name):
    if name not in _cache:
        _cache[name] = open(os.path.join(UNPACKED, SEGS[name][0]), 'rb').read()
    return _cache[name]

def load_pl():
    return seg_bytes('CODE_PL')

def read_cstr_from(blob, base, va, maxlen=160):
    if not (base <= va < base + len(blob)):
        return None
    off = va - base
    end = blob.find(b'\x00', off, min(len(blob), off + maxlen))
    if end <= off:
        return None
    s = blob[off:end]
    if all(32 <= c < 127 or c in (9, 10, 13) for c in s):
        return s.decode('ascii', 'ignore')
    return None

def seg_of(va):
    for name, (f, base, size) in SEGS.items():
        if base <= va < base + len(seg_bytes(name)):
            return name
    return None

def cstr(va, maxlen=160):
    """Read C string from whichever unpacked segment contains va."""
    for name, (f, base, size) in SEGS.items():
        blob = seg_bytes(name)
        if base <= va < base + len(blob):
            return read_cstr_from(blob, base, va, maxlen)
    return None

def read_bytes_va(va, n):
    for name, (f, base, size) in SEGS.items():
        blob = seg_bytes(name)
        if base <= va < base + len(blob):
            off = va - base
            return blob[off:off + n]
    return None

def u32_va(va):
    b = read_bytes_va(va, 4)
    return struct.unpack('<I', b)[0] if b and len(b) == 4 else None

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True

def decode_bl(off, blob, base):
    """Return (dest, is_bl, is_blx) for Thumb-2 BL at file offset off, else None."""
    if off + 4 > len(blob):
        return None
    hw1, hw2 = struct.unpack_from('<HH', blob, off)
    # BL / BLX immediate: 11110 S imm10 | 11 J1 1 J2 imm11  (BL)
    #                         11110 S imm10 | 11 J1 0 J2 imm11  (BLX, hw2 bit12=0)
    if (hw1 & 0xF800) != 0xF000:
        return None
    if (hw2 & 0xC000) == 0xC000:
        S = (hw1 >> 10) & 1
        imm10 = hw1 & 0x3FF
        J1 = (hw2 >> 13) & 1
        J2 = (hw2 >> 11) & 1
        imm11 = hw2 & 0x7FF
        I1 = 1 ^ (J1 ^ S)
        I2 = 1 ^ (J2 ^ S)
        imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
        if S:
            imm -= (1 << 25)
        return ((base + off + 4 + imm) & 0xFFFFFFFF, (hw2 & 0x1000) != 0)
    return None

def scan_xrefs(target, seg='CODE_PL', also_data=False):
    """All BL/BLX calls to target from segment. Returns list of call-site vas."""
    blob = seg_bytes(seg)
    base = SEGS[seg][1]
    res = []
    for off in range(0, len(blob) - 4, 2):
        d = decode_bl(off, blob, base)
        if d and d[0] == target:
            res.append(base + off)
    if also_data:
        # direct literal references
        for off in range(0, len(blob) - 4, 4):
            v = struct.unpack_from('<I', blob, off)[0]
            if v == target:
                res.append(base + off)
    return res

def scan_literal_refs(value, seg='CODE_PL', want_va=False):
    blob = seg_bytes(seg)
    base = SEGS[seg][1]
    res = []
    for off in range(0, len(blob) - 4, 4):
        if struct.unpack_from('<I', blob, off)[0] == value:
            res.append(base + off)
    return res

def annotate(insn, blob, base):
    """Return annotation for ADR / LDR literal operands."""
    note = ''
    try:
        if insn.mnemonic == 'adr':
            imm = insn.operands[1].imm
            target = insn.address + 4 + imm
            s = read_cstr_from(blob, base, target)
            note = f' ; 0x{target:08X}' + (f' "{s}"' if s else '')
        elif insn.mnemonic.startswith('ldr') and '[pc' in insn.op_str:
            # find literal address from operand or op_str
            imm = None
            for op in insn.operands:
                if op.type == 3:  # ARM_OP_MEM
                    imm = op.mem.disp
            if imm is not None:
                target = ((insn.address + 4) & ~3) + imm
                val = u32_va(target)
                if val is not None:
                    note = f' ; [0x{target:08X}]=0x{val:08X}'
                    s = cstr(val)
                    if s:
                        note += f' "{s}"'
                    else:
                        # check other segments too
                        s2 = cstr(val)
                        if s2:
                            note += f' "{s2}"'
    except Exception:
        pass
    return note

def disasm_range(start, end, blob=None, base=None, stop_at_ret=False):
    if blob is None:
        blob = load_pl(); base = BASE_PL
    out = []
    for insn in md.disasm(blob[start - base:end - base], start):
        note = annotate(insn, blob, base)
        out.append((insn.address, insn.bytes.hex(), insn.mnemonic, insn.op_str, note))
        if stop_at_ret and insn.mnemonic in ('pop', 'bx', 'b') and insn.address != start:
            pass
    return out

def fmt(out):
    lines = []
    for addr, hx, mn, op, note in out:
        lines.append(f'0x{addr:08X}: {hx:<10s} {mn:<8s} {op}{note}')
    return '\n'.join(lines)

def hexdump(blob, base, start, end):
    out = []
    for va in range(start, end, 16):
        off = va - base
        c = blob[off:off + 16]
        asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
        out.append(f'0x{va:08X}: {c.hex(" "):<48s} {asc}')
    return '\n'.join(out)

def find_func_start(target, blob=None, base=None, max_back=0x400):
    """Heuristic: walk backward from target to nearest function prologue (push {..,lr} or push.w)."""
    if blob is None:
        blob = load_pl(); base = BASE_PL
    cands = []
    for off in range(target - base - 2, max(0, target - base - max_back), -2):
        hw = struct.unpack_from('<H', blob, off)[0]
        # 16-bit push {..., lr}: 1011 010x xxxx xxxx with lr bit (bit8)
        if (hw & 0xFF00) == 0xB500 and (hw & 0x0100):
            cands.append(base + off)
        # 32-bit push.w {..., lr}: first halfword 1110 1001 0010 1101 (0xE92D)
        if hw == 0xE92D:
            hw2 = struct.unpack_from('<H', blob, off + 2)[0]
            if hw2 & 0x4000:  # lr in reglist
                cands.append(base + off)
    return cands[:10]

def is_push_prologue(off, blob):
    hw = struct.unpack_from('<H', blob, off)[0]
    if (hw & 0xFF00) == 0xB500 and (hw & 0x0100):
        return True
    if hw == 0xE92D:
        hw2 = struct.unpack_from('<H', blob, off + 2)[0]
        return bool(hw2 & 0x4000)
    return False

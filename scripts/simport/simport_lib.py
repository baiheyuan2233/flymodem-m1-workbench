# -*- coding: utf-8 -*-
"""Shared helpers for simport static analysis (read-only)."""
import os, re, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

RES = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
UNP = os.path.join(RES, "unpacked")
WEB = os.path.join(RES, "web")
RAW = os.path.join(RES, "m1_orig_backup_readonly.bin")
ANTI = os.path.join(RES, "m1_anticloud_readback.bin")

# file -> (load base, label, kind)
SEGS = {
    "lzma_0x062000.bin": (0x06002000, "CODE_PS", "code"),
    "lzma_0x0B8000.bin": (0x060E2000, "CODEPSB", "code"),
    "lzma_0x0CF000.bin": (0x061C2000, "CODEPSC", "code"),
    "lzma_0x0F3000.bin": (0x062C2000, "CODEPSD", "code"),
    "lzma_0x10B000.bin": (0x063A2000, "CODE_AP", "code"),
    "lzma_0x173000.bin": (0x064A2000, "CODE_NT", "code"),
    "lzma_0x1E9000.bin": (0x06592000, "CODE_PL", "code"),
    "lzma_0x23A000.bin": (0x06772000, "CODEPLB", "code"),
    "lzma_0x2C1000.bin": (0x0689E434, "AREMAIN?", "data"),
}

# files used for plaintext search on full dump
TEXTS = {}

def load(fn):
    if fn not in TEXTS:
        p = fn if os.path.isabs(fn) else os.path.join(UNP, fn)
        TEXTS[fn] = open(p, "rb").read()
    return TEXTS[fn]

def seg(name):
    """Return (bytes, base, label)."""
    if name in SEGS:
        base, label, _ = SEGS[name]
        return load(name), base, label
    raise KeyError(name)

def cstr(b, va, base, maxlen=200):
    if base <= va < base + len(b):
        off = va - base
        end = b.find(b"\x00", off, min(len(b), off + maxlen))
        if end > off:
            s = b[off:end]
            if all(32 <= c < 127 or c in (9, 10, 13) for c in s):
                return s.decode("ascii", "ignore")
    return None

def find_all(blob, pat):
    out = []
    start = 0
    while True:
        i = blob.find(pat, start)
        if i < 0:
            break
        out.append(i)
        start = i + 1
    return out

def cstr_at(blob, off, maxlen=300):
    end = blob.find(b"\x00", off, min(len(blob), off + maxlen))
    if end < 0:
        end = min(len(blob), off + maxlen)
    s = blob[off:end]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in s)

def dump_ctx(blob, off, before=48, after=120):
    s = blob[max(0, off - before):min(len(blob), off + after)]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in s)

def litrefs(blob, base, va):
    """Find 4-byte little-endian literals equal to va (aligned)."""
    pat = struct.pack("<I", va)
    res = []
    for i in range(0, len(blob) - 4, 4):
        if blob[i:i + 4] == pat:
            res.append(base + i)
    return res

def thumb_bl_callers(blob, base, target):
    """Scan for Thumb BL/B.W instructions whose target == target."""
    res = []
    for off in range(0, len(blob) - 4, 2):
        hw1, hw2 = struct.unpack_from("<HH", blob, off)
        if (hw1 & 0xF800) == 0xF000 and (hw2 & 0xD000) == 0xD000:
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
            if ((base + off + 4 + imm) & 0xFFFFFFFF) == target:
                res.append(base + off)
    return res

_md = None
def md():
    global _md
    if _md is None:
        _md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
        _md.detail = False
    return _md

def disasm(blob, base, va_start, va_end, annotate=True, max_insn=4000):
    """Disassemble Thumb range; annotate ADR / literal LDR and BL targets with strings."""
    out = []
    for insn in md().disasm(blob[va_start - base:va_end - base], va_start):
        note = ""
        if annotate:
            try:
                if insn.mnemonic == "adr":
                    imm = int(insn.op_str.split("#")[1].split("]")[0], 0)
                    tgt = ((insn.address + 4) & ~3) + imm
                    cs = cstr(blob, tgt, base)
                    note = f" ; 0x{tgt:08X}" + (f' "{cs}"' if cs else "")
                elif insn.mnemonic.startswith("ldr") and "[pc," in insn.op_str:
                    imm = int(insn.op_str.split("#")[1].split("]")[0], 0)
                    tgt = ((insn.address + 4) & ~3) + imm
                    if base <= tgt < base + len(blob) - 4:
                        val = struct.unpack_from("<I", blob, tgt - base)[0]
                        cs = cstr(blob, val, base)
                        note = f" ; [0x{tgt:08X}]=0x{val:08X}" + (f' "{cs}"' if cs else "")
                    else:
                        note = f" ; [0x{tgt:08X}]=<unmapped>"
                elif insn.mnemonic in ("bl", "blx", "b.w", "b") and insn.op_str.startswith("#"):
                    tgt = int(insn.op_str[1:], 0)
                    note = f" ; ->0x{tgt & 0xFFFFFFFF:08X}"
            except Exception:
                pass
        out.append(f"0x{insn.address:08X}: {insn.mnemonic:8s} {insn.op_str}{note}")
        if len(out) >= max_insn:
            out.append("... <truncated>")
            break
    return "\n".join(out)

def map_pc_loads(blob, base):
    """Scan Thumb code and return (literal_loads, adr_targets).
    literal_loads: dict lit_addr -> [code_addr,...] for 16-bit LDR literal and 32-bit LDR.W literal.
    adr_targets: dict data_addr -> [code_addr,...] for 16-bit ADR.
    """
    lit = {}
    adr = {}
    n = len(blob) - 4
    for off in range(0, n, 2):
        hw = struct.unpack_from("<H", blob, off)[0]
        pc = base + off + 4
        a = pc & ~3
        # 16-bit LDR literal: 01001 RRR imm8
        if (hw & 0xF800) == 0x4800:
            imm = (hw & 0xFF) * 4
            tgt = a + imm
            lit.setdefault(tgt, []).append(base + off)
        # 16-bit ADR: 10100 RRR imm8
        elif (hw & 0xF800) == 0xA000:
            imm = (hw & 0xFF) * 4
            tgt = a + imm
            adr.setdefault(tgt, []).append(base + off)
        # 32-bit LDR.W literal: 1111 1000 1101 1111 (0xF8DF)
        elif hw == 0xF8DF and off + 4 <= len(blob):
            hw2 = struct.unpack_from("<H", blob, off + 4)[0]
            imm = hw2 & 0xFFF
            tgt = a + imm
            lit.setdefault(tgt, []).append(base + off)
    return lit, adr


_PCLOAD_CACHE = {}
def pc_refs(blob, base, data_addr):
    key = (id(blob), base)
    if key not in _PCLOAD_CACHE:
        _PCLOAD_CACHE[key] = map_pc_loads(blob, base)
    lit, adr = _PCLOAD_CACHE[key]
    res = []
    if data_addr in lit:
        res += [("ldr", x) for x in lit[data_addr]]
    if data_addr in adr:
        res += [("adr", x) for x in adr[data_addr]]
    return res


def find_ascii_strings(blob, minlen=5):
    """Yield (offset, text) for printable ASCII runs."""
    for m in re.finditer(rb"[\x20-\x7e]{%d,}" % minlen, blob):
        yield m.start(), m.group().decode("ascii", "ignore")

def search_all(needle):
    """Search needle across unpacked segments, web, and full dump; return list of tuples."""
    if isinstance(needle, str):
        needle = needle.encode()
    hits = []
    for fn in sorted(SEGS):
        b = load(fn)
        base, label, _ = SEGS[fn]
        for off in find_all(b, needle):
            hits.append((label, fn, off, base + off if SEGS[fn][2] == "code" else None))
    for fn in sorted(os.listdir(WEB)):
        p = os.path.join(WEB, fn)
        if os.path.isfile(p):
            b = open(p, "rb").read()
            for off in find_all(b, needle):
                hits.append(("WEB:" + fn, fn, off, None))
    try:
        raw = open(RAW, "rb").read()
        for off in find_all(raw, needle):
            hits.append(("FLASH", "raw", off, off))
    except Exception:
        pass
    return hits

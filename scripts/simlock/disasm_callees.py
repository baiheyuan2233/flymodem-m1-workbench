# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

PLB = seg_bytes('CODEPLB')
AP = seg_bytes('CODE_AP')

def dump(seg, start, end, title=''):
    blob = seg_bytes(seg)
    base = SEGS[seg][1]
    print(f'\n===== {title or seg} 0x{start:08X}..0x{end:08X} =====')
    print(fmt(disasm_range(start, end, blob, base)))

# --- CODEPLB libc-like functions ---
for name, va, ln in [
    ('0x67FAAEC', 0x067FAAEC, 0x60),
    ('0x67FCBEC', 0x067FCBEC, 0x60),
    ('0x67FCCFC', 0x067FCCFC, 0x40),
    ('0x67FCC68', 0x067FCC68, 0x40),
    ('0x67FCB34', 0x067FCB34, 0x30),
    ('0x67FCB60', 0x067FCB60, 0x30),
    ('0x67FCBAC', 0x067FCBAC, 0x30),
    ('0x67FCEA0', 0x067FCEA0, 0x60),
    ('0x67FD068', 0x067FD068, 0x60),
    ('0x67FD172', 0x067FD172, 0x60),
    ('0x67FCFAE', 0x067FCFAE, 0x40),
    ('0x67D9F9A', 0x067D9F9A, 0x40),
    ('0x67DA0D8', 0x067DA0D8, 0x40),
    ('0x67DA11C', 0x067DA11C, 0x40),
    ('0x67D9FCA', 0x067D9FCA, 0x40),
]:
    blob = PLB; base = BASE_PLB
    if not (base <= va < base + len(blob)):
        print(f'{name}: not in PLB'); continue
    # find function start candidates
    print(f'\n### {name}  func-start cands: {[hex(x) for x in find_func_start(va, blob, base, 0x40)]}')
    dump('CODEPLB', va, min(va + ln, base + len(blob)), name)

# --- CODE_AP MRD funcs ---
for name, va, ln in [
    ('0x63EA5FE', 0x063EA5FE, 0x80),
    ('0x63EAD52', 0x063EAD52, 0x60),
    ('0x63EB660', 0x063EB660, 0x130),
    ('0x63EB77E', 0x063EB77E, 0x120),
    ('0x63EB1C0', 0x063EB1C0, 0x180),
]:
    blob = AP; base = BASE_AP
    print(f'\n### {name}  func-start cands: {[hex(x) for x in find_func_start(va, blob, base, 0x60)]}')
    print(f'    callers in AP: {[hex(x) for x in scan_xrefs(va, "CODE_AP")][:30]}')
    dump('CODE_AP', va, min(va + ln, base + len(blob)), name)

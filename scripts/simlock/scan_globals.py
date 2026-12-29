# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

PL = load_pl()
PLB = seg_bytes('CODEPLB')
AP = seg_bytes('CODE_AP')

def disasm_arm(seg, start, end, title=''):
    blob = seg_bytes(seg); base = SEGS[seg][1]
    md2 = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    print(f'\n===== {title or seg} (ARM) 0x{start:08X}..0x{end:08X} =====')
    for insn in md2.disasm(blob[start-base:end-base], start):
        note = ''
        # annotate ldr literal / adr
        try:
            if insn.mnemonic == 'ldr' and 'pc' in insn.op_str and '[' in insn.op_str:
                # parse [pc, #imm]
                import re
                m = re.search(r'\[pc,\s*#(-?\d+)\]', insn.op_str)
                if m:
                    target = insn.address + 8 + int(m.group(1))
                    v = u32_va(target)
                    if v is not None:
                        note = f' ; [0x{target:08X}]=0x{v:08X}'
                        s = cstr(v)
                        if s: note += f' "{s}"'
            elif insn.mnemonic == 'adr':
                import re
                m = re.search(r'#(-?\d+)', insn.op_str)
                # capstone resolves adr to absolute? check
                pass
        except Exception:
            pass
        print(f'0x{insn.address:08X}: {insn.bytes.hex():<10s} {insn.mnemonic:<8s} {insn.op_str}{note}')

print('=== ARM-mode callees in CODEPLB ===')
for va, ln, nm in [(0x67FCC68, 0x70, '0x67FCC68'), (0x67FAAEC, 0x70, '0x67FAAEC'),
                   (0x67DA0D8, 0x40, '0x67DA0D8'), (0x67DA11C, 0x40, '0x67DA11C')]:
    disasm_arm('CODEPLB', va, va+ln, nm)

print('\n=== Scan literal-pool refs to globals across segments ===')
for name, val in [('0x06CA31C0', 0x06CA31C0), ('0x06CA31F3', 0x06CA31F3), ('0x06CA31F0', 0x06CA31F0),
                  ('0x06B6C658', 0x06B6C658), ('0x06B6C668', 0x06B6C668), ('0x06B4AE75', 0x06B4AE75)]:
    print(f'-- {name}')
    for seg in SEGS:
        blob = seg_bytes(seg); base = SEGS[seg][1]
        hits = []
        for off in range(0, len(blob)-4, 4):
            if struct.unpack_from('<I', blob, off)[0] == val:
                hits.append(base+off)
        if hits:
            print(f'   {seg}: {[hex(x) for x in hits]}')

print('\n=== Scan CAFE0195 (IMSILIST magic) immediates/literals across segments ===')
for seg in SEGS:
    blob = seg_bytes(seg); base = SEGS[seg][1]
    # literal word
    lit = [base+off for off in range(0, len(blob)-4, 4) if struct.unpack_from('<I', blob, off)[0] == 0xCAFE0195]
    if lit: print(f'   {seg} literal: {[hex(x) for x in lit]}')
    # movw 0x0195 + movt 0xCAFE within 16 bytes
    movw = []
    for off in range(0, len(blob)-4, 2):
        hw1, hw2 = struct.unpack_from('<HH', blob, off)
        # movw imm16: 11110 i 10 0100 imm4 | 0 imm3 Rd imm8  -> (hw1 & 0xFBF0)==0xF240
        if (hw1 & 0xFBF0) == 0xF240:
            imm16 = ((hw1 & 0xF) << 12) | (((hw2 >> 12) & 0x7) << 8) | (hw2 & 0xFF)
            if imm16 == 0x0195:
                # look ahead 8 bytes for movt 0xCAFE
                movw.append(base + off)
    if movw:
        print(f'   {seg} movw 0x0195 at: {[hex(x) for x in movw]}')

print('\n=== prologues around 0x065B1000..0x065B3000 ===')
blob = PL; base = BASE_PL
for va in range(0x065B1000, 0x065B3000):
    off = va - base
    if (off & 1) == 0 and is_push_prologue(off, blob):
        # check preceding is return-ish or data
        prev = blob[off-2:off]
        print(f'   0x{va:08X} prev={prev.hex()}')

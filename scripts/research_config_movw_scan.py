# -*- coding: utf-8 -*-
"""Scan Thumb-2 MOVW/MOVT immediate materialization for addresses in a target window."""
import sys, struct
sys.path.insert(0, r'D:\AI_Workspace\飞猫m1\scripts')
from research_config_lib import SEGS, seg_bytes

def decode_movw_movt(hw1, hw2):
    if (hw1 & 0xFBF0) == 0xF240:
        kind = 'movw'
    elif (hw1 & 0xFBF0) == 0xF2C0:
        kind = 'movt'
    else:
        return None
    i = (hw1 >> 10) & 1
    imm4 = hw1 & 0xF
    imm3 = (hw2 >> 12) & 7
    rd = (hw2 >> 8) & 0xF
    imm8 = hw2 & 0xFF
    imm16 = (imm4 << 12) | (i << 11) | (imm3 << 8) | imm8
    return kind, rd, imm16

def scan(lo, hi):
    res = []
    for n, fn, base in SEGS:
        b = seg_bytes(fn)
        for o in range(0, len(b) - 4, 2):
            if o + 4 > len(b):
                continue
            hw1, hw2 = struct.unpack_from('<HH', b, o)
            d = decode_movw_movt(hw1, hw2)
            if not d:
                continue
            kind, rd, imm16 = d
            if kind == 'movw':
                # pair with movt to same rd within next 12 halfwords
                for o2 in range(o + 4, min(len(b) - 4, o + 4 + 24), 2):
                    hw1b, hw2b = struct.unpack_from('<HH', b, o2)
                    d2 = decode_movw_movt(hw1b, hw2b)
                    if d2 and d2[0] == 'movt' and d2[1] == rd:
                        val = imm16 | (d2[2] << 16)
                        if lo <= val <= hi:
                            res.append((n, base + o, base + o2, rd, val))
                        break
                    # stop if a new movw to same rd starts
                    if d2 and d2[0] == 'movw' and d2[1] == rd:
                        break
    return res

if __name__ == '__main__':
    lo = int(sys.argv[1], 0); hi = int(sys.argv[2], 0) if len(sys.argv) > 2 else lo
    for n, a1, a2, rd, v in scan(lo, hi):
        print(f'{n:9s} movw@0x{a1:08X} movt@0x{a2:08X} r{rd} = 0x{v:08X}')

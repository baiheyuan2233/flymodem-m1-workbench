# -*- coding: utf-8 -*-
import struct, os, re
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()

def dump_words(off, n, label):
    print(f"\n=== {label} @ 0x{off:06X} ===")
    d = raw[off:off+n]
    for i in range(0, len(d), 16):
        c = d[i:i+16]
        words = struct.unpack("<4I", c[:16]) if len(c) >= 16 else ()
        asc = "".join(chr(x) if 32 <= x < 127 else "." for x in c)
        print(f"0x{off+i:06X}: {' '.join(f'{w:08X}' for w in words):36s} {c.hex(' '):<48} {asc}")

dump_words(0x5C0000, 0x140, "TIM1 head")
dump_words(0x5D0000, 0x120, "TIM2 head")
dump_words(0x5C00F0, 0x100, "TIM1 after KCNE")
dump_words(0x5D00F0, 0x100, "TIM2 after KCNE")

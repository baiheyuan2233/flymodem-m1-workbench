# -*- coding: utf-8 -*-
"""Find Thumb BL/B.W targets landing in a VA range, by raw 2-byte halfword scan."""
import sys, struct
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {"0x10B000": 0x063A2000, "0x1E9000": 0x06592000, "0x173000": 0x064A2000, "0x23A000": 0x06772000}
seg = sys.argv[1]; lo = int(sys.argv[2], 16); hi = int(sys.argv[3], 16)
base = SEG[seg]
b = open(f"{R}\\lzma_{seg}.bin", "rb").read()
res = []
for i in range(0, len(b) - 4, 2):
    hw = struct.unpack_from("<H", b, i)[0]
    if 0xF000 <= hw <= 0xF7FF:
        hw2 = struct.unpack_from("<H", b, i + 2)[0]
        if (hw2 & 0xD000) == 0xD000:  # BL (bit12=1); BLX has bit12=0
            S = (hw & 0x7FF) << 12
            j1 = (hw2 >> 13) & 1; j2 = (hw2 >> 11) & 1
            imm = S | (j1 << 11) | (j2 << 10) | ((hw2 & 0x7FF) << 1)
            if imm & 0x200000: imm -= 0x400000
            src = base + i
            tgt = (src + 4 + imm) & 0xFFFFFFFF
            if lo <= tgt <= hi:
                res.append((src, tgt, "BL" if (hw2 & 0x1000) == 0 else "BLX"))
for src, tgt, kind in res:
    print(f"0x{src:08X} {kind} -> 0x{tgt:08X}")

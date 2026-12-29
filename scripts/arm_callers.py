# -*- coding: utf-8 -*-
"""Scan ARM BL callers in OBMI for target VAs."""
import sys, struct, os
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
B = raw[0x6000:0x2CFEC]
BASE = 0x07800000

def scan(targets):
    res = {t: [] for t in targets}
    for off in range(0, len(B) - 4, 4):
        w = struct.unpack_from("<I", B, off)[0]
        if (w & 0xFF000000) == 0xEB000000:  # BL
            imm = w & 0xFFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            dest = (BASE + off + 8 + imm * 4) & 0xFFFFFFFF
            if dest in res:
                res[dest].append(BASE + off)
    return res

if __name__ == "__main__":
    targets = [int(x, 16) for x in sys.argv[1:]]
    res = scan(targets)
    for t in targets:
        print(f"target 0x{t:08X}: {len(res[t])} callers: {[hex(x) for x in res[t]]}")

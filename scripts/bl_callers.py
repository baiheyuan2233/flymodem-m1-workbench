# -*- coding: utf-8 -*-
"""Scan Thumb BL/B.W callers of target VAs in unpacked segments."""
import sys, struct, os
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"
SEG = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}

def scan(seg, targets):
    base = SEG[seg]
    b = open(f"{R}\\lzma_{seg}.bin", "rb").read()
    res = {t: [] for t in targets}
    for off in range(0, len(b) - 4, 2):
        hw1, hw2 = struct.unpack_from("<HH", b, off)
        if (hw1 & 0xF800) != 0xF000:
            continue
        # BL: hw2 bits: 1101 1xxx xxxx xxxx (0xD000 mask 0xD000 == 0xD000) ; B.W: 0x9000
        top = hw2 & 0xD000
        if top == 0xD000:
            S = (hw1 >> 10) & 1; imm10 = hw1 & 0x3FF
            J1 = (hw2 >> 13) & 1; J2 = (hw2 >> 11) & 1; imm11 = hw2 & 0x7FF
            I1 = 1 ^ (J1 ^ S); I2 = 1 ^ (J2 ^ S)
            imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
            if S: imm -= (1 << 25)
            dest = (base + off + 4 + imm) & 0xFFFFFFFF
            if dest in res:
                res[dest].append(base + off)
        elif top == 0x9000:
            S = (hw1 >> 10) & 1; imm10 = hw1 & 0x3FF
            J1 = (hw2 >> 13) & 1; J2 = (hw2 >> 11) & 1; imm11 = hw2 & 0x7FF
            I1 = 1 ^ (J1 ^ S); I2 = 1 ^ (J2 ^ S)
            imm = (S << 24) | (I1 << 23) | (I2 << 22) | (imm10 << 12) | (imm11 << 1)
            if S: imm -= (1 << 25)
            dest = (base + off + 4 + imm) & 0xFFFFFFFF
            if dest in res:
                res[dest].append(base + off)
    for t, c in res.items():
        print(f"target 0x{t:08X}: {len(c)} callers: {[hex(x) for x in c]}")

if __name__ == "__main__":
    seg = sys.argv[1]
    targets = set(int(x, 16) for x in sys.argv[2:])
    print(f"=== callers in {seg} ===")
    scan(seg, targets)

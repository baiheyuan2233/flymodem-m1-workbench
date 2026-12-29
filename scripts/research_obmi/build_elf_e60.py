# -*- coding: utf-8 -*-
import struct, os
BASE = 0x07800000
raw = open(r"D:\AI_Workspace\飞猫m1\artifacts\obmi.bin", "rb").read()
off = 0x1000
ehdr = struct.pack("<16sHHIIIIIHHHHHH",
    b"\x7fELF\x01\x01\x01" + b"\x00" * 9,
    2, 40, 1, 0x07800060, 52, 0, 0x05000000,
    52, 32, 1, 0, 0, 0)
phdr = struct.pack("<IIIIIIII", 1, off, BASE, BASE, len(raw), len(raw), 7, 0x1000)
out = (ehdr + phdr).ljust(off, b"\x00") + raw
p = r"D:\AI_Workspace\飞猫m1\scripts\research_obmi\obmi_arm_e60.elf"
open(p, "wb").write(out)
print("wrote", p, len(out), "entry 0x07800060")

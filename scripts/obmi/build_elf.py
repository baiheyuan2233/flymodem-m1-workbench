# -*- coding: utf-8 -*-
"""Wrap raw OBMI bytes in a minimal ARM32 ELF (PT_LOAD at 0x07800000) so
Windows REA/Ghidra (which only admits PE/MZ/ELF) can analyze it."""
import struct, sys
BASE = 0x07800000
raw = open(r"D:\AI_Workspace\飞猫m1\scripts\obmi\obmi.bin", "rb").read()
off = 0x1000
ehdr = struct.pack("<16sHHIIIIIHHHHHH",
    b"\x7fELF\x01\x01\x01" + b"\x00" * 9,
    2, 40, 1, BASE, 52, 0, 0x05000000,
    52, 32, 1, 0, 0, 0)
phdr = struct.pack("<IIIIIIII", 1, off, BASE, BASE, len(raw), len(raw), 7, 0x1000)
out = ehdr + phdr
out = out.ljust(off, b"\x00") + raw
open(r"D:\AI_Workspace\飞猫m1\scripts\obmi\obmi_arm.elf", "wb").write(out)
print("wrote", len(out), "bytes; base", hex(BASE), "len", hex(len(raw)))

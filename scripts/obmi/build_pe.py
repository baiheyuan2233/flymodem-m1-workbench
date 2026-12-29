# -*- coding: utf-8 -*-
"""Wrap raw OBMI bytes as a minimal ARM32 PE (ImageBase 0x077FF000, section RVA 0x1000
=> OBMI VA 0x07800000) so Ghidra's PE loader can disassemble/decompile it."""
import struct
BASE = 0x07800000
IMAGEBASE = 0x077FF000
raw = open(r"D:\AI_Workspace\飞猫m1\scripts\obmi\obmi.bin", "rb").read()
rawsz = (len(raw) + 0x1FF) & ~0x1FF
out = bytearray(0x200)
# DOS header
out[0:2] = b"MZ"
struct.pack_into("<I", out, 0x3C, 0x80)
# PE signature
out[0x80:0x84] = b"PE\x00\x00"
# COFF header @0x84
struct.pack_into("<HHIIIHH", out, 0x84,
    0x1C0,      # Machine ARM
    1,          # NumberOfSections
    0, 0, 0,
    0xE0,       # SizeOfOptionalHeader
    0x0102)     # Characteristics EXECUTABLE_IMAGE|32BIT_MACHINE
# Optional header @0x98
struct.pack_into("<HBBIIIIII", out, 0x98,
    0x10B, 14, 0, rawsz, 0, 0, 0x1000, 0x1000, 0)
struct.pack_into("<III", out, 0x98 + 28,
    IMAGEBASE, 0x1000, 0x200)
struct.pack_into("<HHHHHH", out, 0x98 + 40,
    6, 0, 0, 0, 6, 0)
struct.pack_into("<IIIIII", out, 0x98 + 52,
    0, 0x28000, 0x200, 0, 3, 0)
struct.pack_into("<IIIIII", out, 0x98 + 72,
    0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
# section header @0x98+0xE0 = 0x178
struct.pack_into("<8sIIIIIIHHI", out, 0x178,
    b".text\x00\x00\x00", 0x26FEC, 0x1000, rawsz, 0x200, 0, 0, 0, 0, 0x60000020)
out += raw.ljust(rawsz, b"\x00")
open(r"D:\AI_Workspace\飞猫m1\scripts\obmi\obmi_arm.pe", "wb").write(out)
print("wrote", len(out), "bytes; PE ARM imagebase", hex(IMAGEBASE))

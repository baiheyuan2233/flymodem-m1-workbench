# -*- coding: utf-8 -*-
import struct, os, re, glob
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
U = os.path.join(R, "unpacked")
BASE = {
    "0x062000": 0x06002000, "0x0B8000": 0x060E2000, "0x0CF000": 0x061C2000, "0x0F3000": 0x062C2000,
    "0x10B000": 0x063A2000, "0x173000": 0x064A2000, "0x1E9000": 0x06592000,
    "0x23A000": 0x06772000, "0x2C1000": 0x0688B294,
}
blobs = {}
for off, base in BASE.items():
    p = os.path.join(U, f"lzma_{off}.bin")
    if os.path.exists(p):
        blobs[off] = (base, open(p, "rb").read())

def va_of(off, va):
    base, b = blobs[off]
    return base + va if base <= va < base + len(b) else None

def find_literal(val, size=4):
    pat = struct.pack("<I", val)
    out = []
    for off, (base, b) in blobs.items():
        for m in re.finditer(re.escape(pat), b):
            out.append((off, base + m.start(), m.start()))
    return out

def find_literal_any(val):
    # search 4-byte little endian, 4-byte aligned or not
    return find_literal(val)

for target, name in [
    (0x06CA31C0, "simlock_state_struct"),
    (0x06B6C658, "g1"),
    (0x06B6C668, "g2"),
    (0x06B6C6F8, "g3"),
    (0x06B4AE75, "debug_flag"),
    (0x06CA31C0 + 0x33, "state+33"),
    (0xCAFE0195, "IMSILIST_type"),
    (0xCAFE0065, "ModelName_type"),
    (0x06CA31C0, "state_again"),
]:
    hits = find_literal(target)
    print(f"\n=== refs to 0x{target:08X} ({name}) === {len(hits)}")
    for off, va, foff in hits[:20]:
        # disassemble 32 bytes before the literal (if in a code section)
        base, b = blobs[off]
        print(f"  file {off} VA 0x{va:08X} (off 0x{foff:06X})")

# find all functions referencing 0xCAFE0195 and 0xCAFE0065
print("\n=== Scan for 'IMSILIST' / 'ModelName' strings and their literal refs in each segment ===")
for off, (base, b) in blobs.items():
    for kw in [b'IMSILIST', b'ModelName', b'autonetflag', b'imsilist']:
        for m in re.finditer(kw, b):
            va = base + m.start()
            lit = struct.pack("<I", va)
            refs = []
            for off2, (base2, b2) in blobs.items():
                for r in re.finditer(re.escape(lit), b2):
                    refs.append((off2, base2 + r.start()))
            print(f"  [{off}] {kw.decode()} str@0x{va:08X}: literal refs {[(o, hex(v)) for o, v in refs[:8]]}")

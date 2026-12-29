# -*- coding: utf-8 -*-
import sys, os, re, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

print("=== 1. AT+CSIM / 80F2EE occurrences across segments ===")
for needle in [b"AT+CSIM", b"80F2EE", b"F2EE", b"CSIM"]:
    print(f"\n-- {needle.decode()} --")
    for label, fn, off, va in search_all(needle):
        if label == "FLASH":
            continue
        blob = load(fn)
        print(f"  {label:12s} off=0x{off:06X} va={('0x%08X'%va) if va else '-'} : {dump_ctx(blob, off, 60, 140)}")

print("\n=== 2. Dump CODE_PL around 0x0661B758 ===")
b, base, _ = seg("lzma_0x1E9000.bin")
off = 0x0661B758 - base
print(f"file off = 0x{off:X}")
print("hex:", b[off-0x40:off+0xC0].hex())
print("ascii:", dump_ctx(b, off, 0x40, 0xC0))
for i in range(-0x40, 0xC0, 16):
    chunk = b[off+i:off+i+16]
    print(f"  0x{0x0661B758+i:08X}: {chunk.hex()}  |{''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}|")

print("\n=== 3. Literal refs to 0x0661B758 / nearby in all code segs ===")
for fn in sorted(SEGS):
    blob = load(fn)
    bs, label, kind = SEGS[fn]
    if kind != "code":
        continue
    for tgt in range(0x0661B740, 0x0661B7B0, 4):
        refs = litrefs(blob, bs, tgt)
        if refs:
            print(f"  {label}: lit 0x{tgt:08X} -> {[hex(x) for x in refs]}")

print("\n=== 4. Search cardType / card_type / fly_card / flycard ===")
for needle in [b"cardType", b"card_type", b"fly_card", b"flycard", b"fly_card_type", b"FM_CARD"]:
    print(f"\n-- {needle.decode()} --")
    for label, fn, off, va in search_all(needle):
        if label == "FLASH":
            continue
        blob = load(fn) if label != "WEB" and not label.startswith("WEB") else open(os.path.join(WEB, fn), "rb").read()
        print(f"  {label:14s} off=0x{off:06X} va={('0x%08X'%va) if va else '-'} : {dump_ctx(blob, off, 60, 120)}")

print("\n=== 5. Search sim_lock_state in all ===")
for label, fn, off, va in search_all(b"sim_lock_state"):
    blob = load(fn) if not label.startswith("WEB") else open(os.path.join(WEB, fn), "rb").read()
    print(f"  {label:12s} off=0x{off:06X} : {dump_ctx(blob, off, 40, 100)}")

# -*- coding: utf-8 -*-
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

PL = load_pl()

print('=== 1. MRD IMSILIST.bin raw layout (orig & readback) ===')
for name in ['m1_orig_backup_readonly.bin', 'm1_anticloud_readback.bin', 'm1_safe_unlock_readback.bin', 'm1_restore_readback.bin']:
    raw = open(os.path.join(ROOT, name), 'rb').read()
    print(f'-- {name}')
    for off in range(0x053CC0, 0x053E10, 16):
        c = raw[off:off+16]
        asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
        print(f'  0x{off:06X}: {c.hex(" "):<48s} {asc}')

print('\n=== 2. Strings around 0x0661BDBE / 0x0661B758 / 0x0663134B ===')
print(hexdump(PL, BASE_PL, 0x0661BD80, 0x0661BE20))
print('...')
print(hexdump(PL, BASE_PL, 0x0661B740, 0x0661B7A0))
print('...')
print(hexdump(PL, BASE_PL, 0x06631330, 0x06631430))
print('...')
print(hexdump(PL, BASE_PL, 0x06631480, 0x06631560))

print('\n=== 3. Exact bytes around target entries ===')
for name, va, pre, post in [
    ('check_imsi_correct', 0x0660E698, 0x20, 0x10),
    ('set_simlock_state', 0x0660E70E, 0x20, 0x10),
    ('0x06606F26', 0x06606F26, 0x40, 0x20),
    ('0x065B19AA ctxt', 0x065B19AA, 0x40, 0x30),
    ('0x065C7B9A', 0x065C7B9A, 0x30, 0x30),
    ('0x06603AE8', 0x06603AE8, 0x30, 0x20),
    ('0x0659C7C4', 0x0659C7C4, 0x40, 0x10),
    ('0x06609E7C-ish', 0x06609E40, 0x30, 0x60),
]:
    print(f'-- {name} @ 0x{va:08X} (off 0x{va-BASE_PL:06X})')
    print(hexdump(PL, BASE_PL, va - pre, va + post))
    print('push prologue candidates backward:', [hex(x) for x in find_func_start(va, PL, BASE_PL, 0x300)])

print('\n=== 4. Callers & xrefs ===')
targets = {
    0x0660E698: 'check_imsi_correct',
    0x0660E70E: 'set_simlock_state',
    0x06606F26: 'test_cfun',
    0x065C7B9A: '0x65C7B9A',
    0x06603AE8: '0x6603AE8',
    0x0659C7C4: '0x659C7C4',
    0x0659C7A4: '0x659C7A4 (state check?)',
}
for t, n in targets.items():
    print(f'{n} 0x{t:08X}: BL callers in PL = {[hex(x) for x in scan_xrefs(t, "CODE_PL")]}')
    print(f'   literal refs in PL      = {[hex(x) for x in scan_literal_refs(t, "CODE_PL")]}')
    for seg in SEGS:
        if seg == 'CODE_PL':
            continue
        c = scan_xrefs(t, seg)
        if c:
            print(f'   BL callers in {seg} = {[hex(x) for x in c]}')

print('\n=== 5. Callee segments ===')
for va in [0x063EB660, 0x063EB77E, 0x063EB1C0, 0x063EA5FE, 0x063EAD52,
           0x067FCBEC, 0x067FAAEC, 0x067FD068, 0x067FD172, 0x067FCEA0, 0x067FCFAE,
           0x067FCCFC, 0x067FCC68, 0x067FCB34, 0x067FCB60, 0x067FCBAC, 0x067FCFA0,
           0x067DA0D8, 0x067D9F9A, 0x067DA11C, 0x067D9FCA]:
    print(f'0x{va:08X}: segment={seg_of(va)}')

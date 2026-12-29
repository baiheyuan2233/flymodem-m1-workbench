# -*- coding: utf-8 -*-
"""Disassemble CODE_PL (or another segment) ranges with string/literal annotations.
Usage: python disas_util.py <file_off_hex> <base_hex> <start_va_hex> <end_va_hex> [--arm]
"""
import sys, struct, re
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_ARM

R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research\unpacked"

def read_cstr(b, base, va, maxlen=160):
    if base <= va < base + len(b):
        off = va - base
        end = b.find(b'\x00', off, min(len(b), off + maxlen))
        if end > off:
            s = b[off:end]
            try:
                t = s.decode('ascii')
                if all(32 <= ord(c) < 127 or c in '\t\r\n' for c in t):
                    return t
            except Exception:
                pass
    return None

def disasm(path, base, start, end, mode=CS_MODE_THUMB, skipdata=True):
    b = open(path, 'rb').read()
    md = Cs(CS_ARCH_ARM, mode)
    md.skipdata = skipdata
    for insn in md.disasm(b[start-base:end-base], start):
        note = ''
        if insn.mnemonic in ('ldr', 'ldr.w') and '[pc' in insn.op_str:
            try:
                # parse [pc, #imm]
                m = re.search(r'\[pc,\s*#(-?0x[0-9a-fA-F]+|-?\d+)\]', insn.op_str)
                if m:
                    imm = int(m.group(1), 0)
                    pc = (insn.address + 4) & ~3 if mode == CS_MODE_THUMB else insn.address + 8
                    tgt = pc + imm
                    if base <= tgt < base + len(b) - 4:
                        val = struct.unpack_from('<I', b, tgt - base)[0]
                        cs = read_cstr(b, base, val)
                        note = f' ; [0x{tgt:08X}]=0x{val:08X}' + (f' "{cs}"' if cs else '')
            except Exception as e:
                note = f' ; lit? {e}'
        elif insn.mnemonic == 'adr':
            m = re.search(r'#(-?0x[0-9a-fA-F]+|-?\d+)', insn.op_str)
            if m:
                imm = int(m.group(1), 0)
                pc = (insn.address + 4) & ~3 if mode == CS_MODE_THUMB else insn.address + 8
                tgt = pc + imm
                cs = read_cstr(b, base, tgt)
                note = f' ; 0x{tgt:08X}' + (f' "{cs}"' if cs else '')
        print(f'0x{insn.address:08X}: {insn.bytes.hex():10s} {insn.mnemonic:8s} {insn.op_str}{note}')

if __name__ == '__main__':
    file_off = sys.argv[1]
    base = int(sys.argv[2], 16)
    start = int(sys.argv[3], 16)
    end = int(sys.argv[4], 16)
    mode = CS_MODE_ARM if '--arm' in sys.argv else CS_MODE_THUMB
    path = R + f"\\lzma_{file_off}.bin"
    disasm(path, base, start, end, mode)

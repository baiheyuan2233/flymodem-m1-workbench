# -*- coding: utf-8 -*-
import struct, re, os
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()

def parse_table(start, end):
    off = start
    while off < end:
        name = raw[off:off+16].split(b'\x00')[0].decode('ascii', 'ignore')
        if not re.match(r'^[A-Za-z0-9_]+$', name) or len(name) < 3:
            # try scan forward to next plausible name
            off += 1
            continue
        val = raw[off+16:off+32]
        words = struct.unpack_from('<4I', val, 0)
        print(f"0x{off:06X} {name:20s} words={[hex(w) for w in words]} bytes={val.hex()}")
        off += 32

print("=== OSLO load table around 0x6183C..0x6195C ===")
parse_table(0x6183C, 0x6195C)

print("\n=== tag/value table 0x61A3C..0x61BE0 (16-byte entries, 8-byte tag + 8-byte value) ===")
off = 0x61A3C
while off < 0x61BE0:
    name = raw[off:off+8].split(b'\x00')[0].decode('ascii', 'ignore')
    if re.match(r'^[A-Za-z0-9_]+$', name) and len(name) >= 3:
        val = raw[off+8:off+16]
        print(f"0x{off:06X} {name:12s} val={val.hex()} u64le=0x{struct.unpack('<Q', val)[0]:016X} u32={[hex(x) for x in struct.unpack('<2I', val)]}")
        off += 16
    else:
        off += 1

print("\n=== LOAD_TABLE_SIGN area 0x617B0..0x6183C ===")
off = 0x617B0
while off < 0x6183C:
    c = raw[off:off+16]
    asc = ''.join(chr(x) if 32 <= x < 127 else '.' for x in c)
    print(f"0x{off:06X}: {c.hex(' '):<48} {asc}")
    off += 16

print("\n=== TIMH records scan: find reversed tags ===")
tags = [b'IMBO', b'ILBR', b'IBRG', b'NBFR', b'HTPO', b'TRAU', b'FF', b'SWTL', b'UFRT', b'WFRT', b'ESUF', b'PDIC', b'IRBT', b'1RDD', b'1MIT', b'2MIT', b'mreT']
for m in re.finditer(rb'[A-Z0-9]{4}', raw[:0x11FC]):
    s = m.group(0)
    if s in tags or s[::-1] in [b'OBMI', b'GRBI', b'RBLI', b'RFBN', b'FOTA', b'OPTH', b'UART', b'FF', b'LTWS', b'TRFU', b'TFWR', b'FUSE', b'CIDP', b'TBRI', b'DDR1', b'TIM1', b'TIM2', b'Term']:
        print(f"0x{m.start():06X}: {s} (rev {s[::-1]})")

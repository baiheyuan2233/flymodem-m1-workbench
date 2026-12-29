# -*- coding: utf-8 -*-
import re, os, struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
obmi = raw[0x6000:0x2CFEC]
BASE = 0x07800000

def find_str(kw):
    m = re.search(kw, obmi)
    return BASE + m.start() if m else None

def all_strings(start=0x24000, end=0x26000, minlen=4):
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, obmi[start:end]):
        off = start + m.start()
        print(f"0x{BASE+off:08X}: {m.group(0).decode('ascii','ignore')[:130]}")

def refs_to(target, start=0, end=0x24000):
    pat = struct.pack("<I", target)
    out = []
    i = obmi.find(pat, start, end)
    while i != -1:
        out.append(BASE + i)
        i = obmi.find(pat, i + 1, end)
    return out

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "strings":
        all_strings()
    else:
        kws = [rb'\[SEC\]Load DTIM1', rb'\[SEC\]Load DTIM2', rb'\[SEC\]Load all DTIMs', rb'\[SEC\]IMAP image validate error', rb'\[SEC\]IMAP image load error',
               rb'IMAP Image Valiate Error', rb'Valiate Error Image ID', rb'MRD FlashAddress Passed to CP', rb'\[OTA\] fotaPara error', rb'\[OTA\]using fotaPara_1', rb'\[OTA\]using fotaPara_2,not copy temp flash,checksum',
               rb'Image_Process flash_address', rb'OEM Key Hash', rb'BootROM OP Mode', rb'\[OTA\]boot33 ota updater,addr', rb'Start decompress CP', rb'LZMA_Decompress start here']
        for kw in kws:
            va = find_str(kw)
            if not va:
                print("NOT FOUND", kw)
                continue
            rs = refs_to(va)
            print(f"\n=== {kw.decode()} @ 0x{va:08X}: literal refs {[hex(x) for x in rs]} ===")
            for r in rs:
                # print 32 bytes before ref in hex (literal pool nearby)
                off = r - BASE
                print("  pool context:", obmi[max(0, off - 32):off + 4].hex())

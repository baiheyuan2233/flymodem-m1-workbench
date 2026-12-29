# -*- coding: utf-8 -*-
import re, os
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
obmi = raw[0x6000:0x2CFEC]
BASE = 0x07800000
print("len", len(obmi), hex(len(obmi)))
kws = rb'verify|sign|rsa|sha|hash|crc|TIM1|TIM2|OSLO|oslo|boot33|fota|FOTA|updater|UPDATER|MRD|mrd|LOAD_TABLE|load_table|cp\.bin|0x5C|0x5c|6fec|2CFEC|image|Image|decomp|lzma|LZMA|DSP|dsp|OEM|OP Mode|flash|Flash|download|Download|0x060000|0x60000'
seen = set()
for m in re.finditer(rb'[\x20-\x7e]{5,}', obmi):
    s = m.group(0)
    if re.search(kws, s):
        va = BASE + m.start()
        if s in seen:
            continue
        seen.add(s)
        print(f"0x{va:08X} (off 0x{m.start():05X}): {s.decode('ascii','ignore')[:140]}")

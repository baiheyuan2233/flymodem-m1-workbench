# -*- coding: utf-8 -*-
import re, os, struct
R = r"<USER_HOME>\.gemini\antigravity\scratch\flymodem-m1-research"
raw = open(os.path.join(R, "m1_orig_backup_readonly.bin"), "rb").read()
obmi = raw[0x6000:0x2CFEC]
BASE = 0x07800000

def find_str(kw):
    m = re.search(kw, obmi)
    return BASE + m.start() if m else None

def refs_to(target):
    pat = struct.pack("<I", target)
    out = []
    i = obmi.find(pat, 0, 0x24000)
    while i != -1:
        out.append(BASE + i)
        i = obmi.find(pat, i + 1, 0x24000)
    return out

for kw in [rb'\*\* OBM DONE JUMP TO UPDATER IMAGE', rb'\[OTA\]updater CRC', rb'\[OTA\]updater address', rb'\[OTA\]found updater_Image', rb'\[OTA\]Not found updater', rb'\[OTA\]Clear asr fota flag', rb'\[OTA\]boot33 ota updater,addr', rb'\[OTA\]boot33 ota updater done', rb'CheckForceDownload', rb'\[OTA\] fotaPara error', rb'\[OTA\]using fotaPara_1', rb'\[OTA\]using fotaPara_2,not copy temp flash,checksum', rb'\[OTA\]GetFlashType', rb'Wait for download', rb'Force USB download', rb'User force download']:
    va = find_str(kw)
    if not va:
        print("NOT FOUND", kw)
        continue
    rs = refs_to(va)
    print(f"{kw.decode():55s} @ 0x{va:08X} refs={[hex(x) for x in rs]}")

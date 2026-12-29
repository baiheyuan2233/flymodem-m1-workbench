# -*- coding: utf-8 -*-
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from simport_lib import *

b, base, _ = seg("lzma_0x1E9000.bin")

def show_refs(addr, name, before=0x140, after=0x30, dis=True):
    rs = pc_refs(b, base, addr)
    print(f"\n### {name} @ 0x{addr:08X}: pc_refs={[('0x%X'%x, t) for t,x in rs]}")
    if dis:
        for t, c in rs[:4]:
            va0 = (c - before) & ~1
            print(f"--- disasm around 0x{c:08X} ---")
            print(disasm(b, base, va0, c + after))

for addr, name in [
    (0x065ED4D8, "AT+CSIM=10,80F2EE0100 str"),
    (0x065ED4F0, "AT+CSIM=10,80F2EE0200 str"),
    (0x065ED508, "AT+CSIM=10,80F2EE0300 str"),
    (0x065ED528, "AT+CSIM=10,80F2EE9100 str"),
    (0x065ED540, "AT+CSIM=10,80F2EE9200 str"),
    (0x065ED558, "AT+CSIM=10,80F2EE9300 str"),
    (0x065ED57C, "AT+CSIM=10,80F2EE9400 str"),
    (0x065ED5D8, "AT+CSIM=10,0B5AFA0005 str"),
    (0x065EDC1C, "AT+CSIM=10,00FC000203 str"),
    (0x0661B7D4, "get_flymodem_card_version name"),
    (0x0661B7EE, "is_valid_version_ext name"),
    (0x0661B803, "fm_get_support_operator name"),
]:
    show_refs(addr, name)

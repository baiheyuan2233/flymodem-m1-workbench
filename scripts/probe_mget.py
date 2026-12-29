# -*- coding: utf-8 -*-
import sys, json
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

s = Sess()
paths = [
    "/m_getSatae?method=fm_get_fly_card",
    "/m_getSatae?method=fm_get_current_support_items",
    "/m_getSatae?method=fm_get_support_operator",
    "/m_getSatae?method=fm_get_device_information",
    "/fm_get_fly_card",
    "/fm_get_current_support_items",
    "/fm_get_support_operator",
]
for p in paths:
    try:
        body = s.raw(p)
        print(f"\n=== {p} ===\n{body[:1500]}")
    except Exception as e:
        print(f"\n=== {p} ERR {e}")

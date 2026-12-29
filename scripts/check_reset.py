# -*- coding: utf-8 -*-
import sys, re, time, urllib.request, urllib.error
sys.path.insert(0, r"D:\AI_Workspace\飞猫m1\scripts")
from probe_live import Sess, BASE

s = Sess()
def run():
    try:
        st = s.get("status1")
    except Exception as e:
        return f"ERR {type(e).__name__}"
    m = re.findall(r"<run_(?:minutes|seconds)>([^<]*)</run_(?:minutes|seconds)>", st)
    return "run=" + ",".join(m) + " mode=" + (re.search(r"<sys_mode>([^<]*)</sys_mode>", st).group(1) if re.search(r"<sys_mode>([^<]*)</sys_mode>", st) else "?")
print("BEFORE", run())
try:
    r = s.get("reset")
    print("GET reset ->", len(r), repr(r[:200]))
except urllib.error.HTTPError as e:
    print("GET reset HTTPError", e.code, repr(e.read()[:200]))
except Exception as e:
    print("GET reset exc", type(e).__name__, str(e)[:120])
for i in range(25):
    time.sleep(1.0)
    print(f"[{i+1}s]", run())

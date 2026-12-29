# -*- coding: utf-8 -*-
"""飞猫 M1 控制台 —— 本地小网页后台（127.0.0.1:8799）。

功能：
  * GET  /                 控制台 HTML（artifacts/m1_console.html）
  * GET  /api/status       M1 实时状态、自动守护状态、当前/上次任务
  * GET  /api/job          当前/上次任务的实时日志
  * POST /api/action       执行修复动作（smart_fix / quick_finish / radio_on /
                           full_unlock / reboot_only / data_check / watch_on / watch_off）
  * 后台“自动守护”线程：设备掉线/被切网后自动执行 smart_fix，并每 10 秒写
    artifacts/m1_soak.csv（长时间稳定性记录）。

启动：pythonw.exe -X utf8 scripts\\m1_console.py      （开机自启用这个）
      python -X utf8 scripts\\m1_console.py --open   （手动启动并打开浏览器）
"""
import os, sys, json, time, socket, threading, subprocess, datetime, traceback, csv, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ART = os.path.join(ROOT, "artifacts")
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import m1_enable as E

HOST = "127.0.0.1"
PORT = 8799
HTML_PATH = os.path.join(ART, "m1_console.html")
SOAK_PATH = os.path.join(ART, "m1_soak.csv")
CONSOLE_LOG = os.path.join(ART, "m1_console.log")
PY = sys.executable
_pyw = os.path.join(os.path.dirname(PY), "pythonw.exe")
PYW = _pyw if os.path.exists(_pyw) else PY

AT_LOCK = threading.RLock()
JOB_LOCK = threading.RLock()
JOB = {"running": False, "kind": None, "title": "", "started": 0.0, "finished": 0.0, "rc": None, "lines": []}
WATCHER_ENABLED = True
STOP_EVENT = threading.Event()
_LAST_STATUS = {}
_STATUS_CACHE = (0.0, None)
_JOB_THREAD = None
_WATCH_THREAD = None
_AUTO_NEXT = 0.0
_AT_LAST_CLOSE = 0.0
_LAST_AT = {"prod": None, "cfun": None, "time": ""}
_AT_SNAPSHOT_TRIED = False

STATE_META = {
    "active": ("已解锁 · 在线", "自备卡已联网，不用操作。", "ok"),
    "inactive": ("未在线 · 需要修复", "M1 现在能连上，但没在联网：可能是刚重启被 fm_card_check 切了，或停在工厂模式待收尾。点「一键智能修复」——它会自动判断，快则 10 秒、必要时约 1 分钟。", "warn"),
    "booting": ("设备启动中 · 等待就绪", "8090 已通但 Web 还没准备好，通常几秒内会恢复；如一直停在这里，点「一键智能修复」。", "info"),
    "guard_cut": ("正常启动 · 被切网", "M1 重启后回到了普通启动，fm_card_check 已把射频切到 CFUN=0。点「一键智能修复」即可（通常会重启一次，约 1 分钟）。", "warn"),
    "factory_boot": ("工厂模式 · 待收尾", "这次启动已经跳过 fm_card_check，但设备还停在工厂模式、射频没开。点「快速收尾」约 10 秒出网。", "warn"),
    "radio_no_ip": ("射频已开 · 还没 IP", "CFUN=1，但还没拨号拿到 IP。稍等几秒；或点「只拉起射频 CFUN=1」/「一键智能修复」。", "info"),
    "offline": ("设备离线", "8090 连不上。检查 USB 数据线 / 供电 / 是否被手机或别的程序占着；再点刷新重试。", "gray"),
    "busy": ("操作进行中…", "正在执行修复流程；请稍候，不要断电或重复点击。", "busy"),
    "unknown": ("状态未识别", "AT 有响应但状态组合不常见。可点「一键智能修复」；仍不行点开日志看看。", "gray"),
}


def log(msg):
    line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(CONSOLE_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ---------------- job manager ----------------
def _jlog(msg):
    line = f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}"
    try: print(line, flush=True)
    except Exception: pass
    with JOB_LOCK:
        JOB["lines"].append(line)
        if len(JOB["lines"]) > 2500:
            JOB["lines"] = JOB["lines"][-2500:]


def job_snapshot(tail=600):
    with JOB_LOCK:
        return {
            "running": JOB["running"], "kind": JOB["kind"], "title": JOB["title"],
            "started": JOB["started"], "finished": JOB["finished"], "rc": JOB["rc"],
            "elapsed": round((time.time() - JOB["started"]) if JOB["started"] else 0, 1),
            "lines": JOB["lines"][-tail:],
        }


def start_job(kind, title, fn):
    global _JOB_THREAD
    with JOB_LOCK:
        if JOB["running"]:
            return False
        JOB.update(running=True, kind=kind, title=title, started=time.time(), finished=0.0, rc=None, lines=[])
    _jlog(f"开始：{title}")
    def runner():
        rc = 1
        try:
            rc = fn()
        except Exception as e:
            _jlog(f"任务异常：{type(e).__name__}: {e}")
            traceback.print_exc()
            rc = -1
        with JOB_LOCK:
            JOB["running"] = False
            JOB["finished"] = time.time()
            JOB["rc"] = rc
        _jlog(f"结束：{title}（rc={rc}）")
    _JOB_THREAD = threading.Thread(target=runner, daemon=True)
    _JOB_THREAD.start()
    return True


def _run_script(script, args):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    path = os.path.join(HERE, script)
    _jlog(f"运行：{script} {' '.join(args)}")
    p = subprocess.Popen([PY, "-u", "-X", "utf8", path] + args, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                         bufsize=1, env=env, cwd=ROOT)
    try:
        for line in p.stdout:
            line = line.rstrip("\r\n")
            if line:
                _jlog(line)
        rc = p.wait()
    except Exception as e:
        _jlog(f"子进程异常：{e}")
        try: p.kill()
        except Exception: pass
        rc = -1
    return rc


# ---------------- sampling / status ----------------
def _sample_live():
    """Web-only state sample.  Deliberately does NOT touch TCP 8090: the M1 AT
    server is fragile when multiple/rapid connections overlap, so 8090 is only
    opened briefly inside explicit actions (see _open_at/_close_at)."""
    t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    s = {"time": t, "reachable": False, "web": None, "web_ok": False}
    try:
        d = E.web_status(None)
        if d:
            d.pop("_sess", None)
            s["web"] = d
            s["web_ok"] = True
            s["reachable"] = True
    except Exception as e:
        s["web_err"] = f"{type(e).__name__}: {e}"
    if not s["web_ok"]:
        # only probe 8090 when Web is unavailable (e.g. still booting / AT-only state)
        try:
            s["reachable"] = E.port_up()
        except Exception:
            pass
    return s


def classify(s):
    if not s or not s.get("reachable"):
        return "offline"
    d = s.get("web")
    if d and E.has_ip(d):
        return "active"
    if d:
        return "inactive"
    return "booting"


def classify_at(prod, cfun, d):
    """Classify with AT + Web information (used inside smart_fix)."""
    if prod == "1" and cfun == "0":
        return "factory_boot"
    if cfun == "1" and E.has_ip(d):
        return "active"
    if cfun == "0" and prod != "1":
        return "guard_cut"
    if cfun == "1" and not E.has_ip(d):
        return "radio_no_ip"
    return "inactive"


def get_status():
    global _STATUS_CACHE, _LAST_STATUS
    if JOB["running"]:
        out = dict(_LAST_STATUS or {})
        out.update({"time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "busy": True,
                    "state": "busy", "state_label": STATE_META["busy"][0], "state_tip": STATE_META["busy"][1],
                    "state_kind": "busy", "auto_watch": WATCHER_ENABLED, "job": job_snapshot(30)})
        return out
    now = time.time()
    if _STATUS_CACHE[1] is not None and now - _STATUS_CACHE[0] < 1.2:
        return _STATUS_CACHE[1]
    with AT_LOCK:
        if JOB["running"]:
            return get_status()
        s = _sample_live()
    st = classify(s)
    label, tip, kind = STATE_META[st]
    out = {
        "time": s["time"], "busy": False, "state": st, "state_label": label, "state_tip": tip, "state_kind": kind,
        "reachable": s["reachable"], "at_port": None, "web_ok": s.get("web_ok", False),
        "prod": _LAST_AT.get("prod"), "cfun": _LAST_AT.get("cfun"), "at_time": _LAST_AT.get("time", ""),
        "web": s.get("web") or {},
        "auto_watch": WATCHER_ENABLED,
        "job": job_snapshot(30),
    }
    _LAST_STATUS = out
    _STATUS_CACHE = (time.time(), out)
    return out


# ---------------- actions (run inside job thread) ----------------
def _at_show(a, cmd, maxwait=2.0):
    r = a.cmd(cmd, maxwait=maxwait)
    txt = " | ".join(x.strip() for x in r.replace("\r", "\n").split("\n") if x.strip())
    _jlog(f">>> {cmd}  ->  {txt}")
    return r


def _wait_for_ip(timeout=35, verify=8):
    t0 = time.time(); d = None; ip = None; last = 0.0
    while time.time() - t0 < timeout:
        d = E.web_status(None)
        if d and E.has_ip(d):
            ip = d["ipv4"]; break
        if time.time() - last > 2.0:
            last = time.time()
            if d:
                _jlog(f"  ... {E.fmt_status(d)}")
            else:
                _jlog("  ... Web 暂不可达，继续等")
        time.sleep(1.0)
    if not ip:
        _jlog(f"  {timeout}s 内没有拿到 IP")
        return None
    _jlog(f"拿到 IP：{ip}（{E.fmt_status(d)}）；再观察 {verify}s 确认稳定 ...")
    t1 = time.time()
    while time.time() - t1 < verify:
        time.sleep(1.5)
        dd = E.web_status(None)
        if not dd or not E.has_ip(dd):
            _jlog("  连接又掉了：" + (E.fmt_status(dd) if dd else "Web 不可达"))
            return None
    _jlog(f"稳定：{E.fmt_status(dd)}")
    return ip


def _at_cooldown():
    """The M1 8090 server can get stuck if connections are opened back-to-back."""
    wait = 2.2 - (time.time() - _AT_LAST_CLOSE)
    if wait > 0:
        time.sleep(wait)


def _open_at():
    _at_cooldown()
    return E.AT(timeout=2.5)


def _close_at(a):
    global _AT_LAST_CLOSE
    try:
        a.close()
    finally:
        _AT_LAST_CLOSE = time.time()


def _set_at(prod, cfun):
    global _AT_SNAPSHOT_TRIED
    _AT_SNAPSHOT_TRIED = True
    _LAST_AT.update(prod=prod, cfun=cfun, time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


def do_quick_finish():
    """工厂模式启动后 / 已跳过守护线程时：AT*PROD=0 -> AT+CFUN=1 -> 等 IP。不会重启。"""
    _jlog("快速收尾：AT*PROD=0 → AT+CFUN=1（不重启）")
    with AT_LOCK:
        try:
            a = _open_at()
        except Exception as e:
            _jlog(f"连不上 8090：{type(e).__name__}: {e}"); return 2
        prod = cfun = None
        try:
            prod = E.at_value(_at_show(a, "AT*PROD?", 1.3), "*PROD")
            cfun = E.at_value(_at_show(a, "AT+CFUN?", 1.3), "+CFUN")
            _set_at(prod, cfun)
            if prod == "1":
                _jlog("确认：当前在工厂模式，准备清标志并拉起射频。")
            _at_show(a, "AT*PROD=0")
            _at_show(a, "AT+CFUN=1")
            p2 = E.at_value(_at_show(a, "AT*PROD?", 1.3), "*PROD")
            c2 = E.at_value(_at_show(a, "AT+CFUN?", 1.3), "+CFUN")
            if p2 is not None: prod = p2
            if c2 is not None: cfun = c2
            _set_at(prod, cfun)
        finally:
            _close_at(a)
    ip = _wait_for_ip(35, 8)
    if ip:
        _jlog(f"RESULT: SUCCESS — 快速收尾完成，IP {ip}")
        return 0
    _jlog("RESULT: FAIL — 快速收尾未成功；请点「一键智能修复」走完整流程。")
    return 6


def do_radio_on():
    """只发 AT+CFUN=1（适用于已经跳过守护线程、prod=0 但射频没开的情况）。"""
    _jlog("只拉起射频：AT+CFUN=1")
    with AT_LOCK:
        try:
            a = _open_at()
        except Exception as e:
            _jlog(f"连不上 8090：{type(e).__name__}: {e}"); return 2
        prod = cfun = None
        try:
            prod = E.at_value(_at_show(a, "AT*PROD?", 1.3), "*PROD")
            cfun = E.at_value(_at_show(a, "AT+CFUN?", 1.3), "+CFUN")
            _set_at(prod, cfun)
            if prod == "1":
                _jlog("当前是工厂模式（*PROD=1），单发 CFUN=1 不会生效；请改用「快速收尾」或「一键智能修复」。")
                return 5
            _jlog(f"当前 CFUN={cfun}；发送 AT+CFUN=1 ...")
            _at_show(a, "AT+CFUN=1")
            c2 = E.at_value(_at_show(a, "AT+CFUN?", 1.3), "+CFUN")
            if c2 is not None: cfun = c2
            _set_at(prod, cfun)
        finally:
            _close_at(a)
    ip = _wait_for_ip(30, 6)
    if ip:
        _jlog(f"RESULT: SUCCESS — IP {ip}")
        return 0
    _jlog("RESULT: FAIL — 30s 内未拿到 IP；建议「一键智能修复」。")
    return 6


def _run_full_unlock_script():
    global _AT_LAST_CLOSE
    _at_cooldown()
    rc = _run_script("m1_enable.py", ["--verify", "20"])
    _AT_LAST_CLOSE = time.time()
    if rc == 0:
        _set_at("0", "1")
    return rc


def do_smart_fix():
    """自动判断：已在线→不动；工厂模式待收尾→快速收尾；正常启动被切→完整解锁。"""
    _jlog("智能修复：先用 Web 状态看一眼 ...")
    d0 = E.web_status(None)
    if d0 and E.has_ip(d0):
        _jlog("已经解锁在线，无需操作。")
        _jlog("  " + E.fmt_status(d0))
        return 0
    t0 = time.time()
    while time.time() - t0 < 15 and not E.port_up():
        time.sleep(0.6)
    if not E.port_up():
        _jlog("8090 / Web 都连不上，设备可能离线。检查 USB 数据线/供电后重试。")
        return 2
    prod = cfun = None
    with AT_LOCK:
        try:
            a = _open_at()
        except Exception as e:
            _jlog(f"8090 能连上但打开 AT 会话失败：{type(e).__name__}: {e}")
        else:
            try:
                prod = E.at_value(_at_show(a, "AT*PROD?", 1.3), "*PROD")
                cfun = E.at_value(_at_show(a, "AT+CFUN?", 1.3), "+CFUN")
            finally:
                _close_at(a)
    d = E.web_status(None)
    if d:
        d.pop("_sess", None)
    st = classify_at(prod, cfun, d)
    _set_at(prod, cfun)
    _jlog(f"当前判定：{st}（*PROD={prod} +CFUN={cfun} web={'有 IP' if (d and E.has_ip(d)) else ('就绪' if d else '无响应')}）")
    if st == "active":
        _jlog("已经解锁在线，无需操作。")
        return 0
    if st == "factory_boot":
        _jlog("检测到「工厂模式启动、守护线程已跳过」→ 走快速收尾（不重启）。")
        rc = do_quick_finish()
        if rc == 0:
            return 0
        _jlog("快速收尾失败，升级为完整解锁周期 ...")
        return _run_full_unlock_script()
    if st == "radio_no_ip":
        _jlog("射频已开但还没 IP → 先发 CFUN=1 再等一等。")
        rc = do_radio_on()
        if rc == 0:
            return 0
        _jlog("仍无 IP，升级为完整解锁周期 ...")
        return _run_full_unlock_script()
    # guard_cut / unknown / inactive → full cycle
    _jlog("需要完整解锁周期（AT*PROD=1 → 重启 → AT*PROD=0 → AT+CFUN=1）...")
    return _run_full_unlock_script()


def do_full_unlock():
    return _run_full_unlock_script()


def do_reboot_only():
    global _AT_LAST_CLOSE
    _jlog("只重启设备：发送 AT+RESET（不主动解锁）")
    with AT_LOCK:
        try:
            a = _open_at()
            try:
                _at_show(a, "AT+RESET", 3.0)
            finally:
                _close_at(a)
        except Exception as e:
            _jlog(f"AT 发送失败：{type(e).__name__}: {e}"); return 2
    _LAST_AT.update(prod=None, cfun=None, time="")
    down = E.wait_port(False, 20); up = E.wait_port(True, 150)
    _jlog(f"port down={down}s, up={up}s")
    _AT_LAST_CLOSE = time.time()
    if up is None:
        _jlog("RESULT: FAIL — 8090 150s 内没回来"); return 4
    _jlog("设备已重启完成。若自动守护开启，会继续自动修复；否则请点「一键智能修复」。")
    return 0


def do_data_check():
    return _run_script("m1_data_check.py", [])


# ---------------- soak logger + watcher thread ----------------
def _soak_write(s, st):
    try:
        header = ["time", "state", "reachable", "prod", "cfun", "at_time", "run_minutes", "run_seconds",
                  "mode", "link", "network", "ipv4", "fly", "op", "rsrp", "band"]
        new = not os.path.exists(SOAK_PATH) or os.path.getsize(SOAK_PATH) == 0
        if not new:
            try:
                with open(SOAK_PATH, "r", encoding="utf-8", errors="replace") as f:
                    first = f.readline().strip()
                if first != ",".join(header):
                    old = SOAK_PATH.replace(".csv", f"_old_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
                    os.replace(SOAK_PATH, old)
                    new = True
            except Exception:
                new = True
        d = s.get("web") or {}
        with open(SOAK_PATH, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(header)
            w.writerow([s.get("time", ""), st, s.get("reachable", False), _LAST_AT.get("prod"), _LAST_AT.get("cfun"),
                        _LAST_AT.get("time", ""), d.get("run_minutes", ""), d.get("run_seconds", ""),
                        d.get("sys_mode", ""), d.get("wan_link_status", ""), d.get("network_name", ""),
                        d.get("ipv4", ""), d.get("fly", ""), d.get("op", ""), d.get("lte_rsrp", ""), d.get("lte_band", "")])
    except Exception:
        pass


def watcher_loop():
    global _AUTO_NEXT, _AT_SNAPSHOT_TRIED
    last_soak = 0.0
    bad_count = 0
    booting_count = 0
    log("watcher thread started (auto-watch=%s)" % WATCHER_ENABLED)
    while not STOP_EVENT.is_set():
        try:
            if JOB["running"]:
                last_soak = 0.0
                STOP_EVENT.wait(0.8)
                continue
            # Web-only sampling: no TCP connection to the fragile 8090 server here.
            s = _sample_live()
            st = classify(s)
            now = time.time()
            if now - last_soak >= 10.0:
                _soak_write(s, st)
                last_soak = now
            if st == "active":
                bad_count = 0
                booting_count = 0
                if not _AT_SNAPSHOT_TRIED and not JOB["running"]:
                    _AT_SNAPSHOT_TRIED = True
                    try:
                        with AT_LOCK:
                            if not JOB["running"]:
                                a = _open_at()
                                try:
                                    pr = E.at_value(a.cmd("AT*PROD?", maxwait=1.3), "*PROD")
                                    cf = E.at_value(a.cmd("AT+CFUN?", maxwait=1.3), "+CFUN")
                                finally:
                                    _close_at(a)
                                _set_at(pr, cf)
                    except Exception as e:
                        log(f"startup AT snapshot failed: {type(e).__name__}: {e}")
                STOP_EVENT.wait(3.0)
                continue
            if st == "offline":
                bad_count = 0
                booting_count = 0
                STOP_EVENT.wait(2.5)
                continue
            if st == "booting":
                booting_count += 1
                if booting_count < 8:   # give it ~20s to finish booting
                    STOP_EVENT.wait(1.8)
                    continue
            if not WATCHER_ENABLED:
                bad_count = 0
                STOP_EVENT.wait(2.0)
                continue
            bad_count += 1
            if bad_count < 2 or now < _AUTO_NEXT:
                STOP_EVENT.wait(1.4)
                continue
            bad_count = 0
            booting_count = 0
            _AUTO_NEXT = now + 25.0
            ok = start_job("auto_fix", "自动守护：检测到未在线，自动修复", do_smart_fix)
            STOP_EVENT.wait(1.0)
        except Exception as e:
            log(f"watcher loop error: {type(e).__name__}: {e}")
            STOP_EVENT.wait(2.0)


# ---------------- HTTP API ----------------
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    server_version = "M1Console/1.0"

    def log_message(self, fmt, *args):
        pass

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")

    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self._cors()
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        try:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html", "/m1_console.html"):
                with open(HTML_PATH, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self._cors()
                self.end_headers()
                self.wfile.write(data)
            elif path == "/api/status":
                self._json(get_status())
            elif path == "/api/job":
                self._json(job_snapshot())
            elif path == "/api/soak":
                rows = []
                try:
                    with open(SOAK_PATH, "r", encoding="utf-8", errors="replace") as f:
                        lines = f.read().splitlines()
                    rows = lines[-120:]
                except Exception:
                    pass
                self._json({"path": SOAK_PATH, "tail": rows})
            elif path == "/api/ping":
                self._json({"ok": True, "name": "m1_console", "time": time.time()})
            else:
                self._json({"error": "not found"}, 404)
        except BrokenPipeError:
            pass
        except Exception as e:
            try: self._json({"error": f"{type(e).__name__}: {e}"}, 500)
            except Exception: pass

    def do_POST(self):
        global WATCHER_ENABLED, _STATUS_CACHE
        try:
            path = self.path.split("?", 1)[0]
            if path != "/api/action":
                self._json({"error": "not found"}, 404); return
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                data = {}
            action = data.get("action")
            if action == "watch_on":
                WATCHER_ENABLED = True; _STATUS_CACHE = (0.0, None); log("auto-watch enabled"); self._json({"ok": True, "auto_watch": True}); return
            if action == "watch_off":
                WATCHER_ENABLED = False; _STATUS_CACHE = (0.0, None); log("auto-watch disabled"); self._json({"ok": True, "auto_watch": False}); return
            mapping = {
                "smart_fix": ("一键智能修复", do_smart_fix),
                "full_unlock": ("强制完整解锁（重启一次）", do_full_unlock),
                "quick_finish": ("快速收尾：退出工厂模式并拉起射频", do_quick_finish),
                "radio_on": ("只拉起射频 CFUN=1", do_radio_on),
                "reboot_only": ("只重启设备 AT+RESET", do_reboot_only),
                "data_check": ("数据自检（经 M1 访问百度）", do_data_check),
            }
            if action not in mapping:
                self._json({"ok": False, "error": "unknown action"}, 400); return
            title, fn = mapping[action]
            if not start_job(action, title, fn):
                self._json({"ok": False, "busy": True, "error": "已有操作在进行，请等它结束", "job": job_snapshot(30)}, 409); return
            self._json({"ok": True, "job": job_snapshot(30)})
        except BrokenPipeError:
            pass
        except Exception as e:
            try: self._json({"ok": False, "error": f"{type(e).__name__}: {e}"}, 500)
            except Exception: pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def _probe_existing(port):
    try:
        import urllib.request
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/ping", timeout=1.0) as r:
            return b'"ok"' in r.read()
    except Exception:
        return False


_INSTANCE_LOCK = None


def _acquire_instance_lock():
    """Hold an OS file lock for the lifetime of this process (single instance)."""
    global _INSTANCE_LOCK
    try:
        import msvcrt
    except Exception:
        return True
    try:
        f = open(os.path.join(ART, "m1_console.lock"), "a+")
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        _INSTANCE_LOCK = f
        return True
    except Exception:
        return False


def main():
    global _WATCH_THREAD
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--open", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)
    if _probe_existing(args.port) or not _acquire_instance_lock():
        log(f"console already running on http://{HOST}:{args.port}/; not starting another")
        return 0
    try:
        httpd = Server((HOST, args.port), Handler)
    except OSError as e:
        log(f"console already running or port busy: {e}")
        return 0
    log(f"console started on http://{HOST}:{args.port}/  python={PY}")
    _WATCH_THREAD = threading.Thread(target=watcher_loop, daemon=True)
    _WATCH_THREAD.start()
    if args.open:
        try:
            import webbrowser
            webbrowser.open(f"http://{HOST}:{args.port}/")
        except Exception:
            pass
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        log("console stopping (KeyboardInterrupt)")
    finally:
        STOP_EVENT.set()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""White Dragon Girl Theme Launcher for Windows ChatGPT Desktop (zero-modification CDP pipe)."""
import base64
import ctypes
import datetime
import json
import msvcrt
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
LOG_PATH = HERE / "launcher.log"
MUTEX_NAME = r"Local\WhiteDragonChatGPTThemeV1"


def log(msg: str) -> None:
    try:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with LOG_PATH.open("a", encoding="utf8") as f:
            f.write(f"[{ts}] {msg}\n")
    except OSError:
        pass


def msgbox(text: str, title: str = "白龙主题 · ChatGPT", flags: int = 0x40) -> int:
    return ctypes.windll.user32.MessageBoxW(None, text, title, flags | 0x10000)


def resolve_asset(value: str, fallback: Path) -> Path:
    if not value:
        return fallback
    p = Path(value)
    return p if p.is_absolute() else (HERE / p)


def find_chatgpt_entry() -> str:
    alias = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WindowsApps" / "chatgpt-desktop.exe"
    if alias.exists():
        return str(alias)
    shell = Path(os.environ["SystemRoot"]) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    out = subprocess.check_output(
        [
            str(shell), "-NoProfile", "-NonInteractive", "-Command",
            "(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation",
        ],
        creationflags=subprocess.CREATE_NO_WINDOW,
        text=True,
        timeout=15,
    ).strip()
    if out:
        exe = Path(out) / "app" / "ChatGPT.exe"
        if exe.exists():
            return str(exe)
    raise FileNotFoundError("未找到微软商店版 ChatGPT / Codex，请确认已从 Microsoft Store 安装。")


def count_running_chatgpt() -> int:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq ChatGPT.exe", "/NH"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            text=True,
            timeout=8,
        )
        return sum(1 for line in out.splitlines() if line.strip().lower().startswith("chatgpt.exe"))
    except Exception:
        return 0


def stop_running_chatgpt() -> None:
    subprocess.run(
        ["taskkill", "/F", "/IM", "ChatGPT.exe"],
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
    )
    time.sleep(1.0)


def encode_data_url(path: Path) -> str:
    suffix = path.suffix.lower()
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(suffix, "image/png")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_injection_script() -> str:
    cfg = json.loads((HERE / "config.json").read_text(encoding="utf8"))
    wallpaper_path = resolve_asset(cfg.get("wallpaper", ""), HERE / "assets" / "white-dragon-wallpaper.jpg")
    if not wallpaper_path.is_file():
        raise FileNotFoundError(f"找不到背景图：{wallpaper_path}")
    wallpaper_url = encode_data_url(wallpaper_path)

    chibi_url = ""
    chibi_path = resolve_asset(cfg.get("chibi_pet", ""), HERE / "assets" / "chibi-dragon.png")
    if chibi_path.is_file():
        chibi_url = encode_data_url(chibi_path)

    chibi_think_url = chibi_url
    chibi_think_path = resolve_asset(cfg.get("chibi_think", ""), HERE / "assets" / "chibi-dragon-think.png")
    if chibi_think_path.is_file():
        chibi_think_url = encode_data_url(chibi_think_path)

    default_ratio = float(cfg.get("default_chibi_ratio", 0.335))

    css_text = (HERE / "theme.css").read_text(encoding="utf8")
    vars_css = (
        ":root {\n"
        f"  --wd-wallpaper-url: url(\"{wallpaper_url}\");\n"
        f"  --wd-light-opacity: {cfg.get('light_wallpaper_opacity', 0.32)};\n"
        f"  --wd-dark-opacity: {cfg.get('dark_wallpaper_opacity', 0.34)};\n"
        f"  --wd-sidebar-opacity: {cfg.get('sidebar_opacity', 0.72)};\n"
        f"  --wd-composer-opacity: {cfg.get('composer_opacity', 0.88)};\n"
        f"  --wd-blur: {cfg.get('blur_px', 12)}px;\n"
        f"  --wd-chibi-width: {cfg.get('chibi_width_px', 72)}px;\n"
        "}\n"
    )
    full_css = vars_css + "\n" + css_text

    return (
        "(() => {\n"
        "  try {\n"
        f"    const CSS_TEXT = {json.dumps(full_css)};\n"
        f"    const CHIBI_IDLE = {json.dumps(chibi_url)};\n"
        f"    const CHIBI_THINK = {json.dumps(chibi_think_url)};\n"
        f"    const DEFAULT_RATIO = {default_ratio};\n"
        "    const QUOTES = [\n"
        "      'Ciallo～ 今天也要开心哦！',\n"
        "      '摸摸龙角，灵感加满 ✨',\n"
        "      '按住我可以拖到喜欢的位置哦！',\n"
        "      '喝口水休息一下吧 💜',\n"
        "      '有什么想聊的，随时问呀～'\n"
        "    ];\n"
        "    const state = window.__wdState || (window.__wdState = {\n"
        "      ratio: (() => {\n"
        "        try {\n"
        "          const v = parseFloat(localStorage.getItem('wd_chibi_ratio_v2'));\n"
        "          return Number.isFinite(v) ? Math.min(0.92, Math.max(0.08, v)) : null;\n"
        "        } catch (_) { return null; }\n"
        "      })(),\n"
        "      dragging: false,\n"
        "      thinking: false,\n"
        "      bubbleTimer: null,\n"
        "      clickTimer: null,\n"
        "      lastRect: null\n"
        "    });\n"
        "    const findComposerRect = () => {\n"
        "      const inputs = Array.from(document.querySelectorAll('textarea, [contenteditable=\"true\"], [role=\"textbox\"]'));\n"
        "      let best = null;\n"
        "      let bestScore = -1;\n"
        "      for (const el of inputs) {\n"
        "        const r = el.getBoundingClientRect();\n"
        "        if (r.width < 120 || r.height < 14 || r.bottom <= 0 || r.top >= window.innerHeight) continue;\n"
        "        const score = r.width + (r.top > window.innerHeight * 0.35 ? 500 : 0);\n"
        "        if (score > bestScore) { bestScore = score; best = el; }\n"
        "      }\n"
        "      if (!best) return null;\n"
        "      let box = best;\n"
        "      let cur = best.parentElement;\n"
        "      for (let i = 0; i < 6 && cur && cur !== document.body; i++) {\n"
        "        const r = cur.getBoundingClientRect();\n"
        "        const cs = getComputedStyle(cur);\n"
        "        const br = parseFloat(cs.borderTopLeftRadius) || 0;\n"
        "        if (r.width >= 260 && r.width <= window.innerWidth * 0.92 && r.height >= 36 && r.height <= 260) {\n"
        "          if (br >= 12 || cs.borderTopWidth !== '0px' || cs.boxShadow !== 'none') box = cur;\n"
        "        }\n"
        "        cur = cur.parentElement;\n"
        "      }\n"
        "      return box.getBoundingClientRect();\n"
        "    };\n"
        "    const computeDefaultLeft = (rect) => {\n"
        "      try {\n"
        "        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);\n"
        "        let node;\n"
        "        while ((node = walker.nextNode())) {\n"
        "          const txt = (node.nodeValue || '').trim();\n"
        "          if (!txt || txt.length > 48) continue;\n"
        "          if (txt.includes('可能会出错') || txt.includes('can make mistakes')) {\n"
        "            const range = document.createRange();\n"
        "            range.selectNodeContents(node);\n"
        "            const tr = range.getBoundingClientRect();\n"
        "            if (tr.width > 40 && Math.abs(tr.bottom - rect.top) < 60) {\n"
        "              const targetX = tr.left - 40;\n"
        "              return Math.max(rect.left + 44, Math.min(rect.right - 44, targetX));\n"
        "            }\n"
        "          }\n"
        "        }\n"
        "      } catch (_) {}\n"
        "      return rect.left + rect.width * DEFAULT_RATIO;\n"
        "    };\n"
        "    const isGenerating = () => {\n"
        "      if (document.querySelector('[data-testid=\"stop-button\"], [data-testid=\"fruitjuice-stop-button\"], .result-streaming')) return true;\n"
        "      const btns = document.querySelectorAll('button[aria-label]');\n"
        "      for (const b of btns) {\n"
        "        const lbl = (b.getAttribute('aria-label') || '').toLowerCase();\n"
        "        if (lbl.includes('停止') || lbl.includes('stop streaming') || lbl === 'stop generating' || lbl === 'stop') {\n"
        "          const r = b.getBoundingClientRect();\n"
        "          if (r.width > 0 && r.height > 0) return true;\n"
        "        }\n"
        "      }\n"
        "      return false;\n"
        "    };\n"
        "    const showBubble = (wrap, text) => {\n"
        "      const b = wrap.querySelector('#wd-chibi-bubble');\n"
        "      if (!b) return;\n"
        "      b.textContent = text;\n"
        "      b.classList.add('wd-show');\n"
        "      clearTimeout(state.bubbleTimer);\n"
        "      state.bubbleTimer = setTimeout(() => b.classList.remove('wd-show'), 2600);\n"
        "    };\n"
        "    const spawnSparkles = (wrap) => {\n"
        "      const icons = ['✨', '💜', '✦'];\n"
        "      for (let i = 0; i < 3; i++) {\n"
        "        const s = document.createElement('span');\n"
        "        s.className = 'wd-sparkle';\n"
        "        s.textContent = icons[i % icons.length];\n"
        "        s.style.setProperty('--sx', ((i - 1) * 20 + (Math.random() * 10 - 5)).toFixed(0) + 'px');\n"
        "        wrap.appendChild(s);\n"
        "        setTimeout(() => s.remove(), 900);\n"
        "      }\n"
        "    };\n"
        "    const ensureWrap = () => {\n"
        "      let wrap = document.getElementById('wd-chibi-wrap');\n"
        "      if (wrap) return wrap;\n"
        "      wrap = document.createElement('div');\n"
        "      wrap.id = 'wd-chibi-wrap';\n"
        "      wrap.innerHTML = '<div id=\"wd-chibi-bubble\"></div><div id=\"wd-think-badge\">思考中…</div><img id=\"wd-chibi-img\" alt=\"\" />';\n"
        "      wrap.querySelector('#wd-chibi-img').src = CHIBI_IDLE;\n"
        "      let startX = 0, startLeft = 0, moved = false;\n"
        "      wrap.addEventListener('pointerdown', (e) => {\n"
        "        if (e.button !== 0) return;\n"
        "        e.preventDefault();\n"
        "        state.dragging = true;\n"
        "        moved = false;\n"
        "        startX = e.clientX;\n"
        "        startLeft = parseFloat(wrap.style.left) || e.clientX;\n"
        "        wrap.classList.add('wd-dragging');\n"
        "        wrap.setPointerCapture(e.pointerId);\n"
        "      });\n"
        "      wrap.addEventListener('pointermove', (e) => {\n"
        "        if (!state.dragging) return;\n"
        "        const dx = e.clientX - startX;\n"
        "        if (Math.abs(dx) > 4) moved = true;\n"
        "        const rect = state.lastRect || findComposerRect();\n"
        "        if (!rect) return;\n"
        "        const minX = rect.left + 40;\n"
        "        const maxX = rect.right - 40;\n"
        "        const nx = Math.max(minX, Math.min(maxX, startLeft + dx));\n"
        "        wrap.style.left = Math.round(nx) + 'px';\n"
        "        if (rect.width > 80) {\n"
        "          state.ratio = (nx - rect.left) / rect.width;\n"
        "        }\n"
        "      });\n"
        "      const finishDrag = (e) => {\n"
        "        if (!state.dragging) return;\n"
        "        state.dragging = false;\n"
        "        wrap.classList.remove('wd-dragging');\n"
        "        try { wrap.releasePointerCapture(e.pointerId); } catch (_) {}\n"
        "        if (moved && state.ratio !== null) {\n"
        "          try { localStorage.setItem('wd_chibi_ratio_v2', state.ratio.toFixed(4)); } catch (_) {}\n"
        "        } else if (!moved) {\n"
        "          wrap.classList.remove('wd-clicked');\n"
        "          void wrap.offsetWidth;\n"
        "          wrap.classList.add('wd-clicked');\n"
        "          clearTimeout(state.clickTimer);\n"
        "          state.clickTimer = setTimeout(() => wrap.classList.remove('wd-clicked'), 560);\n"
        "          spawnSparkles(wrap);\n"
        "          const line = state.thinking ? '正在认真思考中，请稍等呀…' : QUOTES[Math.floor(Math.random() * QUOTES.length)];\n"
        "          showBubble(wrap, line);\n"
        "        }\n"
        "      };\n"
        "      wrap.addEventListener('pointerup', finishDrag);\n"
        "      wrap.addEventListener('pointercancel', finishDrag);\n"
        "      document.body.appendChild(wrap);\n"
        "      return wrap;\n"
        "    };\n"
        "    const updateChibi = () => {\n"
        "      if (!CHIBI_IDLE || !document.body) return;\n"
        "      const rect = findComposerRect();\n"
        "      const wrap = document.getElementById('wd-chibi-wrap');\n"
        "      if (!rect) {\n"
        "        if (wrap) wrap.style.opacity = '0';\n"
        "        return;\n"
        "      }\n"
        "      state.lastRect = rect;\n"
        "      const w = ensureWrap();\n"
        "      if (!state.dragging) {\n"
        "        const x = state.ratio !== null\n"
        "          ? Math.max(rect.left + 40, Math.min(rect.right - 40, rect.left + rect.width * state.ratio))\n"
        "          : computeDefaultLeft(rect);\n"
        "        w.style.left = Math.round(x) + 'px';\n"
        "        w.style.top = Math.round(rect.top) + 'px';\n"
        "      }\n"
        "      w.style.opacity = '1';\n"
        "      const gen = isGenerating();\n"
        "      if (gen !== state.thinking) {\n"
        "        state.thinking = gen;\n"
        "        const img = w.querySelector('#wd-chibi-img');\n"
        "        if (gen) {\n"
        "          w.classList.add('wd-thinking');\n"
        "          if (img && CHIBI_THINK) img.src = CHIBI_THINK;\n"
        "        } else {\n"
        "          w.classList.remove('wd-thinking');\n"
        "          if (img) img.src = CHIBI_IDLE;\n"
        "        }\n"
        "      }\n"
        "    };\n"
        "    const apply = () => {\n"
        "      const head = document.head || document.documentElement;\n"
        "      if (!head) return false;\n"
        "      let style = document.getElementById('wd-dragon-style');\n"
        "      if (!style) {\n"
        "        style = document.createElement('style');\n"
        "        style.id = 'wd-dragon-style';\n"
        "        head.appendChild(style);\n"
        "      }\n"
        "      if (style.textContent !== CSS_TEXT) style.textContent = CSS_TEXT;\n"
        "      if (document.body && !document.getElementById('wd-dragon-wallpaper')) {\n"
        "        const bg = document.createElement('div');\n"
        "        bg.id = 'wd-dragon-wallpaper';\n"
        "        document.body.appendChild(bg);\n"
        "      }\n"
        "      updateChibi();\n"
        "      return Boolean(document.getElementById('wd-dragon-wallpaper'));\n"
        "    };\n"
        "    const ok = apply();\n"
        "    if (!window.__wdObserver) {\n"
        "      window.__wdObserver = new MutationObserver(() => apply());\n"
        "      window.__wdObserver.observe(document.documentElement, { childList: true, subtree: true });\n"
        "      window.addEventListener('resize', updateChibi, { passive: true });\n"
        "      setInterval(updateChibi, 350);\n"
        "    }\n"
        "    return ok;\n"
        "  } catch (e) { return 'ERR:' + String(e); }\n"
        "})();"
    )


def accepted_target(info: dict) -> bool:
    ttype = info.get("type", "")
    url = info.get("url", "")
    if ttype not in ("page", "webview", "iframe"):
        return False
    u = urlsplit(url)
    host = (u.hostname or "").lower()
    if u.scheme in ("https", "http") and (host == "chatgpt.com" or host.endswith(".chatgpt.com") or host == "chat.openai.com"):
        return True
    if u.scheme == "app" and u.netloc == "-" and u.path not in ("/application-network",):
        return True
    return False


class PipeCDP:
    def __init__(self, exe: str, isolated: bool = False):
        self.q: queue.Queue = queue.Queue()
        self.next_id = 0
        self.tempdir = None
        r_child, self.w_parent = os.pipe()
        self.r_parent, w_child = os.pipe()
        os.set_inheritable(r_child, True)
        os.set_inheritable(w_child, True)
        handles = [msvcrt.get_osfhandle(r_child), msvcrt.get_osfhandle(w_child)]

        args = [
            exe,
            "--remote-debugging-pipe",
            f"--remote-debugging-io-pipes={handles[0]},{handles[1]}",
        ]
        si = subprocess.STARTUPINFO()
        si.lpAttributeList = {"handle_list": handles}
        env = os.environ.copy()

        if isolated:
            self.tempdir = tempfile.TemporaryDirectory(prefix="WDThemeCheck-", ignore_cleanup_errors=True)
            profile = Path(self.tempdir.name) / "profile"
            profile.mkdir(parents=True, exist_ok=True)
            args.extend(["--user-data-dir=" + str(profile), "--no-first-run"])
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = subprocess.SW_HIDE

        self.proc = subprocess.Popen(
            args,
            cwd=str(Path(os.environ["SystemRoot"]) / "System32"),
            env=env,
            startupinfo=si,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        os.close(r_child)
        os.close(w_child)
        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()

    def _reader(self) -> None:
        buf = b""
        try:
            while True:
                chunk = os.read(self.r_parent, 65536)
                if not chunk:
                    break
                parts = (buf + chunk).split(b"\0")
                buf = parts.pop()
                for part in parts:
                    if not part:
                        continue
                    try:
                        msg = json.loads(part)
                        if "id" in msg:
                            self.q.put(msg)
                    except ValueError:
                        pass
        except OSError:
            pass
        finally:
            try:
                os.close(self.r_parent)
            except OSError:
                pass
            self.q.put(None)

    def call(self, method: str, params=None, session_id: str | None = None, timeout: float = 12.0):
        self.next_id += 1
        req_id = self.next_id
        payload = {"id": req_id, "method": method, "params": params or {}}
        if session_id:
            payload["sessionId"] = session_id
        raw = json.dumps(payload).encode("utf8") + b"\0"
        while raw:
            written = os.write(self.w_parent, raw)
            raw = raw[written:]
        deadline = time.monotonic() + timeout
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"CDP timeout: {method}")
            msg = self.q.get(timeout=rem)
            if msg is None:
                raise EOFError("CDP pipe closed")
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message", str(msg["error"])))
                return msg.get("result", {})

    def close(self, terminate: bool = False) -> None:
        if terminate and self.proc.poll() is None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=6)
            except Exception:
                pass
        try:
            os.close(self.w_parent)
        except OSError:
            pass
        if self.tempdir:
            self.tempdir.cleanup()


def run_theme(check_only: bool = False) -> None:
    exe = find_chatgpt_entry()
    script = build_injection_script()
    log(f"Starting theme launcher (check={check_only}) exe={exe}")

    if not check_only:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.c_void_p
        lock = k32.CreateMutexW(None, False, MUTEX_NAME)
        if lock and ctypes.get_last_error() == 183:
            log("Already running; focusing ChatGPT")
            os.startfile(r"shell:AppsFolder\OpenAI.Codex_2p2nqsd0c76g0!App")
            return

        running = count_running_chatgpt()
        if running > 0:
            ans = msgbox(
                f"当前检测到 ChatGPT 正在运行（{running} 个进程）。\n\n点击「是」将自动关闭现有窗口并以「白龙娘主题」重新启动。\n点击「否」取消启动。",
                flags=0x24,
            )
            if ans != 6:
                return
            stop_running_chatgpt()

    cdp = PipeCDP(exe, isolated=check_only)
    attached: dict[str, tuple[str, str]] = {}
    injected_count = 0
    started = time.monotonic()

    try:
        try:
            cdp.call("Target.setDiscoverTargets", {"discover": True}, timeout=6.0)
        except Exception:
            pass
        while cdp.proc.poll() is None:
            try:
                targets = cdp.call("Target.getTargets", timeout=15.0).get("targetInfos", [])
            except (TimeoutError, EOFError, OSError) as err:
                log(f"Target.getTargets ended: {err}")
                if check_only:
                    break
                if cdp.proc.poll() is not None:
                    break
                time.sleep(1.0)
                continue

            live_ids = {t["targetId"] for t in targets}
            for dead in list(attached.keys()):
                if dead not in live_ids:
                    attached.pop(dead, None)

            for info in targets:
                tid = info["targetId"]
                url = info.get("url", "")
                if not accepted_target(info):
                    continue
                if tid not in attached:
                    try:
                        res = cdp.call("Target.attachToTarget", {"targetId": tid, "flatten": True}, timeout=8.0)
                        sid = res.get("sessionId")
                        if not sid:
                            continue
                        attached[tid] = (sid, url)
                        log(f"Attached target type={info.get('type')} url={url[:100]}")
                        try:
                            cdp.call("Page.enable", {}, session_id=sid, timeout=6.0)
                            cdp.call("Page.setBypassCSP", {"enabled": True}, session_id=sid, timeout=6.0)
                            cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": script}, session_id=sid, timeout=8.0)
                        except Exception as e:
                            log(f"Hook setup warn on {tid}: {e}")
                    except Exception as e:
                        log(f"Attach failed on {tid}: {e}")
                        continue

                sid, prev_url = attached[tid]
                if url != prev_url:
                    attached[tid] = (sid, url)
                    log(f"Target navigated type={info.get('type')} url={url[:100]}")
                    try:
                        cdp.call("Page.setBypassCSP", {"enabled": True}, session_id=sid, timeout=6.0)
                    except Exception:
                        pass

                try:
                    ev = cdp.call(
                        "Runtime.evaluate",
                        {"expression": script, "returnByValue": True},
                        session_id=sid,
                        timeout=6.0,
                    )
                    val = ev.get("result", {}).get("value")
                    if val is True:
                        injected_count += 1
                        if check_only:
                            print("INJECTED OK:", info.get("type"), url, flush=True)
                except Exception:
                    attached.pop(tid, None)

            if check_only:
                if injected_count > 0 or (time.monotonic() - started) > 20:
                    print("DISCOVERED TARGETS:", [(t.get("type"), t.get("url")[:90]) for t in targets], flush=True)
                    break
                time.sleep(0.6)
            else:
                time.sleep(1.2)
    finally:
        cdp.close(terminate=check_only)
        log("Launcher exited cleanly")


if __name__ == "__main__":
    try:
        run_theme(check_only="--check" in sys.argv)
    except Exception as exc:
        log(f"Fatal error: {exc}")
        if "--check" in sys.argv:
            raise
        msgbox(f"白龙主题启动失败：\n{exc}", flags=0x10)

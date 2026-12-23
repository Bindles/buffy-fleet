#!/usr/bin/env python3
"""wake.py: a PC starts a Freebuff chat turn by itself.

Reads C:\\projects\\buffy\\QUEUE.md, finds the first ready job
("- [ready]" line plus its indented job text lines), and sends it to
Freebuff Desktop as one message. One job per run. No polling loop, no admin,
no AI. Run it by hand (python wake.py) or from Task Scheduler every 2 minutes.

Job text may name the target on its own line:
  chat: Buffy thread       the Buffy thread (default)
  chat: <chat title>       a chat from the Freebuff sidebar
  project: <project>       the first chat of a Freebuff project
Those target lines are not sent; the other indented lines are the message.

Safety:
- If Freebuff shows a running turn, the job is skipped (it stays ready).
- If the keyboard or mouse was used in the last 1.5 seconds, wake.py waits a
  little; if it stays busy, the job is skipped. It does not steal typing.
- If the composer already holds text (a draft), the job is skipped.
- Enter is pressed once, only after the text is verified in the composer.

Every step goes to C:\\projects\\buffy\\wake.log. It reuses the send helpers
from C:\\Users\\B1NDL\\Work\\buffy-voice (voice.py, freebuff_ui.py) and
changes nothing there.
"""

from __future__ import annotations

import ctypes
import os
import re
import sys
import threading
import time
from ctypes import wintypes as wt
from pathlib import Path

sys.dont_write_bytecode = True
VOICE_DIR = r"C:\Users\B1NDL\Work\buffy-voice"
if VOICE_DIR not in sys.path:
    sys.path.insert(0, VOICE_DIR)

import freebuff_ui  # noqa: E402
import voice  # noqa: E402

HERE = Path(__file__).resolve().parent
QUEUE_FILE = HERE / "QUEUE.md"
LOG_FILE = HERE / "wake.log"

READY_PREFIX = "- [ready]"
SENT_PREFIX = "- [sent]"
DIRECTIVE_RE = re.compile(r"^(chat|project)\s*:\s*(.+?)\s*$", re.IGNORECASE)
BUFFY_NAMES = ("buffy", "buffy thread")

QUIET_SECONDS = 1.2        # no key press or mouse click for this long before we act
QUIET_MAX_WAIT = 5.0       # how long wake.py waits for that quiet gap
PASTE_WAIT = 2.5           # wait for text to appear in the composer
CLEAR_WAIT = 2.0           # wait for the composer to empty after Enter
SIDEBAR_WAIT = 1.5
CHAT_WAIT = 4.0

user32 = voice.user32
kernel32 = voice.kernel32


WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
WM_QUIT = 0x0012
MOUSE_BUTTON_MESSAGES = (0x0201, 0x0202, 0x0204, 0x0205, 0x0207, 0x0208)  # down/up L R M X
HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wt.WPARAM, wt.LPARAM)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HMODULE, wt.DWORD]
user32.SetWindowsHookExW.restype = wt.HANDLE
user32.UnhookWindowsHookEx.argtypes = [wt.HANDLE]
user32.UnhookWindowsHookEx.restype = wt.BOOL
user32.CallNextHookEx.argtypes = [wt.HANDLE, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
user32.GetMessageW.restype = wt.BOOL
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostThreadMessageW.restype = wt.BOOL
kernel32.GetCurrentThreadId.restype = wt.DWORD
kernel32.GetModuleHandleW.restype = wt.HMODULE
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]


def ensure_front(hwnd: int) -> bool:
    """Keep Freebuff in front. Fortnite can take focus back within seconds."""
    if int(user32.GetForegroundWindow() or 0) == hwnd:
        return True
    voice.activate_window(hwnd)
    for _ in range(10):
        if int(user32.GetForegroundWindow() or 0) == hwnd:
            return True
        time.sleep(0.02)
    return False


def front_click(hwnd: int, el) -> bool:
    """Activate Freebuff, then click the middle of the element."""
    if not ensure_front(hwnd):
        return False
    time.sleep(0.05)
    r = freebuff_ui._rect(el)
    freebuff_ui.click_xy((r[0] + r[2]) // 2, (r[1] + r[3]) // 2)
    return True


class InputWatcher(threading.Thread):
    """Passive keyboard and mouse-button watcher. It never blocks a key.

    Used only for a few seconds during a send, to see if Alexandra is typing
    or clicking. Mouse movement is ignored.
    """

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.last_event = 0.0
        self.events = 0
        self.ready = threading.Event()
        self.thread_id = 0
        self.error = ""
        self._hooks = []
        self._procs = []

    def _record(self) -> None:
        self.last_event = time.monotonic()
        self.events += 1

    def _key_proc(self, n_code, w_param, l_param):
        if n_code >= 0:
            self._record()
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def _mouse_proc(self, n_code, w_param, l_param):
        if n_code >= 0 and int(w_param) in MOUSE_BUTTON_MESSAGES:
            self._record()
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def run(self) -> None:
        try:
            self.thread_id = kernel32.GetCurrentThreadId()
            key_proc = HOOKPROC(self._key_proc)
            mouse_proc = HOOKPROC(self._mouse_proc)
            self._procs = [key_proc, mouse_proc]
            module = kernel32.GetModuleHandleW(None)
            hk = user32.SetWindowsHookExW(WH_KEYBOARD_LL, key_proc, module, 0)
            hm = user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_proc, module, 0)
            self._hooks = [h for h in (hk, hm) if h]
            if not hk or not hm:
                self.error = f"hook install failed (error {ctypes.get_last_error()})"
            self.ready.set()
            msg = wt.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass
        finally:
            for hook in self._hooks:
                try:
                    user32.UnhookWindowsHookEx(hook)
                except Exception:
                    pass
            self._hooks = []
            self.ready.set()

    def stop(self) -> None:
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)
        self.join(timeout=1.5)

    def quiet_for(self, seconds: float) -> bool:
        """True when no key press or mouse click happened in the last `seconds`."""
        return self.events == 0 or (time.monotonic() - self.last_event) >= seconds


# ---------------------------------------------------------------- logging

def log(message: str) -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}"
    print(line, flush=True)
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


# ---------------------------------------------------------------- queue

def parse_job(text: str) -> dict | None:
    """First job with a '- [ready]' line: header, message text and target."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.startswith(READY_PREFIX):
            continue
        job_lines: list[str] = []
        for follow in lines[i + 1:]:
            if follow.startswith("- ["):
                break
            if not follow.strip():
                continue
            if follow[:1] not in (" ", "\t"):
                break
            job_lines.append(follow.strip())

        target_kind = ""
        target_name = ""
        body: list[str] = []
        for jl in job_lines:
            m = DIRECTIVE_RE.match(jl)
            if m and not target_kind:
                target_kind = m.group(1).lower()
                target_name = m.group(2).strip()
                continue
            body.append(jl)
        message = "\n".join(body).strip()
        if not message:
            return {"index": i, "line": line, "message": "", "target_kind": target_kind,
                    "target_name": target_name, "error": "no job text on the indented lines"}
        return {"index": i, "line": line, "message": message, "target_kind": target_kind,
                "target_name": target_name, "error": ""}
    return None


def mark_sent(path: Path, index: int) -> None:
    """Replace the job's ready line with '- [sent] <time>' atomically."""
    lines = path.read_text(encoding="utf-8").splitlines()
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    stamp = stamp[:-2] + ":" + stamp[-2:] if len(stamp) > 5 else stamp
    lines[index] = f"{SENT_PREFIX} {stamp}"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- window / state

def wait_for_quiet(watcher: InputWatcher, max_wait: float = QUIET_MAX_WAIT) -> bool:
    """True when no key press or mouse click happens for QUIET_SECONDS."""
    if watcher.error:
        return False
    deadline = time.time() + max_wait
    while True:
        if watcher.quiet_for(QUIET_SECONDS):
            return True
        if time.time() >= deadline:
            return False
        time.sleep(0.1)


def find_freebuff_window() -> int | None:
    """Visible Freebuff Desktop window, also when minimized."""
    best: tuple[int, int] | None = None
    for hwnd, title, pid in voice.visible_windows():
        if "freebuff" not in title.lower():
            continue
        if "freebuff" not in voice.process_name(pid).lower():
            continue
        rect = voice.get_window_rect(hwnd)
        if not rect:
            continue
        area = max(0, rect[2] - rect[0]) * max(0, rect[3] - rect[1])
        if best is None or area > best[0]:
            best = (area, int(hwnd))
    return best[1] if best else None


def _cls(el) -> str:
    try:
        return el.CurrentClassName or ""
    except Exception:
        return ""


def _off(el) -> bool:
    try:
        return bool(el.CurrentIsOffscreen)
    except Exception:
        return True


def _children(el):
    UIA = freebuff_ui._tls.UIA
    uia = freebuff_ui._uia()
    try:
        found = el.FindAll(UIA.TreeScope_Children, uia.ControlViewCondition)
    except Exception:
        return []
    out = []
    for i in range(found.Length):
        try:
            out.append(found.GetElement(i))
        except Exception:
            pass
    return out


def _walk(el, out: list, depth: int = 0) -> None:
    out.append(el)
    if depth > 60:
        return
    for kid in _children(el):
        _walk(kid, out, depth + 1)


def working_chats(hwnd: int) -> list[str] | None:
    """Chats in the sidebar 'Working' section. None when the sidebar is not shown."""
    _h, root = freebuff_ui._root(hwnd)
    if root is None:
        return None
    toggle = None
    for el in freebuff_ui._find_all(root, cls="shell-nav-button workspace-sidebar-toggle"):
        toggle = el
        break
    if toggle is None:
        return None
    if freebuff_ui._name(toggle).lower().startswith("expand"):
        front_click(hwnd, toggle)
        time.sleep(SIDEBAR_WAIT)
        _h, root = freebuff_ui._root(hwnd)
    names: list[str] = []
    for attempt in range(2):
        _h, root = freebuff_ui._root(hwnd)
        if root is None:
            return None
        sections = freebuff_ui._find_all(
            root, cls="workspace-code-working sidebar-chats workspace-sidebar-chats"
        )
        expanded = False
        for section in sections:
            for sub in _children(section):
                if "sidebar-section-toggle" in _cls(sub):
                    if freebuff_ui._name(sub).lower().startswith("expand"):
                        front_click(hwnd, sub)
                        time.sleep(0.6)
                        expanded = True
                        break
            if expanded:
                break
        if expanded and attempt == 0:
            continue
        for section in sections:
            all_els: list = []
            _walk(section, all_els)
            for el in all_els[1:]:
                if "sidebar-thread-select" in _cls(el):
                    names.append(freebuff_ui._name(el) or "(untitled)")
        break
    return names


def _sidebar_ready(root) -> bool:
    if root is None:
        return False
    if not freebuff_ui._find_all(root, cls="shell-nav-button workspace-sidebar-toggle"):
        return False
    return bool(
        freebuff_ui._find_all(root, cls="sidebar-thread-select")
        or freebuff_ui._find_all(root, cls="workspace-code-project-group")
    )


def open_sidebar(hwnd: int) -> bool:
    """Make the workspace sidebar visible (click Home when in the Buffy view)."""
    deadline = time.time() + 7.0
    while time.time() < deadline:
        _h, root = freebuff_ui._root(hwnd)
        if _sidebar_ready(root):
            return True
        home = None
        for el in freebuff_ui._find_all(root, cls="shell-nav-button"):
            if freebuff_ui._name(el) == "Home" and not _off(el):
                home = el
                break
        if home is None:
            time.sleep(0.3)
            continue
        front_click(hwnd, home)
        inner = time.time() + 1.6
        while time.time() < inner:
            time.sleep(0.25)
            _h, root = freebuff_ui._root(hwnd)
            if _sidebar_ready(root):
                return True
    return _sidebar_ready(freebuff_ui._root(hwnd)[1])


def chat_text_snapshot(hwnd: int) -> str:
    """Visible names in the open chat thread, for change detection."""
    _h, root = freebuff_ui._root(hwnd)
    if root is None:
        return ""
    parts: list[str] = []
    for view in freebuff_ui._find_all(root, cls="threadview workspace-thread"):
        all_els: list = []
        _walk(view, all_els)
        for el in all_els:
            name = freebuff_ui._name(el)
            if not name:
                continue
            cls = _cls(el)
            if "lucide" in cls or "btn" in cls or "icon" in cls:
                continue
            if name in ("Conversation turn", "Buffy", "Your message", "Freebuff response"):
                continue
            parts.append(name)
    return "\n".join(parts)


def running_turns(hwnd: int) -> list[str]:
    """Reasons Freebuff shows a running turn, empty when it looks idle."""
    reasons: list[str] = []
    working = working_chats(hwnd)
    if working:
        reasons.append("sidebar Working section: " + ", ".join(working))
    _h, root = freebuff_ui._root(hwnd)
    if root is None:
        return reasons or ["Freebuff window content not readable"]
    if not working:
        for el in freebuff_ui._find_all(root, cls="update-line"):
            txt = " ".join(
                freebuff_ui._name(sub) for sub in _children(el)
            ).lower()
            if "waiting for work to finish" in txt:
                reasons.append("update line: waiting for work to finish")
                break
        turns = freebuff_ui._find_all(root, cls="workspace-turn buffy-turn")
        if turns:
            last = turns[-1]
            all_els: list = []
            _walk(last, all_els)
            for el in all_els:
                if "buffy-card-state" in _cls(el) and freebuff_ui._name(el).lower() == "working":
                    reasons.append("open chat shows a Working card")
                    break
        first = chat_text_snapshot(hwnd)
        if first:
            time.sleep(1.2)
            second = chat_text_snapshot(hwnd)
            if second != first:
                reasons.append("open chat text is still changing")
    return reasons


# ---------------------------------------------------------------- chat switching

def current_title(hwnd: int) -> str:
    comp = freebuff_ui.composer(hwnd)
    if comp and comp["buffy"]:
        return freebuff_ui.BUFFY_THREAD
    return freebuff_ui.open_title(hwnd) or ""


def _sidebar_threads(hwnd: int) -> list:
    _h, root = freebuff_ui._root(hwnd)
    if root is None:
        return []
    return freebuff_ui._find_all(root, cls="sidebar-thread-select")


def open_chat_by_title(hwnd: int, title: str, timeout: float = CHAT_WAIT) -> bool:
    """Click the sidebar chat with this exact title (case-insensitive)."""
    want = title.casefold()
    if current_title(hwnd).casefold() == want:
        return True
    if not open_sidebar(hwnd):
        return False
    for _wait in range(12):
        if _sidebar_threads(hwnd):
            break
        open_sidebar(hwnd)
        time.sleep(0.25)
    for attempt in range(4):
        for el in _sidebar_threads(hwnd):
            name = freebuff_ui._name(el)
            if name.casefold() != want or _off(el):
                continue
            front_click(hwnd, el)
            deadline = time.time() + timeout
            while time.time() < deadline:
                time.sleep(0.2)
                if current_title(hwnd).casefold() == want:
                    return True
            return False
        # load more chats when the list is cut off
        more = None
        for el in _sidebar_threads(hwnd):
            if freebuff_ui._name(el).lower().startswith("show more"):
                more = el
                break
        if more is None or attempt == 3:
            break
        front_click(hwnd, more)
        time.sleep(1.0)
    return False


def open_project_chat(hwnd: int, project: str, timeout: float = CHAT_WAIT) -> tuple[bool, str]:
    """Open the first chat of the named project. Returns (ok, chat title)."""
    if not open_sidebar(hwnd):
        return False, ""
    want = project.casefold()
    groups: list = []
    for _wait in range(12):
        _h, root = freebuff_ui._root(hwnd)
        groups = freebuff_ui._find_all(root, cls="workspace-code-project-group") if root else []
        if groups:
            break
        open_sidebar(hwnd)
        time.sleep(0.25)
    for group in groups:
        if freebuff_ui._name(group).casefold() != want:
            continue
        for el in _children(group):
            if "sidebar-thread-select" not in _cls(el):
                continue
            title = freebuff_ui._name(el)
            if not title or _off(el):
                continue
            front_click(hwnd, el)
            deadline = time.time() + timeout
            while time.time() < deadline:
                time.sleep(0.2)
                if current_title(hwnd).casefold() == title.casefold():
                    return True, title
            return False, title
        return False, ""
    return False, ""


def open_target(hwnd: int, kind: str, name: str) -> tuple[bool, str, str]:
    """Open the target chat. Returns (ok, chat title, error)."""
    if not kind or kind == "chat" and name.strip().casefold() in BUFFY_NAMES:
        comp = freebuff_ui.composer(hwnd)
        if comp and comp["buffy"]:
            return True, freebuff_ui.BUFFY_THREAD, ""
        for _attempt in range(2):
            ensure_front(hwnd)
            if freebuff_ui.switch_to_buffy(hwnd, CHAT_WAIT):
                return True, freebuff_ui.BUFFY_THREAD, ""
            if not open_sidebar(hwnd):
                break
        return False, "", "could not open the Buffy thread"
    if kind == "chat":
        if open_chat_by_title(hwnd, name):
            return True, current_title(hwnd), ""
        return False, "", f"chat {name!r} not found in the sidebar"
    if kind == "project":
        ok, title = open_project_chat(hwnd, name)
        if ok:
            return True, title, ""
        return False, "", f"project {name!r} not found in the sidebar or has no chat"
    return False, "", f"unknown target {kind!r}"


# ---------------------------------------------------------------- send

def _placeholders() -> tuple[str, ...]:
    return tuple(freebuff_ui.PLACEHOLDERS)


def _composer_value(hwnd: int) -> tuple[dict | None, str]:
    comp = freebuff_ui.composer(hwnd)
    if not comp:
        return None, ""
    value = comp["value"] or ""
    if value.strip() in _placeholders():
        value = ""
    return comp, value


def _restore(previous: int, previous_title: str, cursor, old_clipboard) -> None:
    voice.release_modifiers()
    try:
        user32.SetCursorPos(cursor.x, cursor.y)
    except Exception:
        pass
    if old_clipboard is not None:
        voice.set_clipboard_text(old_clipboard)
    else:
        voice.set_clipboard_text("")
    if previous and previous != find_freebuff_window():
        voice.activate_window(previous)
        time.sleep(0.15)
    log(f"send: clipboard restored, modifiers released, focus back to {previous_title or 'previous window'!r}")


def send_job(hwnd: int, message: str, kind: str, name: str) -> tuple[bool, str, str]:
    """Send message to the target chat. Returns (sent, chat title, note)."""
    previous = int(user32.GetForegroundWindow() or 0)
    previous_title = voice.window_title(previous)
    cursor = voice.POINT()
    user32.GetCursorPos(ctypes.byref(cursor))
    old_clipboard = voice.get_clipboard_text()
    chat_title = ""
    watcher = InputWatcher()
    watcher.start()
    watcher.ready.wait(2.0)
    try:
        if watcher.error:
            return False, "", f"cannot watch typing ({watcher.error}); not stealing focus"
        if not wait_for_quiet(watcher):
            return False, "", "keyboard or mouse is active; not stealing focus"

        if not voice.activate_window(hwnd):
            return False, "", "could not bring Freebuff to front"
        if not voice.wait_foreground(hwnd, 1.0):
            return False, "", "Freebuff did not stay in front"
        time.sleep(0.25)
        log(f"send: Freebuff is in front ({voice.window_title(hwnd)!r})")

        # Running turn check: the sidebar Working section plus local signals.
        open_sidebar(hwnd)
        busy = running_turns(hwnd)
        if busy:
            return False, "", "Freebuff shows a running turn (" + "; ".join(busy) + ")"

        ok, chat_title, err = open_target(hwnd, kind, name)
        if not ok:
            return False, "", err
        time.sleep(0.3)
        log(f"send: target chat is open: {chat_title!r}")

        # Check again after switching, in case the new chat has a running turn.
        busy = running_turns(hwnd)
        if busy:
            return False, "", "Freebuff shows a running turn (" + "; ".join(busy) + ")"

        comp, value = _composer_value(hwnd)
        if not comp:
            return False, "", "composer text box not found"
        if value:
            return False, "", f"composer already has text ({len(value)} chars); left untouched"
        left, top, right, bottom = comp["rect"]
        log(
            f"send: chat={chat_title!r} composer={comp['rect']} "
            f"placeholder={comp['placeholder']!r}"
        )

        if not wait_for_quiet(watcher, 3.0):
            return False, "", "keyboard or mouse is active; nothing typed"

        if not ensure_front(hwnd):
            return False, "", "Freebuff did not stay in front; nothing typed"
        voice.click_at((left + right) // 2, (top + bottom) // 2)
        time.sleep(0.15)
        comp, value = _composer_value(hwnd)
        if comp is None:
            return False, "", "composer text box not found after click"
        if value:
            return False, "", f"composer already has text ({len(value)} chars); left untouched"

        if not voice.set_clipboard_text(message):
            return False, "", "could not set the clipboard"
        if not ensure_front(hwnd):
            return False, "", "Freebuff did not stay in front; nothing typed"
        voice.key_combo(voice.VK_CONTROL, ord("A"))
        time.sleep(0.08)
        if not ensure_front(hwnd):
            return False, "", "Freebuff lost focus before paste; nothing typed"
        voice.key_combo(voice.VK_CONTROL, ord("V"))
        voice.release_modifiers()
        log(f"send: pasted {len(message)} chars into the composer")

        deadline = time.time() + PASTE_WAIT
        want = voice.norm_text(message)
        seen = ""
        landed = False
        while time.time() < deadline:
            time.sleep(0.05)
            _c, seen = _composer_value(hwnd)
            if voice.norm_text(seen) == want:
                landed = True
                break
        if not landed:
            log(f"send: text did not land in the composer within {PASTE_WAIT} s (box has {seen[:80]!r}); Enter not pressed")
            return False, chat_title, "text did not land in the composer; Enter not pressed"
        if not ensure_front(hwnd):
            return False, chat_title, "Freebuff lost focus before Enter; text left in composer, Enter not pressed"
        _c, seen = _composer_value(hwnd)
        if voice.norm_text(seen) != want:
            return False, chat_title, "composer text changed before Enter; Enter not pressed"
        log("send: text verified in the composer; pressing Enter once")

        voice.key_tap(voice.VK_RETURN)
        voice.release_modifiers()

        deadline = time.time() + CLEAR_WAIT
        cleared = False
        while time.time() < deadline:
            time.sleep(0.06)
            _c, value = _composer_value(hwnd)
            if not value:
                cleared = True
                break
        if not cleared:
            return False, chat_title, "Enter pressed but the composer still has text; check the chat"
        log("send: message sent; the composer is empty")
        return True, chat_title, ""
    finally:
        watcher.stop()
        _restore(previous, previous_title, cursor, old_clipboard)


# ---------------------------------------------------------------- main

def main() -> int:
    log("wake: start")
    try:
        queue_text = QUEUE_FILE.read_text(encoding="utf-8")
    except OSError as exc:
        log(f"wake: cannot read {QUEUE_FILE}: {exc}")
        return 1
    job = parse_job(queue_text)
    if job is None:
        log("wake: no ready job in QUEUE.md; nothing to do")
        return 0
    if job["error"]:
        log(f"wake: ready job on line {job['index'] + 1} skipped: {job['error']}")
        return 1

    kind = job["target_kind"]
    name = job["target_name"]
    label = f"{kind}: {name}" if kind else "chat: Buffy thread (default)"
    message = job["message"]
    log(f"wake: ready job on line {job['index'] + 1}; target={label}; text={message!r}")

    hwnd = find_freebuff_window()
    if not hwnd:
        log("wake: Freebuff Desktop window not found; job stays ready")
        return 1

    try:
        sent, chat_title, note = send_job(hwnd, message, kind, name)
    except Exception as exc:
        log(f"wake: send failed with an error: {exc}; job stays ready")
        return 1

    if not sent:
        log(f"wake: skipped; job stays ready; reason: {note}")
        return 1

    try:
        mark_sent(QUEUE_FILE, job["index"])
        log("wake: QUEUE.md marked '- [sent] <time>' for this job")
    except OSError as exc:
        log(f"wake: message was sent but QUEUE.md could not be updated: {exc}")
        return 1
    log(f"wake: done; one job sent to {chat_title!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

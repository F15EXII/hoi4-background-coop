"""Private-desktop backend extracted from the live-tested local player adapter."""
import ctypes as c
from ctypes import wintypes as w
from contextlib import contextmanager
from pathlib import Path
import subprocess
import time
import hashlib
import pywintypes
import win32con, win32api, win32event, win32gui, win32process, win32security, win32service
from . import winapi
from .config import validate
DESKTOP = "HOI4BackgroundCoop"
EXE = Path("unconfigured/hoi4.exe").resolve()
CONFIG = None
MENU_KEYS = {"confirm":win32con.VK_RETURN,"back":win32con.VK_ESCAPE,"pause_resume":win32con.VK_SPACE}
def configure(config):
    global DESKTOP, EXE, CONFIG
    CONFIG = validate(config)
    DESKTOP, EXE = CONFIG["desktop"], Path(CONFIG["client_exe"])

@contextmanager
def private_thread_desktop():
    previous = win32service.GetThreadDesktop(win32api.GetCurrentThreadId())
    desk = win32service.OpenDesktop(DESKTOP, 0, False, 0xcf)
    try:
        desk.SetThreadDesktop()
        try:
            yield
        finally:
            previous.SetThreadDesktop()
    finally:
        previous.Detach()
        desk.CloseDesktop()


def game_window():
    pid = instance_pid()
    if not pid:
        raise RuntimeError("The configured agent client is not running")
    desk = win32service.OpenDesktop(DESKTOP, 0, False, 0x41)
    try:
        for hwnd in desk.EnumDesktopWindows():
            if (win32process.GetWindowThreadProcessId(hwnd)[1] == pid
                    and win32gui.GetWindowText(hwnd).startswith("Hearts of Iron IV")):
                return int(hwnd)
    finally:
        desk.CloseDesktop()
    raise RuntimeError("客户端窗口尚未就绪")


def menu_action(action):
    key = MENU_KEYS[action]
    with private_thread_desktop():
        hwnd = game_window()
        scan = win32api.MapVirtualKey(key, 0)
        key_data = (scan << 16) | 1
        win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, key, key_data)
        time.sleep(.045)
        win32gui.PostMessage(hwnd, win32con.WM_KEYUP, key, key_data | 0xc0000000)
    return {"submitted": action, "confirmed": False}


def type_text(value, replace=False):
    if not isinstance(value, str) or not 1 <= len(value) <= 120 or not value.isprintable():
        raise ValueError("请输入 1 到 120 个可显示字符")
    if not isinstance(replace, bool):
        raise ValueError("replace必须为布尔值")
    with private_thread_desktop():
        hwnd = game_window()
        if replace:
            # Clear either side of the caret without touching the real keyboard.
            # The field must already have focus; keep the same 120-char bound.
            for _ in range(120):
                win32gui.PostMessage(hwnd, win32con.WM_CHAR, 8, 1)
            scan = win32api.MapVirtualKey(win32con.VK_DELETE, 0)
            for _ in range(120):
                win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, win32con.VK_DELETE, (scan << 16) | 1)
                win32gui.PostMessage(hwnd, win32con.WM_KEYUP, win32con.VK_DELETE, (scan << 16) | 0xc0000001)
        encoded = value.encode("utf-16-le")
        for offset in range(0, len(encoded), 2):
            unit = int.from_bytes(encoded[offset:offset + 2], "little")
            win32gui.PostMessage(hwnd, win32con.WM_CHAR, unit, 1)
    return {"submitted": True, "confirmed": False}


def click(x, y, *, button="left"):
    """Click coordinates from snapshot() relative to the agent's private desktop."""
    return pointer([(x, y)], button)


def pointer(points, button):
    if not isinstance(points, (tuple, list)) or not 1 <= len(points) <= 12:
        raise ValueError("请提供 1 到 12 个游戏窗口内的坐标")
    if button not in ("left", "right", "middle"):
        raise ValueError("按钮必须是 left、right 或 middle")
    start = time.perf_counter()
    with private_thread_desktop():
        hwnd = game_window()
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width, height = right - left, bottom - top
        scale = min(1.0, 1100 / width, 680 / height)
        _, _, cw, ch = win32gui.GetClientRect(hwnd)
        targets = []
        for x, y in points:
            if not (type(x) is int and type(y) is int and
                    0 <= x < round(width * scale) and 0 <= y < round(height * scale)):
                raise ValueError("坐标超出当前游戏截图")
            px, py = left + round(x / scale), top + round(y / scale)
            cx, cy = win32gui.ScreenToClient(hwnd, (px, py))
            if not (0 <= cx < cw and 0 <= cy < ch):
                raise ValueError("只能操作游戏客户区")
            targets.append((px, py, win32api.MAKELONG(cx, cy)))
        # The inactive desktop has no hardware cursor. HOI4 hit-tests from its origin.
        # Align only the private game window with that origin for this one click.
        flags = win32con.SWP_NOACTIVATE | win32con.SWP_NOSIZE | win32con.SWP_NOZORDER
        buttons = {
            "left": (win32con.WM_LBUTTONDOWN, win32con.WM_LBUTTONUP, win32con.MK_LBUTTON),
            "right": (win32con.WM_RBUTTONDOWN, win32con.WM_RBUTTONUP, win32con.MK_RBUTTON),
            "middle": (win32con.WM_MBUTTONDOWN, win32con.WM_MBUTTONUP, win32con.MK_MBUTTON),
        }
        down, up, mask = buttons[button]
        pressed = False
        arg = targets[0][2]

        def position(target):
            px, py, coordinates = target
            win32gui.SetWindowPos(hwnd, 0, left - px, top - py, 0, 0, flags)
            time.sleep(.08)
            return coordinates

        try:
            arg = position(targets[0])
            win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, arg)
            win32gui.PostMessage(hwnd, down, mask, arg)
            pressed = True
            time.sleep(.05)
            for target in targets[1:]:
                arg = position(target)
                win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, mask, arg)
                time.sleep(.07)
        finally:
            if pressed:
                win32gui.PostMessage(hwnd, up, 0, arg)
                time.sleep(.04)
            win32gui.SetWindowPos(hwnd, 0, left, top, 0, 0, flags)
    return {"submitted": list(points[0]) if len(points) == 1 else points, "confirmed": False,
            "local_ms": round((time.perf_counter() - start) * 1000)}


def scroll(x, y, direction, steps=1):
    """Deliver wheel events to the bound fish window, never the foreground."""
    if direction not in ("up", "down") or type(steps) is not int or not 1 <= steps <= 12:
        raise ValueError("方向须为up/down，steps须为1到12")
    with private_thread_desktop():
        hwnd = game_window()
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        scale = min(1.0, 1100 / (right-left), 680 / (bottom-top))
        if not (type(x) is int and type(y) is int and
                0 <= x < round((right-left)*scale) and 0 <= y < round((bottom-top)*scale)):
            raise ValueError("坐标超出当前游戏截图")
        px, py = left + round(x/scale), top + round(y/scale)
        cx, cy = win32gui.ScreenToClient(hwnd, (px, py))
        _, _, cw, ch = win32gui.GetClientRect(hwnd)
        if not (0 <= cx < cw and 0 <= cy < ch):
            raise ValueError("只能操作游戏客户区")
        flags = win32con.SWP_NOACTIVATE | win32con.SWP_NOSIZE | win32con.SWP_NOZORDER
        try:
            win32gui.SetWindowPos(hwnd, 0, left-px, top-py, 0, 0, flags)
            time.sleep(.08)
            win32gui.PostMessage(hwnd, win32con.WM_MOUSEMOVE, 0, win32api.MAKELONG(cx, cy))
            delta = 120 if direction == "up" else -120
            for _ in range(steps):
                win32gui.PostMessage(hwnd, win32con.WM_MOUSEWHEEL,
                                     win32api.MAKELONG(0, delta & 0xffff), 0)
                time.sleep(.07)
        finally:
            win32gui.SetWindowPos(hwnd, 0, left, top, 0, 0, flags)
    return {"submitted": True, "confirmed": False, "steps": steps}


def snapshot():
    import io
    import struct
    from PIL import Image
    with private_thread_desktop():
        hwnd = game_window()
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        width, height = right - left, bottom - top
        hdc = win32gui.GetWindowDC(hwnd)
        mem = win32gui.CreateCompatibleDC(hdc)
        bitmap = win32gui.CreateCompatibleBitmap(hdc, width, height)
        try:
            old = win32gui.SelectObject(mem, bitmap)
            try:
                if not c.windll.user32.PrintWindow(w.HWND(hwnd), w.HDC(mem), 2):
                    raise RuntimeError("游戏窗口未返回画面")
            finally:
                win32gui.SelectObject(mem, old)
            header = c.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, width, -height,
                                                        1, 32, 0, 0, 0, 0, 0, 0))
            pixels = c.create_string_buffer(width * height * 4)
            lines = c.windll.gdi32.GetDIBits(w.HDC(mem), w.HANDLE(int(bitmap)), 0, height,
                                             pixels, header, 0)
            if lines != height:
                raise RuntimeError("游戏窗口返回的画面不完整")
            frame = Image.frombytes("RGB", (width, height), pixels.raw, "raw", "BGRX")
        finally:
            win32gui.DeleteObject(bitmap)
            win32gui.DeleteDC(mem)
            win32gui.ReleaseDC(hwnd, hdc)
    frame.thumbnail((1100, 680))
    output = io.BytesIO()
    frame.save(output, "JPEG", quality=84)
    return output.getvalue()


def instance_pid():
    for pid, path in winapi.hoi4_processes():
        if path and winapi.same_path(path, str(EXE)):
            return pid
    return None


def status():
    pid = instance_pid()
    windows = []
    desktop_access = None
    if pid:
        try:
            desk = win32service.OpenDesktop(DESKTOP, 0, False, 0x41)
        except pywintypes.error as exc:
            if exc.winerror not in (2, 5):
                raise
            desktop_access = "access_denied" if exc.winerror == 5 else "unavailable"
        else:
            desktop_access = "accessible"
            try:
                try:
                    handles = desk.EnumDesktopWindows()
                except pywintypes.error as exc:
                    if exc.winerror != 0:
                        raise
                    handles = ()
                for hwnd in handles:
                    if win32process.GetWindowThreadProcessId(hwnd)[1] == pid:
                        title = win32gui.GetWindowText(hwnd)
                        if title:
                            windows.append(title)
            finally:
                desk.CloseDesktop()
    return {"running": bool(pid), "pid": pid, "windows": windows,
            "desktop_access": desktop_access, "multiplayer_connection": "not_checked"}


@contextmanager
def mutex(name):
    lock = win32event.CreateMutex(None, False, "Local\\" + DESKTOP + hashlib.sha256(str(EXE).encode()).hexdigest()[:12] + name)
    result = win32event.WaitForSingleObject(lock, 8000)
    try:
        if result not in (0, 0x80):
            raise RuntimeError("客户端正在处理另一条指令，请稍后重试")
        try:
            yield
        finally:
            win32event.ReleaseMutex(lock)
    finally:
        lock.Close()


def desktop_security():
    token = win32security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        user_sid, _ = win32security.GetTokenInformation(token, win32security.TokenUser)
        owner_account = win32security.ConvertSidToStringSid(user_sid)
    finally:
        token.Close()
    attrs = pywintypes.SECURITY_ATTRIBUTES()
    attrs.SECURITY_DESCRIPTOR = win32security.ConvertStringSecurityDescriptorToSecurityDescriptor(
        f"D:(A;;GA;;;{owner_account})(A;;GA;;;OW)(A;;GA;;;SY)(A;;0x00cf;;;AC)S:(ML;;NW;;;LW)", 1)
    return attrs


def close():
    pid = instance_pid()
    if not pid:
        return {"running": False}
    with private_thread_desktop():
        win32gui.PostMessage(game_window(), win32con.WM_CLOSE, 0, 0)
    return {"requested_close": True, "pid": pid}


def launch():
    """The verified ordinary-process/private-desktop launcher, without AppContainer."""
    if CONFIG is None:
        raise ValueError("Configure the agent client first")
    with mutex("Launch"):
        if instance_pid():
            return {**status(), "already_running": True}
        if not EXE.is_file():
            raise FileNotFoundError("Prepare a separate agent game copy before launching")
        if winapi.memory_status()["commit_free_gb"] < CONFIG["min_free_commit_gb"]:
            raise RuntimeError("Insufficient free committed memory")
        desk = win32service.CreateDesktop(DESKTOP, 0, 0x1ff, desktop_security())
        try:
            startup = win32process.STARTUPINFO()
            startup.lpDesktop = "WinSta0\\" + DESKTOP
            process, thread, pid, tid = win32process.CreateProcess(
                str(EXE), subprocess.list2cmdline([str(EXE),"-gdpr-compliant","-windowed"]),
                None,None,False,0,None,str(EXE.parent),startup)
            try:
                time.sleep(1)
                code=win32process.GetExitCodeProcess(process)
                if code != 259:
                    return {"started":False,"pid":pid,"exit_code":code}
                return {"started":True,"pid":pid,"desktop":DESKTOP,"multiplayer_connection":"not_checked"}
            finally:
                win32api.CloseHandle(thread)
                win32api.CloseHandle(process)
        finally:
            desk.CloseDesktop()

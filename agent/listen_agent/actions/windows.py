# windows: the real system calls behind the primitives (tests use FakeSystem instead)
import ctypes
import os
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path
from typing import Any

from listen_agent.actions.keys import KEYS, MODIFIERS
from listen_agent.actions.registry import ActionError, AppNotInstalledError

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_shell32 = ctypes.WinDLL("shell32", use_last_error=True)
_ole32 = ctypes.WinDLL("ole32")

# declared types, so 64-bit window and process handles are never cut short
_EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_EnumProc, wintypes.LPARAM]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
_user32.GetWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.restype = wintypes.BOOL
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.OpenProcess.restype = wintypes.HANDLE
_kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.GetProcessId.argtypes = [wintypes.HANDLE]
_kernel32.GetProcessId.restype = wintypes.DWORD
_user32.GetForegroundWindow.restype = wintypes.HWND
_kernel32.GetApplicationUserModelId.argtypes = [
    wintypes.HANDLE, ctypes.POINTER(ctypes.c_uint32), wintypes.LPWSTR]
_kernel32.GetApplicationUserModelId.restype = ctypes.c_long  # 0, or an error code
_ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
_ole32.CoInitializeEx.restype = ctypes.c_long  # an HRESULT: below 0 means it failed

_GW_OWNER, _WM_CLOSE, _SW_RESTORE = 4, 0x0010, 9
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SEE_MASK_NOCLOSEPROCESS, _SEE_MASK_FLAG_NO_UI, _SW_SHOWNORMAL = 0x40, 0x400, 1
_COINIT_APARTMENTTHREADED, _COINIT_DISABLE_OLE1DDE = 0x2, 0x4
_APP_ID_MAX = 130  # APPLICATION_USER_MODEL_ID_MAX_LENGTH
_INPUT_KEYBOARD, _KEYEVENTF_EXTENDEDKEY, _KEYEVENTF_KEYUP = 1, 0x1, 0x2
# the extended block (arrows, Home, ...): without the flag Windows reads them as the number pad
_EXTENDED = {"delete", "left", "up", "right", "down", "home", "end", "pageup", "pagedown"}
# the desktop and the taskbar belong to explorer.exe too; closing "File Explorer" must spare them
_SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


class _ShellExecuteInfo(ctypes.Structure):  # SHELLEXECUTEINFOW
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
        ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
        ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
        ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
        ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
    ]


class _KeyInput(ctypes.Structure):  # KEYBDINPUT
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _MouseInput(ctypes.Structure):  # MOUSEINPUT: the largest kind, so INPUT has Windows' size
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _Input(ctypes.Structure):  # INPUT
    class _Kinds(ctypes.Union):
        _fields_ = [("ki", _KeyInput), ("mi", _MouseInput)]

    _anonymous_ = ("kinds",)
    _fields_ = [("type", wintypes.DWORD), ("kinds", _Kinds)]


_user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_Input), ctypes.c_int]
_user32.SendInput.restype = wintypes.UINT
_shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(_ShellExecuteInfo)]
_shell32.ShellExecuteExW.restype = wintypes.BOOL


def launch_error(code: int) -> ActionError:
    """Why ShellExecuteExW failed, from Windows' error code; never the path (it names the app)."""
    if code in (2, 3):  # file / path not found: uninstalled since the last rebuild
        return AppNotInstalledError("the app isn't installed any more")
    if code in (5, 1260):  # access denied / blocked by a policy
        return ActionError("Windows blocked the app")
    if code == 1223:  # the admin prompt was answered "No"
        return ActionError("starting the app was cancelled")
    return ActionError("the app could not be started")


@contextmanager
def _com():
    # Microsoft: each thread switches COM on before using it; Listen's worker threads don't have it
    # (S2-20, and pycaw measured in S2-05). Shell extensions and pycaw both need it
    result = _ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED | _COINIT_DISABLE_OLE1DDE)
    try:
        yield
    finally:
        if result >= 0:
            _ole32.CoUninitialize()


def _speakers():
    from pycaw.pycaw import AudioUtilities  # Windows only: tests with FakeSystem never load it

    return AudioUtilities.GetSpeakers().EndpointVolume


def _read_volume() -> tuple[int, bool]:
    # its own function, so pycaw's objects are released before COM is switched off
    speakers = _speakers()
    return round(speakers.GetMasterVolumeLevelScalar() * 100), bool(speakers.GetMute())


def _write_volume(level: int, muted: bool) -> None:
    # never a loud moment: muting goes silent before the level changes, unmuting comes after it
    speakers = _speakers()
    if muted:
        speakers.SetMute(True, None)
    speakers.SetMasterVolumeLevelScalar(level / 100, None)
    if not muted:
        speakers.SetMute(False, None)


def _app_id_of(pid: int) -> str:
    # the AppUserModelID of a store app's process, or "" for every other program
    handle = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = ctypes.c_uint32(_APP_ID_MAX)
        buffer = ctypes.create_unicode_buffer(size.value)
        if _kernel32.GetApplicationUserModelId(handle, ctypes.byref(size), buffer):
            return ""
        return buffer.value
    finally:
        _kernel32.CloseHandle(handle)


def _program_of(pid: int) -> str:
    # the full path of the program a process is running, or "" if Windows won't say
    handle = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not _kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return ""
        return os.path.normcase(buffer.value)
    finally:
        _kernel32.CloseHandle(handle)


def _class_of(window: int) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(window, buffer, len(buffer))
    return buffer.value


class WindowsSystem:
    def __init__(self, apps: Any) -> None:
        self.apps = apps  # the app index (S2-03): the only way to name an app

    def open_url(self, url: str) -> None:
        os.startfile(url)  # the default browser

    def launch(self, shortcut: Path | str) -> int | None:
        # like a double-click: Windows applies the shortcut's arguments, "Start in" folder and file
        # type, and gives a console program its own window. A str is a store app's
        # shell:AppsFolder\<AppUserModelID>. NO_UI: Listen says why it failed, Windows shows no box
        info = _ShellExecuteInfo(cbSize=ctypes.sizeof(_ShellExecuteInfo),
                                 fMask=_SEE_MASK_NOCLOSEPROCESS | _SEE_MASK_FLAG_NO_UI,
                                 lpFile=str(shortcut), nShow=_SW_SHOWNORMAL)
        with _com():  # Microsoft: shortcuts may be handled by COM shell extensions
            started = _shell32.ShellExecuteExW(ctypes.byref(info))
            code = ctypes.get_last_error()  # read at once: the next Windows call may overwrite it
        if not started:
            raise launch_error(code)
        if not info.hProcess:
            return None  # store apps, or apps handed to a copy already running: no process of ours
        try:
            return _kernel32.GetProcessId(info.hProcess) or None
        finally:
            _kernel32.CloseHandle(info.hProcess)

    def volume(self) -> tuple[int, bool]:
        """The master volume (0-100) and whether it is muted."""
        with _com():
            return _read_volume()

    def set_volume(self, level: int, muted: bool) -> None:
        with _com():
            _write_volume(level, muted)

    def in_front(self, app: Any) -> bool:
        """Whether the window in front is this app's: a store app by its id, others by path."""
        window = _user32.GetForegroundWindow()
        if not window:
            return False
        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
        if app.app_id:
            return _app_id_of(pid.value) == app.app_id
        return app.target is not None and _program_of(pid.value) == os.path.normcase(app.target)

    def press(self, modifiers: frozenset[str], key: str) -> None:
        # like fingers: the modifiers down, the key down and up, then the modifiers up in reverse
        codes = [(MODIFIERS[name], 0) for name in sorted(modifiers)]
        codes.append((KEYS[key], _KEYEVENTF_EXTENDEDKEY if key in _EXTENDED else 0))
        events = codes + [(code, flags | _KEYEVENTF_KEYUP) for code, flags in reversed(codes)]
        inputs = (_Input * len(events))(*(
            _Input(type=_INPUT_KEYBOARD, ki=_KeyInput(wVk=code, dwFlags=flags))
            for code, flags in events))
        if _user32.SendInput(len(inputs), inputs, ctypes.sizeof(_Input)) != len(inputs):
            raise ActionError("Windows did not take the key presses")

    def windows_of(self, program: Path) -> list[int]:
        """Visible top-level windows whose process runs this program."""
        wanted = os.path.normcase(str(program))
        found: list[int] = []

        def visit(window, _):
            if (_user32.IsWindowVisible(window) and not _user32.GetWindow(window, _GW_OWNER)
                    and _class_of(window) not in _SHELL_CLASSES):
                pid = wintypes.DWORD()
                _user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
                if _program_of(pid.value) == wanted:
                    found.append(window)
            return True

        _user32.EnumWindows(_EnumProc(visit), 0)
        return found

    def focus_window(self, window: int) -> None:
        if _user32.IsIconic(window):
            _user32.ShowWindow(window, _SW_RESTORE)  # un-minimise first
        if not _user32.SetForegroundWindow(window):
            # Windows often refuses this to a program running in the background
            raise ActionError("Windows did not let Listen bring that app to the front")

    def close_window(self, window: int) -> None:
        _user32.PostMessageW(window, _WM_CLOSE, 0, 0)  # the same message clicking X sends

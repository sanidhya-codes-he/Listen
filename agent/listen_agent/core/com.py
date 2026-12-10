# COM: Windows' object system, used by shell extensions, pycaw and the audio mixer. Windows only
import ctypes
from collections.abc import Iterator
from contextlib import contextmanager
from ctypes import wintypes

_ole32 = ctypes.WinDLL("ole32")
_ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
_ole32.CoInitializeEx.restype = ctypes.c_long  # an HRESULT: below 0 means it failed
_COINIT_APARTMENTTHREADED, _COINIT_DISABLE_OLE1DDE = 0x2, 0x4


@contextmanager
def com_thread() -> Iterator[None]:
    # Microsoft: each thread switches COM on before using it; Listen's worker threads don't have it
    # (S2-20, and pycaw measured in S2-05). Release COM objects before the block ends
    result = _ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED | _COINIT_DISABLE_OLE1DDE)
    try:
        yield
    finally:
        if result >= 0:
            _ole32.CoUninitialize()

from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ctypes import wintypes
import ctypes
import time

_CLIPBOARD_OPEN_TIMEOUT = 0.5
_CLIPBOARD_RETRY_INTERVAL = 0.01
_CF_UNICODETEXT = 13
_GMEM_MOVEABLE = 0x0002

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error = True)
_user32.OpenClipboard.argtypes = [wintypes.HWND]
_user32.OpenClipboard.restype = wintypes.BOOL
_user32.CloseClipboard.argtypes = []
_user32.CloseClipboard.restype = wintypes.BOOL
_user32.EmptyClipboard.argtypes = []
_user32.EmptyClipboard.restype = wintypes.BOOL
_user32.GetClipboardData.argtypes = [wintypes.UINT]
_user32.GetClipboardData.restype = wintypes.HANDLE
_user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
_user32.SetClipboardData.restype = wintypes.HANDLE
_user32.CreateWindowExW.argtypes = [
    wintypes.DWORD,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.DWORD,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.HWND,
    wintypes.HMENU,
    wintypes.HINSTANCE,
    wintypes.LPVOID
]
_user32.CreateWindowExW.restype = wintypes.HWND
_user32.DestroyWindow.argtypes = [wintypes.HWND]
_user32.DestroyWindow.restype = wintypes.BOOL
_kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
_kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
_kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalLock.restype = wintypes.LPVOID
_kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalUnlock.restype = wintypes.BOOL
_kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalFree.restype = wintypes.HGLOBAL

def _open_clipboard(owner_window):
    deadline = time.perf_counter() + _CLIPBOARD_OPEN_TIMEOUT
    while True:
        if _user32.OpenClipboard(owner_window): return
        if time.perf_counter() >= deadline:
            raise OSError("Could not open the Windows clipboard.")
        time.sleep(_CLIPBOARD_RETRY_INTERVAL)

def _get_clipboard_text():
    _open_clipboard(None)
    try:
        clipboard_handle = _user32.GetClipboardData(_CF_UNICODETEXT)
        if not clipboard_handle:
            return ""
        locked_memory = _kernel32.GlobalLock(clipboard_handle)
        if not locked_memory: raise OSError("Could not read text from the Windows clipboard.")
        try: return ctypes.wstring_at(locked_memory)
        finally: _kernel32.GlobalUnlock(clipboard_handle)
    finally: _user32.CloseClipboard()

def _set_clipboard_text(text):
    owner_window = _user32.CreateWindowExW(0, "STATIC", "", 0, 0, 0, 0, 0, None, None, None, None)
    if not owner_window:
        raise OSError("Could not create a clipboard owner window.")
    clipboard_open = False
    memory_handle = None
    try:
        _open_clipboard(owner_window)
        clipboard_open = True
        if not _user32.EmptyClipboard(): raise OSError("Could not empty the Windows clipboard.")
        text = str(text)
        if text:
            text_buffer = ctypes.create_unicode_buffer(text)
            memory_handle = _kernel32.GlobalAlloc(_GMEM_MOVEABLE, ctypes.sizeof(text_buffer))
            if not memory_handle: raise OSError("Could not allocate clipboard text memory.")
            locked_memory = _kernel32.GlobalLock(memory_handle)
            if not locked_memory: raise OSError("Could not lock clipboard text memory.")
            try: ctypes.memmove(locked_memory, ctypes.addressof(text_buffer), ctypes.sizeof(text_buffer))
            finally: _kernel32.GlobalUnlock(memory_handle)
            if not _user32.SetClipboardData(_CF_UNICODETEXT, memory_handle):
                raise OSError("Could not set text in the Windows clipboard.")
            memory_handle = None
    finally:
        if clipboard_open: _user32.CloseClipboard()
        if memory_handle: _kernel32.GlobalFree(memory_handle)
        _user32.DestroyWindow(owner_window)
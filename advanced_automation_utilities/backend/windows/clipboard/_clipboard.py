from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ctypes import wintypes
from PIL import Image
from pathlib import Path
from io import BytesIO
import ctypes
import time
import os
import struct

_CLIPBOARD_OPEN_TIMEOUT = 0.5
_CLIPBOARD_RETRY_INTERVAL = 0.01
_ANSI_TEXT_FORMAT = 1
_BITMAP_FORMAT = 2
_METAFILE_PICTURE_FORMAT = 3
_DEVICE_INDEPENDENT_BITMAP_FORMAT = 8
_PALETTE_FORMAT = 9
_UNICODE_TEXT_FORMAT = 13
_ENHANCED_METAFILE_FORMAT = 14
_FILE_DROP_FORMAT = 15
_DEVICE_INDEPENDENT_BITMAP_V5_FORMAT = 17
_MOVABLE_GLOBAL_MEMORY = 0x0002
_HTML_FORMAT_NAME = "HTML Format"
_RICH_TEXT_FORMAT_NAME = "Rich Text Format"
_STANDARD_FORMATS = {
    "CF_TEXT": (_ANSI_TEXT_FORMAT, "plain_text"),
    "CF_BITMAP": (_BITMAP_FORMAT, "CF_BITMAP"),
    "CF_METAFILEPICT": (_METAFILE_PICTURE_FORMAT, "CF_METAFILEPICT"),
    "CF_DIB": (_DEVICE_INDEPENDENT_BITMAP_FORMAT, "image"),
    "CF_PALETTE": (_PALETTE_FORMAT, "CF_PALETTE"),
    "CF_UNICODETEXT": (_UNICODE_TEXT_FORMAT, "plain_text"),
    "CF_ENHMETAFILE": (_ENHANCED_METAFILE_FORMAT, "CF_ENHMETAFILE"),
    "CF_HDROP": (_FILE_DROP_FORMAT, "file_paths"),
    "CF_DIBV5": (_DEVICE_INDEPENDENT_BITMAP_V5_FORMAT, "image")
}
_FORMAT_ALIASES = {
    "plain_text": "CF_UNICODETEXT",
    "html_text": _HTML_FORMAT_NAME,
    "rich_text_format": _RICH_TEXT_FORMAT_NAME,
    "image": "CF_DIBV5",
    "file_paths": "CF_HDROP"
}
_UNSUPPORTED_SNAPSHOT_FORMATS = {
    _BITMAP_FORMAT, _METAFILE_PICTURE_FORMAT, _PALETTE_FORMAT, _ENHANCED_METAFILE_FORMAT
}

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
_user32.EnumClipboardFormats.argtypes = [wintypes.UINT]
_user32.EnumClipboardFormats.restype = wintypes.UINT
_user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
_user32.RegisterClipboardFormatW.restype = wintypes.UINT
_user32.GetClipboardFormatNameW.argtypes = [wintypes.UINT, wintypes.LPWSTR, ctypes.c_int]
_user32.GetClipboardFormatNameW.restype = ctypes.c_int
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
_kernel32.GlobalSize.argtypes = [wintypes.HGLOBAL]
_kernel32.GlobalSize.restype = ctypes.c_size_t

def _open_clipboard(owner_window):
    deadline = time.perf_counter() + _CLIPBOARD_OPEN_TIMEOUT
    while True:
        if _user32.OpenClipboard(owner_window): return
        if time.perf_counter() >= deadline:
            raise OSError("Could not open the Windows clipboard.")
        time.sleep(_CLIPBOARD_RETRY_INTERVAL)

def _get_clipboard_formats():
    _open_clipboard(None)
    try:
        format_names = []
        for format_id in _clipboard_format_ids():
            format_name = _clipboard_format_name(format_id)
            if format_name not in format_names: format_names.append(format_name)
        return tuple(format_names)
    finally: _user32.CloseClipboard()

def _get_clipboard_snapshot():
    _open_clipboard(None)
    try:
        snapshot = []
        snapshot_format_names = set()
        for format_id in _clipboard_format_ids():
            if format_id in _UNSUPPORTED_SNAPSHOT_FORMATS: continue
            data = _read_global_data(format_id)
            if data is None: continue
            format_name = _snapshot_format_name(format_id)
            if format_name in snapshot_format_names: continue
            snapshot.append((format_name, data))
            snapshot_format_names.add(format_name)
        return tuple(snapshot)
    finally: _user32.CloseClipboard()

def _get_clipboard_content(format_name = None):
    requested_format_ids = None
    if format_name is not None:
        match format_name:
            case "plain_text": requested_format_ids = (_UNICODE_TEXT_FORMAT, _ANSI_TEXT_FORMAT)
            case "image":
                requested_format_ids = (
                    _DEVICE_INDEPENDENT_BITMAP_V5_FORMAT, _DEVICE_INDEPENDENT_BITMAP_FORMAT
                )
            case _: requested_format_ids = (_clipboard_format_id(format_name),)
    _open_clipboard(None)
    try:
        format_ids = _clipboard_format_ids()
        if requested_format_ids is not None:
            for format_id in requested_format_ids:
                if format_id not in format_ids: continue
                data = _read_global_data(format_id)
                if data is not None:
                    return _decode_clipboard_content(format_id, data)
            return None
        for format_id in (
            _FILE_DROP_FORMAT,
            _DEVICE_INDEPENDENT_BITMAP_V5_FORMAT,
            _DEVICE_INDEPENDENT_BITMAP_FORMAT,
            _UNICODE_TEXT_FORMAT,
            _ANSI_TEXT_FORMAT
        ):
            if format_id in format_ids:
                data = _read_global_data(format_id)
                if data is not None:
                    return _decode_clipboard_content(format_id, data)
        registered_formats = [
            format_id for format_id in format_ids
            if _registered_clipboard_format_name(format_id) in {_HTML_FORMAT_NAME, _RICH_TEXT_FORMAT_NAME}
        ]
        for format_id in registered_formats:
            data = _read_global_data(format_id)
            if data is not None:
                return _decode_clipboard_content(format_id, data)
        for format_id in format_ids:
            if format_id < 0xC000: continue
            data = _read_global_data(format_id)
            if data is not None:
                return data
        return None
    finally: _user32.CloseClipboard()

def _set_clipboard_content(content, format_name):
    clipboard_data = _clipboard_data(content, format_name)
    _set_clipboard_formats(clipboard_data)

def _set_clipboard_formats(clipboard_data):
    prepared_data = [(_clipboard_format_id(format_name), data) for format_name, data in clipboard_data]
    owner_window = _user32.CreateWindowExW(0, "STATIC", "", 0, 0, 0, 0, 0, None, None, None, None)
    if not owner_window:
        raise OSError("Could not create a clipboard owner window.")
    clipboard_open = False
    allocated_handles = []
    try:
        _open_clipboard(owner_window)
        clipboard_open = True
        if not _user32.EmptyClipboard(): raise OSError("Could not empty the Windows clipboard.")
        for format_id, data in prepared_data:
            memory_handle = _kernel32.GlobalAlloc(_MOVABLE_GLOBAL_MEMORY, max(1, len(data)))
            if not memory_handle: raise OSError("Could not allocate clipboard data memory.")
            allocated_handles.append(memory_handle)
            locked_memory = _kernel32.GlobalLock(memory_handle)
            if not locked_memory: raise OSError("Could not lock clipboard data memory.")
            try:
                if data: ctypes.memmove(locked_memory, data, len(data))
            finally: _kernel32.GlobalUnlock(memory_handle)
            if not _user32.SetClipboardData(format_id, memory_handle):
                raise OSError(f"Could not set clipboard format {_clipboard_format_name(format_id)}.")
            allocated_handles.remove(memory_handle)
    finally:
        if clipboard_open: _user32.CloseClipboard()
        for memory_handle in allocated_handles: _kernel32.GlobalFree(memory_handle)
        _user32.DestroyWindow(owner_window)

def _clipboard_data(content, format_name):
    if format_name is None:
        if isinstance(content, str): return [("plain_text", _encode_unicode_text(content))]
        if isinstance(content, Image.Image):
            return [("image", _encode_image(content, _DEVICE_INDEPENDENT_BITMAP_V5_FORMAT))]
        if isinstance(content, os.PathLike): return [("file_paths", _encode_file_paths([content]))]
        if (
            isinstance(content, (list, tuple))
            and all(isinstance(path, (str, os.PathLike)) for path in content)
        ): return [("file_paths", _encode_file_paths(content))]
        raise TypeError("Unsupported clipboard content; specify a format for raw bytes.")
    normalized_format = _FORMAT_ALIASES.get(format_name, format_name)
    if normalized_format == "CF_UNICODETEXT":
        if not isinstance(content, str):
            raise TypeError("The plain_text format requires a string.")
        return [("plain_text", _encode_unicode_text(content))]
    if normalized_format == _HTML_FORMAT_NAME:
        data = _encode_html(content) if isinstance(content, str) else _require_bytes(content)
        return [("html_text", data)]
    if normalized_format == _RICH_TEXT_FORMAT_NAME:
        data = content.encode("utf-8") if isinstance(content, str) else _require_bytes(content)
        return [("rich_text_format", data + (b"" if data.endswith(b"\0") else b"\0"))]
    if normalized_format in {"CF_DIB", "CF_DIBV5"}:
        if not isinstance(content, Image.Image):
            raise TypeError("The image format requires a Pillow image.")
        return [("image", _encode_image(content, _clipboard_format_id(normalized_format)))]
    if normalized_format == "CF_HDROP":
        if (
            not isinstance(content, (list, tuple))
            or not all(isinstance(path, (str, os.PathLike)) for path in content)
        ):
            raise TypeError("The file_paths format requires a sequence of paths.")
        return [("file_paths", _encode_file_paths(content))]
    return [(normalized_format, _require_bytes(content))]

def _clipboard_format_ids():
    format_ids = []
    previous_format_id = 0
    while True:
        format_id = _user32.EnumClipboardFormats(previous_format_id)
        if not format_id: return format_ids
        format_ids.append(format_id)
        previous_format_id = format_id

def _clipboard_format_id(format_name):
    if not isinstance(format_name, str):
        raise TypeError("Clipboard format names must be strings.")
    if not format_name or "\0" in format_name:
        raise ValueError("Clipboard format names must be non-empty and cannot contain null characters.")
    normalized_name = _FORMAT_ALIASES.get(format_name, format_name)
    if normalized_name in _STANDARD_FORMATS: return _STANDARD_FORMATS[normalized_name][0]
    format_id = _user32.RegisterClipboardFormatW(normalized_name)
    if not format_id:
        raise OSError(f"Could not register clipboard format {normalized_name}.")
    return format_id

def _clipboard_format_name(format_id):
    for standard_format_id, public_name in _STANDARD_FORMATS.values():
        if format_id == standard_format_id: return public_name
    registered_format_name = _registered_clipboard_format_name(format_id)
    if registered_format_name == _HTML_FORMAT_NAME: return "html_text"
    if registered_format_name == _RICH_TEXT_FORMAT_NAME: return "rich_text_format"
    return registered_format_name

def _snapshot_format_name(format_id):
    for standard_name, (standard_format_id, _) in _STANDARD_FORMATS.items():
        if format_id == standard_format_id: return standard_name
    return _registered_clipboard_format_name(format_id)

def _registered_clipboard_format_name(format_id):
    format_buffer = ctypes.create_unicode_buffer(256)
    if _user32.GetClipboardFormatNameW(format_id, format_buffer, len(format_buffer)):
        return format_buffer.value
    return f"CF_{format_id}"

def _read_global_data(format_id):
    memory_handle = _user32.GetClipboardData(format_id)
    if not memory_handle: return None
    data_size = _kernel32.GlobalSize(memory_handle)
    if not data_size:
        raise OSError(
            f"Could not determine the size of clipboard format {_clipboard_format_name(format_id)}."
        )
    locked_memory = _kernel32.GlobalLock(memory_handle)
    if not locked_memory:
        raise OSError(f"Could not read clipboard format {_clipboard_format_name(format_id)}.")
    try: return ctypes.string_at(locked_memory, data_size)
    finally: _kernel32.GlobalUnlock(memory_handle)

def _decode_clipboard_content(format_id, data):
    if format_id == _FILE_DROP_FORMAT: return _decode_file_paths(data)
    if format_id in {_DEVICE_INDEPENDENT_BITMAP_FORMAT, _DEVICE_INDEPENDENT_BITMAP_V5_FORMAT}:
        return _decode_image(data)
    if format_id in {_UNICODE_TEXT_FORMAT, _ANSI_TEXT_FORMAT}: return _decode_text(format_id, data)
    registered_format_name = _registered_clipboard_format_name(format_id)
    if registered_format_name == _HTML_FORMAT_NAME: return _decode_html(data)
    if registered_format_name == _RICH_TEXT_FORMAT_NAME:
        return data.rstrip(b"\0").decode("utf-8", errors = "replace")
    return data

def _decode_text(format_id, data):
    if format_id == _UNICODE_TEXT_FORMAT: return data.decode("utf-16-le", errors = "replace").rstrip("\0")
    return data.split(b"\0", 1)[0].decode("mbcs", errors = "replace")

def _decode_html(data):
    header = data.decode("utf-8", errors = "replace")
    start_fragment = _html_offset(header, "StartFragment")
    end_fragment = _html_offset(header, "EndFragment")
    if start_fragment is None or end_fragment is None: return header.rstrip("\0")
    return data[start_fragment:end_fragment].decode("utf-8", errors = "replace")

def _html_offset(header, name):
    for line in header.splitlines():
        if line.startswith(f"{name}:"):
            try: return int(line[len(name) + 1:])
            except ValueError: return None
    return None

def _decode_file_paths(data):
    if len(data) < 20:
        raise OSError("The clipboard contains an invalid CF_HDROP block.")
    file_list_offset, _, _, _, is_wide = struct.unpack_from("<IiiII", data)
    if is_wide:
        paths = data[file_list_offset:].decode("utf-16-le", errors = "strict").rstrip("\0")
        return tuple(Path(path) for path in paths.split("\0") if path)
    paths = data[file_list_offset:].decode("mbcs", errors = "replace").rstrip("\0")
    return tuple(Path(path) for path in paths.split("\0") if path)

def _encode_unicode_text(text):
    return text.encode("utf-16-le") + b"\0\0"

def _encode_html(content):
    html_content = (
        f"<html><body><!--StartFragment-->{content}<!--EndFragment--></body></html>"
    ).encode("utf-8")
    header_template = (
        "Version:0.9\r\nStartHTML:{:010d}\r\nEndHTML:{:010d}\r\nStartFragment:{:010d}\r\nEndFragment:{:010d}\r\n"
    )
    header_length = len(header_template.format(0, 0, 0, 0).encode("ascii"))
    fragment_start = html_content.index(b"<!--StartFragment-->") + len(b"<!--StartFragment-->")
    fragment_end = html_content.index(b"<!--EndFragment-->")
    start_fragment = header_length + fragment_start
    end_fragment = header_length + fragment_end
    header = header_template.format(
        header_length, header_length + len(html_content), start_fragment, end_fragment
    ).encode("ascii")
    return header + html_content + b"\0"

def _encode_image(image, format_id):
    if format_id == _DEVICE_INDEPENDENT_BITMAP_V5_FORMAT:
        image = image.convert("RGBA")
        width, height = image.size
        image_header = struct.pack(
            "<IiiHHIIiiII", 124, width, -height, 1, 32, 3, width * height * 4, 0, 0, 0, 0
        )
        color_masks = struct.pack("<IIIII", 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000, 0x73524742)
        color_space_data = bytes(36 + 12 + 16)
        return image_header + color_masks + color_space_data + image.tobytes("raw", "BGRA")
    image_buffer = BytesIO()
    image.save(image_buffer, format = "BMP")
    return image_buffer.getvalue()[14:]

def _decode_image(data):
    if len(data) < 4:
        raise OSError("The clipboard contains an invalid DIB image.")
    header_size = struct.unpack_from("<I", data)[0]
    pixel_offset = header_size
    if header_size == 12:
        bit_count = struct.unpack_from("<H", data, 10)[0]
        if bit_count <= 8: pixel_offset += (1 << bit_count) * 3
    elif header_size >= 40:
        bit_count = struct.unpack_from("<H", data, 14)[0]
        compression = struct.unpack_from("<I", data, 16)[0]
        colors_used = struct.unpack_from("<I", data, 32)[0]
        if header_size == 40 and compression in {3, 6}: pixel_offset += 12 if compression == 3 else 16
        if bit_count <= 8: pixel_offset += (colors_used or (1 << bit_count)) * 4
    else: raise OSError("The clipboard contains an unsupported DIB header.")
    bitmap_header = struct.pack("<2sIHHI", b"BM", 14 + len(data), 0, 0, 14 + pixel_offset)
    try:
        with Image.open(BytesIO(bitmap_header + data)) as image: return image.convert("RGBA")
    except OSError as error: raise OSError("Could not decode the clipboard image.") from error

def _encode_file_paths(paths):
    path_values = [os.fspath(path) for path in paths]
    if not all(isinstance(path, str) for path in path_values):
        raise TypeError("Clipboard file paths must use string path values.")
    path_text = "\0".join(path_values) + "\0\0"
    return struct.pack("<IiiII", 20, 0, 0, 0, 1) + path_text.encode("utf-16-le")

def _require_bytes(content):
    if not isinstance(content, bytes):
        raise TypeError("Custom clipboard formats require bytes.")
    if not content:
        raise ValueError("Clipboard format data must not be empty.")
    return content
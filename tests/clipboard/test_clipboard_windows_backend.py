import advanced_automation_utilities.backend.windows.clipboard._clipboard as clipboard_backend
from pathlib import Path
from PIL import Image
from types import SimpleNamespace
from contextlib import nullcontext
import pytest
import struct

def test_clipboard_backend_reports_one_name_for_duplicate_native_representations(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_formats = [1, 13, 8, 17, 15]
    user32.clipboard_data = {
        format_id: kernel32.store_bytes(b"format data") for format_id in user32.clipboard_formats
    }
    assert clipboard_backend._get_clipboard_formats() == ("plain_text", "image", "file_paths")

def test_clipboard_backend_snapshot_skips_unsupported_and_unreadable_formats(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_formats = [2, 13, 17]
    user32.clipboard_data = {
        2: kernel32.store_bytes(b"unsupported"),
        13: 0,
        17: kernel32.store_bytes(b"image")
    }
    assert clipboard_backend._get_clipboard_snapshot() == (("CF_DIBV5", b"image"),)

def test_clipboard_backend_snapshot_skips_duplicate_format_names(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    duplicate_format_id = user32.RegisterClipboardFormatW("CF_UNICODETEXT")
    user32.clipboard_formats = [13, duplicate_format_id]
    user32.clipboard_data = {
        13: kernel32.store_bytes(b"standard text"),
        duplicate_format_id: kernel32.store_bytes(b"registered text")
    }
    assert clipboard_backend._get_clipboard_snapshot() == (("CF_UNICODETEXT", b"standard text"),)

def test_clipboard_backend_captures_and_restores_supported_formats(fake_windows_apis):
    clipboard_backend._set_clipboard_formats(
        (
            ("plain_text", clipboard_backend._encode_unicode_text("snapshot text")),
            ("application/example", b"\x01\x02")
        )
    )
    snapshot = clipboard_backend._get_clipboard_snapshot()
    clipboard_backend._set_clipboard_content(b"temporary", "application/example")
    clipboard_backend._set_clipboard_formats(snapshot)
    assert clipboard_backend._get_clipboard_content() == "snapshot text"
    assert clipboard_backend._get_clipboard_content("application/example") == b"\x01\x02"
    assert set(clipboard_backend._get_clipboard_formats()) == {"plain_text", "application/example"}

def test_clipboard_backend_returns_none_when_clipboard_is_empty(fake_windows_apis):
    user32, _ = fake_windows_apis
    assert clipboard_backend._get_clipboard_content() is None
    assert clipboard_backend._get_clipboard_formats() == ()
    assert user32.clipboard_open is False

def test_clipboard_backend_reads_and_writes_unicode_clipboard_text(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_data[13] = kernel32.store_text("initial 日本語")
    user32.clipboard_formats.append(13)
    assert clipboard_backend._get_clipboard_content("plain_text") == "initial 日本語"
    assert user32.clipboard_open is False
    clipboard_backend._set_clipboard_content("changed 😀", None)
    assert clipboard_backend._get_clipboard_content("plain_text") == "changed 😀"
    clipboard_backend._set_clipboard_content("", None)
    assert clipboard_backend._get_clipboard_content("plain_text") == ""
    assert user32.clipboard_open is False
    assert len([call for call in user32.calls if call[0] == "create_window"]) == 2
    assert len([call for call in user32.calls if call[0] == "destroy_window"]) == 2

def test_clipboard_backend_retries_opening_a_busy_clipboard(monkeypatch, fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.open_clipboard_results = [False, True]
    user32.clipboard_data[13] = kernel32.store_text("available")
    user32.clipboard_formats.append(13)
    monkeypatch.setattr(clipboard_backend.time, "sleep", lambda duration: None)
    assert clipboard_backend._get_clipboard_content("plain_text") == "available"
    assert [call[0] for call in user32.calls].count("open_clipboard") == 2

def test_clipboard_backend_reads_legacy_text_for_plain_text_format(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_data[1] = kernel32.store_bytes(b"legacy text\0")
    user32.clipboard_formats.append(1)
    assert clipboard_backend._get_clipboard_content("plain_text") == "legacy text"

def test_clipboard_backend_selects_requested_format_fallbacks_and_ignores_missing_data(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    html_id = user32.RegisterClipboardFormatW("HTML Format")
    rich_text_id = user32.RegisterClipboardFormatW("Rich Text Format")
    user32.clipboard_formats = [13, html_id, rich_text_id]
    user32.clipboard_data = {
        13: 0,
        html_id: kernel32.store_bytes(clipboard_backend._encode_html("<b>fragment</b>")),
        rich_text_id: kernel32.store_bytes(b"{\\rtf1 text}\0")
    }
    assert clipboard_backend._get_clipboard_content() == "<b>fragment</b>"
    assert clipboard_backend._get_clipboard_content("plain_text") is None
    assert clipboard_backend._get_clipboard_content("image") is None
    user32.clipboard_data[html_id] = 0
    assert clipboard_backend._get_clipboard_content() == r"{\rtf1 text}"

def test_clipboard_backend_round_trips_file_paths(fake_windows_apis):
    paths = (Path("C:/first.txt"), Path("C:/second.txt"))
    clipboard_backend._set_clipboard_content(paths, None)
    assert clipboard_backend._get_clipboard_content() == paths
    assert clipboard_backend._get_clipboard_content("file_paths") == paths

def test_clipboard_backend_round_trips_pillow_image(fake_windows_apis):
    image = Image.new("RGBA", (2, 1), (12, 34, 56, 78))
    clipboard_backend._set_clipboard_content(image, None)
    result = clipboard_backend._get_clipboard_content()
    assert isinstance(result, Image.Image)
    assert result.size == (2, 1)
    assert result.getpixel((0, 0)) == (12, 34, 56, 78)
    requested_image = clipboard_backend._get_clipboard_content("image")
    assert isinstance(requested_image, Image.Image)
    assert requested_image.getpixel((0, 0)) == (12, 34, 56, 78)

def test_clipboard_backend_reads_legacy_image_format(fake_windows_apis):
    image = Image.new("RGB", (1, 1), (12, 34, 56))
    bitmap_format = clipboard_backend._DEVICE_INDEPENDENT_BITMAP_FORMAT
    clipboard_backend._set_clipboard_formats(
        (("CF_DIB", clipboard_backend._encode_image(image, bitmap_format)),)
    )
    content = clipboard_backend._get_clipboard_content("image")
    assert isinstance(content, Image.Image)
    assert content.getpixel((0, 0)) == (12, 34, 56, 255)

def test_clipboard_backend_round_trips_html_and_rtf(fake_windows_apis):
    user32, _ = fake_windows_apis
    clipboard_backend._set_clipboard_content("<b>こんにちは</b>", "html_text")
    html_id = user32.RegisterClipboardFormatW("HTML Format")
    assert clipboard_backend._get_clipboard_content("html_text") == "<b>こんにちは</b>"
    assert user32.clipboard_data[html_id]
    clipboard_backend._set_clipboard_content(r"{\rtf1 formatted}", "rich_text_format")
    assert clipboard_backend._get_clipboard_content("rich_text_format") == r"{\rtf1 formatted}"

def test_clipboard_backend_reads_custom_format_data(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    format_id = user32.RegisterClipboardFormatW("application/example")
    user32.clipboard_data[format_id] = kernel32.store_bytes(b"\x00\x01custom")
    user32.clipboard_formats.append(format_id)
    assert clipboard_backend._get_clipboard_formats() == ("application/example",)
    assert clipboard_backend._get_clipboard_content("application/example") == b"\x00\x01custom"
    assert clipboard_backend._get_clipboard_content() == b"\x00\x01custom"

def test_clipboard_backend_reads_custom_data_after_native_formats_without_data(fake_windows_apis):
    user32, _ = fake_windows_apis
    custom_id = user32.RegisterClipboardFormatW("application/example")
    another_custom_id = user32.RegisterClipboardFormatW("another/example")
    user32.clipboard_formats = [1, custom_id, another_custom_id]
    user32.clipboard_data = {
        1: 0,
        custom_id: 0,
        another_custom_id: 0
    }
    assert clipboard_backend._get_clipboard_content() is None

def test_clipboard_backend_clipboard_read_error_closes_clipboard(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_data[13] = kernel32.store_text("unreadable")
    user32.clipboard_formats.append(13)
    kernel32.fail_lock = True
    with pytest.raises(OSError, match = "plain_text"): clipboard_backend._get_clipboard_content()
    assert user32.clipboard_open is False

@pytest.mark.parametrize(
    "failure, message",
    [
        ("create_window", "owner window"),
        ("open_clipboard", "open"),
        ("empty_clipboard", "empty"),
        ("allocate", "allocate"),
        ("lock", "lock"),
        ("set_data", "plain_text")
    ]
)
def test_clipboard_backend_write_errors_release_owned_resources(
    monkeypatch, failure, message, fake_windows_apis
):
    user32, kernel32 = fake_windows_apis
    match failure:
        case "create_window": user32.create_window_result = 0
        case "open_clipboard":
            user32.open_clipboard_results = [False]
            monkeypatch.setattr(clipboard_backend, "_CLIPBOARD_OPEN_TIMEOUT", 0)
        case "empty_clipboard": user32.empty_clipboard_result = False
        case "allocate": kernel32.fail_allocation = True
        case "lock": kernel32.fail_lock = True
        case "set_data": user32.set_clipboard_result = False
    with pytest.raises(OSError, match = message): clipboard_backend._set_clipboard_content("text", None)
    assert user32.clipboard_open is False
    assert len([call for call in user32.calls if call[0] == "destroy_window"]) == (
        0 if failure == "create_window" else 1
    )
    if failure in {"lock", "set_data"}: assert len(kernel32.freed_handles) == 1

def test_clipboard_backend_writes_empty_format_data(fake_windows_apis):
    user32, _ = fake_windows_apis
    clipboard_backend._set_clipboard_formats((("application/empty", b""),))
    assert user32.clipboard_data

def test_clipboard_backend_encodes_single_paths_and_rejects_invalid_formats():
    class BytePath:
        def __fspath__(self): return b"invalid"

    image = Image.new("RGB", (1, 1), (12, 34, 56))
    assert clipboard_backend._clipboard_data(Path("document.txt"), None)[0][0] == "file_paths"
    assert clipboard_backend._clipboard_data("text", "plain_text")[0][0] == "plain_text"
    assert clipboard_backend._clipboard_data("text", "CF_UNICODETEXT")[0][0] == "plain_text"
    assert clipboard_backend._clipboard_data(b"<b>html</b>", "html_text")[0][1] == b"<b>html</b>"
    assert clipboard_backend._clipboard_data(r"{\rtf1 text}", "rich_text_format")[0][1].endswith(b"\0")
    assert clipboard_backend._clipboard_data("{\\rtf1 text}\0", "rich_text_format")[0][1].endswith(b"\0")
    assert clipboard_backend._clipboard_data([Path("one.txt")], "CF_HDROP")[0][0] == "file_paths"
    assert clipboard_backend._clipboard_data(image, "image")[0][0] == "image"
    assert clipboard_backend._clipboard_data(image, "CF_DIB")[0][0] == "image"
    assert clipboard_backend._clipboard_data(b"raw", "custom/example") == [("custom/example", b"raw")]
    with pytest.raises(TypeError, match = "plain_text"):
        clipboard_backend._clipboard_data(b"text", "plain_text")
    with pytest.raises(TypeError, match = "Pillow image"):
        clipboard_backend._clipboard_data("image", "image")
    with pytest.raises(TypeError, match = "sequence of paths"):
        clipboard_backend._clipboard_data("file.txt", "file_paths")
    with pytest.raises(TypeError, match = "must use string path values"):
        clipboard_backend._encode_file_paths([BytePath()])
    with pytest.raises(TypeError, match = "require bytes"):
        clipboard_backend._clipboard_data("raw", "custom/example")

def test_clipboard_backend_requires_a_format_for_raw_bytes():
    with pytest.raises(TypeError, match = "specify a format"):
        clipboard_backend._clipboard_data(b"data", None)

def test_clipboard_backend_rejects_empty_custom_data():
    with pytest.raises(ValueError, match = "must not be empty"):
        clipboard_backend._clipboard_data(b"", "application/example")

def test_clipboard_backend_reports_registered_format_names_and_registration_errors(
    monkeypatch, fake_windows_apis
):
    user32, _ = fake_windows_apis
    html_id = user32.RegisterClipboardFormatW("HTML Format")
    rich_text_id = user32.RegisterClipboardFormatW("Rich Text Format")
    monkeypatch.setattr(user32, "RegisterClipboardFormatW", lambda _name: 0)
    assert clipboard_backend._clipboard_format_name(html_id) == "html_text"
    assert clipboard_backend._clipboard_format_name(rich_text_id) == "rich_text_format"
    assert clipboard_backend._clipboard_format_name(0xFFFF) == "CF_65535"
    with pytest.raises(TypeError, match = "must be strings"): clipboard_backend._clipboard_format_id(None)
    with pytest.raises(ValueError, match = "non-empty"): clipboard_backend._clipboard_format_id("")
    with pytest.raises(ValueError, match = "null characters"):
        clipboard_backend._clipboard_format_id("bad\0format")
    with pytest.raises(OSError, match = "register clipboard format"):
        clipboard_backend._clipboard_format_id("unregistered/example")

def test_clipboard_backend_reports_global_memory_read_errors(fake_windows_apis):
    user32, kernel32 = fake_windows_apis
    user32.clipboard_data[0xC000] = 99_999
    with pytest.raises(OSError, match = "determine the size"): clipboard_backend._read_global_data(0xC000)
    user32.clipboard_data[0xC000] = kernel32.store_bytes(b"data")
    kernel32.fail_lock = True
    with pytest.raises(OSError, match = "Could not read"): clipboard_backend._read_global_data(0xC000)

def test_clipboard_backend_decodes_html_offsets_and_ansi_paths():
    malformed_header = "StartFragment:invalid\nEndFragment:5"
    assert clipboard_backend._decode_html(malformed_header.encode()) == malformed_header
    assert clipboard_backend._html_offset("StartFragment:invalid", "StartFragment") is None
    assert clipboard_backend._html_offset("no fragment offset", "StartFragment") is None
    ansi_paths = struct.pack("<IiiII", 20, 0, 0, 0, 0) + b"first.txt\0second.txt\0\0"
    assert clipboard_backend._decode_file_paths(ansi_paths) == (Path("first.txt"), Path("second.txt"))
    with pytest.raises(OSError, match = "invalid CF_HDROP"): clipboard_backend._decode_file_paths(b"short")

@pytest.mark.parametrize("bit_count, palette_size", [(1, 6), (24, 0)])
def test_clipboard_backend_decodes_core_dib_header_offsets(bit_count, palette_size, monkeypatch):
    captured = {}
    image = SimpleNamespace(convert = lambda mode: ("converted", mode))
    monkeypatch.setattr(
        clipboard_backend.Image,
        "open",
        lambda stream: (captured.setdefault("bitmap", stream.getvalue()), nullcontext(image))[1]
    )
    data = struct.pack("<IHHHH", 12, 1, 1, 1, bit_count) + bytes(palette_size + 4)
    assert clipboard_backend._decode_image(data) == ("converted", "RGBA")
    assert struct.unpack_from("<I", captured["bitmap"], 10)[0] == 14 + 12 + palette_size

@pytest.mark.parametrize(
    "compression, bit_count, colors_used, expected_pixel_offset",
    [(3, 8, 0, 40 + 12 + 1_024), (6, 8, 2, 40 + 16 + 8), (0, 24, 0, 40)]
)
def test_clipboard_backend_decodes_info_dib_header_offsets(
    compression, bit_count, colors_used, expected_pixel_offset, monkeypatch
):
    captured = {}
    image = SimpleNamespace(convert = lambda mode: ("converted", mode))
    monkeypatch.setattr(
        clipboard_backend.Image,
        "open",
        lambda stream: (captured.setdefault("bitmap", stream.getvalue()), nullcontext(image))[1]
    )
    data = struct.pack(
        "<IiiHHIIiiII", 40, 1, 1, 1, bit_count, compression, 0, 0, 0, colors_used, 0
    ) + bytes(4)
    assert clipboard_backend._decode_image(data) == ("converted", "RGBA")
    assert struct.unpack_from("<I", captured["bitmap"], 10)[0] == 14 + expected_pixel_offset

def test_clipboard_backend_rejects_invalid_dib_headers_and_image_data(monkeypatch):
    with pytest.raises(OSError, match = "invalid DIB image"): clipboard_backend._decode_image(b"")
    with pytest.raises(OSError, match = "unsupported DIB header"):
        clipboard_backend._decode_image(struct.pack("<I", 16))
    monkeypatch.setattr(
        clipboard_backend.Image, "open", lambda _stream: (_ for _ in ()).throw(OSError("bad image"))
    )
    with pytest.raises(OSError, match = "Could not decode"):
        clipboard_backend._decode_image(struct.pack("<I", 40) + bytes(36))

def test_clipboard_backend_requires_non_empty_bytes():
    with pytest.raises(ValueError, match = "must not be empty"): clipboard_backend._require_bytes(b"")
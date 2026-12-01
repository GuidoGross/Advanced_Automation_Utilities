from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ._screen_capture import _take_screenshot
lazy from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
lazy from winrt.windows.storage.streams import DataWriter
lazy from winrt.windows.media.ocr import OcrEngine
lazy import numpy
lazy import asyncio

def _run_ocr_on_region(region = None, monitor_index = 0):
    screenshot = _take_screenshot(region, monitor_index)
    width = screenshot.width
    height = screenshot.height
    image = numpy.array(screenshot, dtype = numpy.uint8)
    software_bitmap = SoftwareBitmap(
        BitmapPixelFormat.BGRA8, width, height, BitmapAlphaMode.PREMULTIPLIED
    )
    data_writer = DataWriter()
    data_writer.write_bytes(image.tobytes())
    buffer = data_writer.detach_buffer()
    software_bitmap.copy_from_buffer(buffer)
    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        raise SystemError(
            "Windows OCR engine could not be initialized. Please check your language settings."
        )

    async def recognize():
        return await engine.recognize_async(software_bitmap)

    return asyncio.run(recognize())
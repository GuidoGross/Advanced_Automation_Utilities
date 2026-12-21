from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from .._windows_processes import _find_processes
from ....exceptions import AudioSessionNotFoundError
from ctypes import wintypes
from contextlib import contextmanager
import ctypes
import uuid

_COINIT_MULTITHREADED = 0
_INITIALIZED_RESULTS = (0, 1)
_ALL_CLASS_CONTEXTS = 0x17
_OUTPUT_FLOW = 0
_MULTIMEDIA_ROLE = 1
_ACTIVE_STATE = 0x1
_ELEMENT_NOT_FOUND = ctypes.c_long(0x80070490).value
_DEVICE_ENUMERATOR_CLASS_ID = "BCDE0395-E52F-467C-8E3D-C4579291692E"
_DEVICE_ENUMERATOR_INTERFACE_ID = "A95664D2-9614-4F35-A746-DE8DB63617E6"
_ENDPOINT_VOLUME_INTERFACE_ID = "5CDF2C82-841E-4546-9722-0CF74078229A"
_SESSION_MANAGER_INTERFACE_ID = "77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"
_SESSION_CONTROL_INTERFACE_ID = "BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"
_SIMPLE_VOLUME_INTERFACE_ID = "87CE5498-68D6-44E5-9215-6DA47EF883D8"
_QUERY_INTERFACE = (0, (ctypes.c_void_p, ctypes.c_void_p))
_RELEASE = (2, ())
_ENUMERATE_DEVICES = (3, (ctypes.c_int, wintypes.DWORD, ctypes.c_void_p))
_GET_DEFAULT_DEVICE = (4, (ctypes.c_int, ctypes.c_int, ctypes.c_void_p))
_GET_DEVICE_COUNT = (3, (ctypes.c_void_p,))
_GET_DEVICE = (4, (wintypes.UINT, ctypes.c_void_p))
_ACTIVATE = (3, (ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p))
_GET_SESSION_ENUMERATOR = (5, (ctypes.c_void_p,))
_GET_SESSION_COUNT = (3, (ctypes.c_void_p,))
_GET_SESSION = (4, (ctypes.c_int, ctypes.c_void_p))
_GET_PROCESS_ID = (14, (ctypes.c_void_p,))
_SET_ENDPOINT_VOLUME = (7, (ctypes.c_float, ctypes.c_void_p))
_GET_ENDPOINT_VOLUME = (9, (ctypes.c_void_p,))
_SET_ENDPOINT_MUTE = (14, (wintypes.BOOL, ctypes.c_void_p))
_GET_ENDPOINT_MUTE = (15, (ctypes.c_void_p,))
_SET_SESSION_VOLUME = (3, (ctypes.c_float, ctypes.c_void_p))
_GET_SESSION_VOLUME = (4, (ctypes.c_void_p,))
_SET_SESSION_MUTE = (5, (wintypes.BOOL, ctypes.c_void_p))
_GET_SESSION_MUTE = (6, (ctypes.c_void_p,))
_ENDPOINT_VOLUME_METHODS = (
    _SET_ENDPOINT_VOLUME, _GET_ENDPOINT_VOLUME, _SET_ENDPOINT_MUTE, _GET_ENDPOINT_MUTE
)
_SESSION_VOLUME_METHODS = (_SET_SESSION_VOLUME, _GET_SESSION_VOLUME, _SET_SESSION_MUTE, _GET_SESSION_MUTE)

_ole32 = ctypes.WinDLL("ole32", use_last_error = True)

_ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
_ole32.CoInitializeEx.restype = ctypes.c_long
_ole32.CoUninitialize.argtypes = []
_ole32.CoUninitialize.restype = None
_ole32.CoCreateInstance.argtypes = [
    ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p
]
_ole32.CoCreateInstance.restype = ctypes.HRESULT

class _VolumeControl:
    def __init__(self, interface, methods):
        self.interface = interface
        self.set_level_method, self.get_level_method, self.set_mute_method, self.get_mute_method = methods

    def set_level(self, level):
        _call_method(self.interface, self.set_level_method, level, None)

    def get_level(self):
        return _get_value(self.interface, self.get_level_method, ctypes.c_float)

    def set_mute(self, muted):
        _call_method(self.interface, self.set_mute_method, muted, None)

    def is_muted(self):
        return bool(_get_value(self.interface, self.get_mute_method, wintypes.BOOL))

def _set_volume(level, process_name):
    with _com_scope() as interfaces:
        for volume_control in _find_volume_controls(process_name, interfaces):
            volume_control.set_level(level / 100)

def _get_volume(process_name):
    with _com_scope() as interfaces:
        volume_controls = _find_volume_controls(process_name, interfaces)
        return round(max(volume_control.get_level() for volume_control in volume_controls) * 100)

def _set_mute(muted, process_name):
    with _com_scope() as interfaces:
        for volume_control in _find_volume_controls(process_name, interfaces):
            volume_control.set_mute(muted)

def _is_muted(process_name):
    with _com_scope() as interfaces:
        volume_controls = _find_volume_controls(process_name, interfaces)
        return all(volume_control.is_muted() for volume_control in volume_controls)

@contextmanager
def _com_scope():
    initialization_result = _ole32.CoInitializeEx(None, _COINIT_MULTITHREADED)
    interfaces = []
    try: yield interfaces
    finally:
        for interface in reversed(interfaces):
            if interface: _call_method(interface, _RELEASE)
        if initialization_result in _INITIALIZED_RESULTS: _ole32.CoUninitialize()

def _find_volume_controls(process_name, interfaces):
    device_enumerator = _create_device_enumerator(interfaces)
    if process_name is not None:
        return _find_session_volume_controls(device_enumerator, process_name, interfaces)
    endpoint_volume = _activate(
        _get_default_device(device_enumerator, interfaces), _ENDPOINT_VOLUME_INTERFACE_ID, interfaces
    )
    return [_VolumeControl(endpoint_volume, _ENDPOINT_VOLUME_METHODS)]

def _find_session_volume_controls(device_enumerator, process_name, interfaces):
    process_ids = {process.info["pid"] for process in _find_processes(process_name)}
    volume_controls = []
    for device in _get_active_devices(device_enumerator, interfaces):
        for session_control, process_id in _get_sessions(device, interfaces):
            if process_id not in process_ids: continue
            simple_volume = _query_interface(session_control, _SIMPLE_VOLUME_INTERFACE_ID, interfaces)
            volume_controls.append(_VolumeControl(simple_volume, _SESSION_VOLUME_METHODS))
    if not volume_controls:
        raise AudioSessionNotFoundError(
            f"No audio session was found for \"{process_name}\". The process may not be running or may not have played audio since it started."
        )
    return volume_controls

def _create_device_enumerator(interfaces):
    device_enumerator = ctypes.c_void_p()
    interfaces.append(device_enumerator)
    _ole32.CoCreateInstance(
        ctypes.byref(_create_guid(_DEVICE_ENUMERATOR_CLASS_ID)),
        None,
        _ALL_CLASS_CONTEXTS,
        ctypes.byref(_create_guid(_DEVICE_ENUMERATOR_INTERFACE_ID)),
        ctypes.byref(device_enumerator)
    )
    return device_enumerator

def _get_default_device(device_enumerator, interfaces):
    try:
        return _get_interface(
            device_enumerator, _GET_DEFAULT_DEVICE, interfaces, _OUTPUT_FLOW, _MULTIMEDIA_ROLE
        )
    except OSError as error:
        if error.winerror != _ELEMENT_NOT_FOUND:
            raise
        raise RuntimeError("Windows has no active audio output device.") from error

def _get_active_devices(device_enumerator, interfaces):
    device_collection = _get_interface(
        device_enumerator, _ENUMERATE_DEVICES, interfaces, _OUTPUT_FLOW, _ACTIVE_STATE
    )
    device_count = _get_value(device_collection, _GET_DEVICE_COUNT, wintypes.UINT)
    return [
        _get_interface(device_collection, _GET_DEVICE, interfaces, device_index)
        for device_index in range(device_count)
    ]

def _get_sessions(device, interfaces):
    session_manager = _activate(device, _SESSION_MANAGER_INTERFACE_ID, interfaces)
    session_enumerator = _get_interface(session_manager, _GET_SESSION_ENUMERATOR, interfaces)
    sessions = []
    for session_index in range(_get_value(session_enumerator, _GET_SESSION_COUNT, ctypes.c_int)):
        session_control = _get_interface(session_enumerator, _GET_SESSION, interfaces, session_index)
        session_control_2 = _query_interface(session_control, _SESSION_CONTROL_INTERFACE_ID, interfaces)
        process_id = _get_value(session_control_2, _GET_PROCESS_ID, wintypes.DWORD)
        sessions.append((session_control, process_id))
    return sessions

def _activate(device, interface_id, interfaces):
    return _get_interface(
        device, _ACTIVATE, interfaces, ctypes.byref(_create_guid(interface_id)), _ALL_CLASS_CONTEXTS, None
    )

def _query_interface(interface, interface_id, interfaces):
    interface_id_reference = ctypes.byref(_create_guid(interface_id))
    return _get_interface(interface, _QUERY_INTERFACE, interfaces, interface_id_reference)

def _get_interface(interface, method, interfaces, *arguments):
    result = ctypes.c_void_p()
    interfaces.append(result)
    _call_method(interface, method, *arguments, ctypes.byref(result))
    return result

def _get_value(interface, method, value_type):
    value = value_type()
    _call_method(interface, method, ctypes.byref(value))
    return value.value

def _call_method(interface, method, *arguments):
    index, argument_types = method
    method_address = ctypes.cast(interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0][index]
    function = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argument_types)(method_address)
    return function(interface, *arguments)

def _create_guid(text): return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)
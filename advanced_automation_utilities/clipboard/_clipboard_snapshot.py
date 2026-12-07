class _ClipboardSnapshot:
    def __init__(self, data):
        if not isinstance(data, tuple) or not all(isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[0], str) and bool(entry[0]) and isinstance(entry[1], bytes) and bool(entry[1]) for entry in data):
            raise TypeError("Snapshot data must be a tuple of (format_name, bytes) pairs.")
        if len({format_name for format_name, _ in data}) != len(data):
            raise ValueError("Snapshot format names must be unique.")
        self._data = data
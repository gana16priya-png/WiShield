"""Read-only Win32 UART adapter and deterministic scripted serial transport."""

from collections.abc import Iterable
import ctypes as ct
from ctypes import wintypes as wt
import os
import re
from typing import Protocol


class Port(Protocol):
    def read(self, size: int) -> bytes: ...
    def close(self) -> None: ...


class MockSerial:
    def __init__(self, events: Iterable[bytes | OSError]):
        self.events = iter(events)
        self.closed = False
        self.tail = b""

    def read(self, size: int) -> bytes:
        if self.closed:
            raise OSError("closed")
        if not self.tail:
            event = next(self.events)
            if isinstance(event, OSError):
                raise event
            self.tail = event
        data, self.tail = self.tail[:size], self.tail[size:]
        return data

    def close(self) -> None:
        self.closed = True


class _DCB(ct.Structure):
    _fields_ = [
        ("length", wt.DWORD), ("baud", wt.DWORD), ("flags", wt.DWORD),
        ("reserved", wt.WORD), ("xon_limit", wt.WORD), ("xoff_limit", wt.WORD),
        ("bits", ct.c_ubyte), ("parity", ct.c_ubyte), ("stop", ct.c_ubyte),
        ("chars", ct.c_char * 5), ("reserved2", wt.WORD),
    ]


class WindowsSerial:
    """Exclusive synchronous 921600 8N1, no flow control, finite read timeout."""

    def __init__(self, name: str):
        if os.name != "nt" or not re.fullmatch(r"COM[1-9][0-9]*", name.upper()):
            raise ValueError("Windows COM port required")
        api = ct.WinDLL("kernel32", use_last_error=True)
        self.api = api
        api.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ct.c_void_p,
                                    wt.DWORD, wt.DWORD, wt.HANDLE]
        api.CreateFileW.restype = wt.HANDLE
        api.CloseHandle.argtypes = [wt.HANDLE]
        api.GetCommState.argtypes = api.SetCommState.argtypes = [wt.HANDLE, ct.POINTER(_DCB)]
        api.SetCommTimeouts.argtypes = [wt.HANDLE, ct.POINTER(wt.DWORD)]
        api.ReadFile.argtypes = [wt.HANDLE, ct.c_void_p, wt.DWORD,
                                 ct.POINTER(wt.DWORD), ct.c_void_p]
        handle = api.CreateFileW("\\\\.\\" + name.upper(), 0x80000000, 0, None, 3, 0, None)
        if handle == wt.HANDLE(-1).value:
            raise ct.WinError(ct.get_last_error())
        self.handle = handle
        try:
            state = _DCB()
            state.length = ct.sizeof(state)
            self._check(api.GetCommState(handle, ct.byref(state)))
            state.baud, state.flags = 921600, 1  # fBinary, DTR and RTS disabled
            state.bits, state.parity, state.stop = 8, 0, 0
            self._check(api.SetCommState(handle, ct.byref(state)))
            self._check(api.SetCommTimeouts(handle, (wt.DWORD * 5)(5, 0, 100, 0, 0)))
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _check(ok: int) -> None:
        if not ok:
            raise ct.WinError(ct.get_last_error())

    def read(self, size: int) -> bytes:
        buffer = ct.create_string_buffer(size)
        received = wt.DWORD()
        self._check(self.api.ReadFile(self.handle, buffer, size, ct.byref(received), None))
        return buffer.raw[:received.value]

    def close(self) -> None:
        if self.handle is not None:
            self.api.CloseHandle(self.handle)
            self.handle = None

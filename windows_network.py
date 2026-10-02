"""IPv4 ICMP probes using Windows IP Helper, independent of system language."""
import ctypes
import socket
import struct
from ctypes import wintypes


class Options(ctypes.Structure):
    _fields_ = [('ttl', ctypes.c_ubyte), ('tos', ctypes.c_ubyte),
                ('flags', ctypes.c_ubyte), ('size', ctypes.c_ubyte),
                ('data', ctypes.c_void_p)]


class Reply(ctypes.Structure):
    _fields_ = [('address', wintypes.DWORD), ('status', wintypes.DWORD),
                ('rtt', wintypes.DWORD), ('size', wintypes.WORD),
                ('reserved', wintypes.WORD), ('data', ctypes.c_void_p),
                ('options', Options)]


def probe(target, source=None, ttl=128):
    dll = ctypes.WinDLL('iphlpapi', use_last_error=True)
    dll.IcmpCreateFile.restype = wintypes.HANDLE
    dll.IcmpCloseHandle.argtypes = [wintypes.HANDLE]
    dll.IcmpSendEcho2Ex.argtypes = [wintypes.HANDLE, wintypes.HANDLE,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.WORD, ctypes.POINTER(Options),
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD]
    dll.IcmpSendEcho2Ex.restype = wintypes.DWORD
    handle = dll.IcmpCreateFile()
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        payload = ctypes.create_string_buffer(b'NetHawk')
        buffer = ctypes.create_string_buffer(ctypes.sizeof(Reply) + 128)
        options = Options(ttl, 0, 0, 0, None)
        to_int = lambda ip: struct.unpack('<I', socket.inet_aton(ip))[0]
        count = dll.IcmpSendEcho2Ex(handle, None, None, None,
            to_int(source) if source else 0, to_int(target), payload, 7,
            ctypes.byref(options), buffer, len(buffer), 1000)
        if not count:
            return ctypes.get_last_error(), 0.0, None
        reply = Reply.from_buffer(buffer)
        address = socket.inet_ntoa(struct.pack('<I', reply.address))
        return reply.status, float(reply.rtt), address
    finally:
        dll.IcmpCloseHandle(handle)

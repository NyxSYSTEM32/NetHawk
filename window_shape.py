"""Round the native frameless window, including on Windows 10."""
import ctypes
import sys
from ctypes import wintypes


def round_window(hwnd, square=False, previous=None):
    user = ctypes.WinDLL('user32', use_last_error=True)
    gdi = ctypes.WinDLL('gdi32', use_last_error=True)
    user.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user.GetWindowRect.restype = wintypes.BOOL
    user.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.BOOL]
    user.SetWindowRgn.restype = ctypes.c_int
    user.IsZoomed.argtypes = [wintypes.HWND]
    user.IsZoomed.restype = wintypes.BOOL
    user.IsIconic.argtypes = [wintypes.HWND]
    user.IsIconic.restype = wintypes.BOOL
    user.GetDpiForWindow.argtypes = [wintypes.HWND]
    user.GetDpiForWindow.restype = wintypes.UINT
    gdi.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
    gdi.CreateRoundRectRgn.restype = wintypes.HANDLE
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]
    gdi.DeleteObject.restype = wintypes.BOOL
    if user.IsIconic(hwnd):
        return
    square = bool(square or user.IsZoomed(hwnd))
    if sys.getwindowsversion().build >= 22000:
        key = ('system', hwnd, square)
        if key == previous:
            return key
        # DWM rounding requires a rectangular window, not a custom region.
        user.SetWindowRgn(hwnd, None, True)
        dwm = ctypes.WinDLL('dwmapi')
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        preference = ctypes.c_int(1 if square else 2)
        result = dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
        if result < 0:
            raise OSError('System window corner preference unavailable')
        return key
    if square:
        key = ('square', hwnd)
        if key == previous:
            return key
        if not user.SetWindowRgn(hwnd, None, True):
            raise ctypes.WinError(ctypes.get_last_error())
        return key
    rect = wintypes.RECT()
    if not user.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise ctypes.WinError(ctypes.get_last_error())
    width, height = rect.right - rect.left, rect.bottom - rect.top
    if width <= 0 or height <= 0:
        return
    dpi = user.GetDpiForWindow(hwnd) or 96
    key = ('rounded', hwnd, width, height, dpi)
    if key == previous:
        return key
    diameter = max(2, round(16 * dpi / 96))
    # Regions use physical pixels and an exclusive right/bottom boundary.
    region = gdi.CreateRoundRectRgn(0, 0, width + 1, height + 1, diameter, diameter)
    if not region:
        raise ctypes.WinError(ctypes.get_last_error())
    if not user.SetWindowRgn(hwnd, region, True):
        gdi.DeleteObject(region)
        raise ctypes.WinError(ctypes.get_last_error())
    # SetWindowRgn transfers ownership to Windows; do not delete a successful region.
    return key

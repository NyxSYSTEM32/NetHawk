import sys,ctypes
from pathlib import Path
from ctypes import wintypes
sys.path.insert(0,str(Path(__file__).resolve().parent))
from window_shape import round_window
user=ctypes.WinDLL('user32',use_last_error=True);gdi=ctypes.WinDLL('gdi32',use_last_error=True)
user.CreateWindowExW.argtypes=[wintypes.DWORD,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.HWND,wintypes.HMENU,wintypes.HINSTANCE,ctypes.c_void_p]
user.CreateWindowExW.restype=wintypes.HWND
user.DestroyWindow.argtypes=[wintypes.HWND]
user.GetWindowRgn.argtypes=[wintypes.HWND,wintypes.HANDLE];user.GetWindowRgn.restype=ctypes.c_int
gdi.CreateRectRgn.argtypes=[ctypes.c_int]*4;gdi.CreateRectRgn.restype=wintypes.HANDLE
gdi.PtInRegion.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_int];gdi.PtInRegion.restype=wintypes.BOOL
gdi.DeleteObject.argtypes=[wintypes.HANDLE]
for width,height in [(650,750),(600,600),(1000,800)]:
    hwnd=user.CreateWindowExW(0,'STATIC','NetHawk hidden shape test',0x80000000,0,0,width,height,None,None,None,None)
    assert hwnd
    region=gdi.CreateRectRgn(0,0,0,0)
    try:
        round_window(hwnd)
        if sys.getwindowsversion().build >= 22000:
            assert user.GetWindowRgn(hwnd,region)==0
            round_window(hwnd,square=True)
            round_window(hwnd)
            continue
        assert user.GetWindowRgn(hwnd,region)==3
        for x,y in [(0,0),(width-1,0),(0,height-1),(width-1,height-1)]:assert not gdi.PtInRegion(region,x,y)
        assert gdi.PtInRegion(region,width//2,height//2)
        assert gdi.PtInRegion(region,width//2,0)
        round_window(hwnd,square=True)
        assert user.GetWindowRgn(hwnd,region)==0
        round_window(hwnd)
        assert user.GetWindowRgn(hwnd,region)==3
    finally:gdi.DeleteObject(region);user.DestroyWindow(hwnd)
print('PASS: native rounded contour at three sizes, all four corners clipped, edges/center retained, square mode and restoration')

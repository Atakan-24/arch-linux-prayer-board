"""Idle time and monitor power through the X11 screen saver and DPMS extensions."""
import ctypes as C


class Info(C.Structure):
    _fields_ = [("window", C.c_ulong), ("state", C.c_int), ("kind", C.c_int), ("until", C.c_ulong),
                ("idle", C.c_ulong), ("mask", C.c_ulong)]


class Idle:
    def __init__(self):
        x11 = C.CDLL("libX11.so.6")
        x11.XOpenDisplay.argtypes, x11.XOpenDisplay.restype = [C.c_char_p], C.c_void_p
        x11.XDefaultRootWindow.argtypes, x11.XDefaultRootWindow.restype = [C.c_void_p], C.c_ulong
        self.display = x11.XOpenDisplay(None)
        if not self.display:
            raise RuntimeError("X11 is not available")
        self.root = x11.XDefaultRootWindow(self.display)
        self.saver, self.info = C.CDLL("libXss.so.1"), Info()
        self.saver.XScreenSaverQueryInfo.argtypes = [C.c_void_p, C.c_ulong, C.POINTER(Info)]
        self.dpms = C.CDLL("libXext.so.6")
        self.dpms.DPMSInfo.argtypes = [C.c_void_p, C.POINTER(C.c_ushort), C.POINTER(C.c_int)]

    def ms(self):
        """Milliseconds since the last input."""
        return self.info.idle if self.saver.XScreenSaverQueryInfo(self.display, self.root, C.byref(self.info)) else 0

    def monitor_on(self):
        """True, False, or None when the monitor does not say."""
        level, enabled = C.c_ushort(), C.c_int()
        return level.value == 0 if self.dpms.DPMSInfo(self.display, C.byref(level), C.byref(enabled)) else None

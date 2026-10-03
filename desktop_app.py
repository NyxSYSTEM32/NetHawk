import os
import sys
# Windowed executables have no console streams; speedtest-cli expects fileno().
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w', encoding='utf-8')
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w', encoding='utf-8')

import threading
import webview
from werkzeug.serving import make_server
from app import app, init_monitors, resource_path


class WindowControls:
    def __init__(self):
        self._window = None
        self._is_maximized = False
        self._allow_close = False
        self._shape_lock = threading.Lock()
        self._shape_state = None
        self._tray = None
        self._close_generation = 0
        self._lifecycle_lock = threading.RLock()

    def minimize(self):
        self._window.minimize()

    def toggle_maximize(self):
        if self._is_maximized:
            self._window.restore()
        else:
            self._window.maximize()

    def close(self):
        with self._lifecycle_lock:
            if self._allow_close:
                return
            self._close_generation += 1
            if self._tray is not None:
                self._window.hide()
            else:
                self._allow_close = True
                self._window.destroy()

    def _open(self, settings=False):
        with self._lifecycle_lock:
            if self._allow_close:
                return
            self._close_generation += 1
            self._window.show()
            self._window.restore()
            self._window.evaluate_js('restoreFromTray(%s)' % ('true' if settings else 'false'))

    def _exit(self):
        with self._lifecycle_lock:
            if self._allow_close:
                return
            self._allow_close = True
            self._close_generation += 1
            if self._tray is not None:
                self._tray.stop()
                self._tray = None
            self._window.destroy()

    def _start_tray(self):
        if sys.platform != 'win32':
            return
        from tray import Tray
        tray = Tray(self._window, resource_path('assets/nethawk.ico'), self._open,
                    lambda: self._open(settings=True), self._exit)
        try:
            tray.start()
            self._tray = tray
        except Exception:
            # If the tray is unavailable, closing must still terminate the app.
            try:
                tray.stop()
            except Exception:
                pass

    def _on_closing(self):
        if self._allow_close:
            return
        generation = self._close_generation
        def animate():
            try:
                self._window.evaluate_js('requestWindowClose()')
            except Exception:
                self.close()
        threading.Thread(target=animate, daemon=True).start()
        def finish_if_pending():
            with self._lifecycle_lock:
                if self._close_generation == generation:
                    self.close()
        fallback = threading.Timer(1.0, finish_if_pending)
        fallback.daemon = True
        fallback.start()
        return False

    def _on_maximized(self):
        self._is_maximized = True
        self._round_corners()

    def _on_restored(self):
        self._is_maximized = False
        self._round_corners()

    def _round_corners(self, *args):
        if sys.platform != 'win32' or self._window.native is None:
            return
        from window_shape import round_window
        with self._shape_lock:
            try:
                hwnd = self._window.native.Handle.ToInt64()
                self._shape_state = round_window(hwnd, square=self._is_maximized, previous=self._shape_state)
            except (OSError, AttributeError):
                pass  # A closing/disposed window must not interrupt the app.


def main():
    # WebView2 otherwise silently cancels Content-Disposition downloads.
    webview.settings['ALLOW_DOWNLOADS'] = True
    server = make_server('127.0.0.1', 0, app, threaded=True)
    init_monitors()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    controls = WindowControls()
    window = webview.create_window(
        title='NetHawk Monitoring',
        url=f'http://127.0.0.1:{server.server_port}',
        width=650, height=750, min_size=(600, 600),
        frameless=True, easy_drag=False, js_api=controls,
        shadow=sys.platform != 'win32' or sys.getwindowsversion().build >= 22000,
        background_color='#080c14',
    )
    controls._window = window
    window.events.closing += controls._on_closing
    window.events.maximized += controls._on_maximized
    window.events.restored += controls._on_restored
    window.events.shown += controls._round_corners
    window.events.resized += controls._round_corners
    try:
        webview.start(controls._start_tray, icon=resource_path('assets/nethawk.ico'))
    finally:
        if controls._tray is not None:
            controls._tray.stop()
        server.shutdown()


if __name__ == '__main__':
    main()

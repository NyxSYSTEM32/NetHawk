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
from app import app, init_monitors


class WindowControls:
    def __init__(self):
        self._window = None
        self._is_maximized = False
        self._allow_close = False
        self._shape_lock = threading.Lock()
        self._shape_state = None

    def minimize(self):
        self._window.minimize()

    def toggle_maximize(self):
        if self._is_maximized:
            self._window.restore()
        else:
            self._window.maximize()

    def close(self):
        if self._allow_close:
            return
        self._allow_close = True
        self._window.destroy()

    def _on_closing(self):
        if self._allow_close:
            return
        def animate():
            try:
                self._window.evaluate_js('requestWindowClose()')
            except Exception:
                self.close()
        threading.Thread(target=animate, daemon=True).start()
        fallback = threading.Timer(1.0, self.close)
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
        webview.start()
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()

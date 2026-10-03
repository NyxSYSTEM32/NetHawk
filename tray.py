"""Windows notification-area icon, owned by the webview UI thread."""
import threading

class Tray:
    def __init__(self, window, icon_path, open_window, open_settings, exit_app):
        self._window = window
        self._path = icon_path
        self._callbacks = (open_window, open_settings, exit_app)
        self._icon = None
        self._image = None
        self._menu = None
        self._handlers = []

    def _invoke(self, callback):
        from System import Action
        native = self._window.native
        if native.InvokeRequired:
            native.Invoke(Action(callback))
        else:
            callback()

    def start(self):
        def create():
            from System.Drawing import Icon
            from System.Windows.Forms import NotifyIcon, ContextMenuStrip, ToolStripMenuItem
            self._image = Icon(self._path)
            self._menu = ContextMenuStrip()
            for label, callback in zip(('Open NetHawk', 'Settings', 'Exit NetHawk'), self._callbacks):
                item = ToolStripMenuItem(label)
                def handler(sender, event, action=callback):
                    # Webview calls marshal back to the UI thread; keep it free.
                    threading.Thread(target=action, daemon=True).start()
                self._handlers.append(handler)
                item.Click += handler
                self._menu.Items.Add(item)
            self._icon = NotifyIcon()
            self._icon.Icon = self._image
            self._icon.Text = 'NetHawk · monitoring continues in the tray'
            self._icon.ContextMenuStrip = self._menu
            def double_click(sender, event):
                threading.Thread(target=self._callbacks[0], daemon=True).start()
            self._handlers.append(double_click)
            self._icon.DoubleClick += double_click
            self._icon.Visible = True
        self._invoke(create)

    def stop(self):
        def dispose():
            if self._icon is not None:
                self._icon.Visible = False
                self._icon.Dispose()
                self._icon = None
            if self._menu is not None:
                self._menu.Dispose()
                self._menu = None
            if self._image is not None:
                self._image.Dispose()
                self._image = None
        self._invoke(dispose)

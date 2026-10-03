"""Exercise native tray resources and the close/restore/exit lifecycle."""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clr
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
from System.Windows.Forms import Form
from tray import Tray
from desktop_app import WindowControls

form=Form()
handle=form.Handle
window=MagicMock(native=form)
tray=Tray(window,str(Path(__file__).resolve().parent/'assets/nethawk.ico'),lambda:None,lambda:None,lambda:None)
tray.start()
assert tray._icon.Visible and tray._icon.Icon.Handle.ToInt64()!=0
assert tray._menu.Items.Count==3
tray.stop()
assert tray._icon is None and tray._image is None and tray._menu is None
form.Dispose()

controls=WindowControls();controls._window=MagicMock();controls._tray=MagicMock()
controls.close()
controls._window.hide.assert_called_once()
controls._window.destroy.assert_not_called()
assert not controls._allow_close
controls._open(settings=True)
controls._window.show.assert_called_once()
controls._window.restore.assert_called_once()
controls._window.evaluate_js.assert_called_with('restoreFromTray(true)')
controls._exit()
controls._window.destroy.assert_called_once()
assert controls._allow_close and controls._tray is None
controls._exit()
controls._window.destroy.assert_called_once()
fallback=WindowControls();fallback._window=MagicMock();fallback.close()
fallback._window.destroy.assert_called_once()
with patch('desktop_app.threading.Timer') as timer, patch('desktop_app.threading.Thread'):
    reopened=WindowControls();reopened._window=MagicMock();reopened._tray=MagicMock()
    assert reopened._on_closing() is False
    pending=timer.call_args.args[1]
    reopened._open()
    pending()
    reopened._window.hide.assert_not_called()
print('PASS: native NotifyIcon/menu/icon disposal, close to tray, restore/settings, exit, fallback and stale close timer')

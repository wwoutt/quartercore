# Starts Quartercore
# Author: wwoutt (2026-11-10), written by Claude (Anthropic)
# License: GPL-3.0 or later
# Modified by wwoutt, 2026-11-11: own HTML widgets (customwidgets/)
# Modified by wwoutt, 2026-12-23: image://appicon for the app launcher widget
# Modified by wwoutt, 2026-12-24: image://snapshot for the camera and doorbell widgets
# Modified by wwoutt, 2026-12-27: updates of Quartercore and the store widgets (updates.py)
# Modified by wwoutt, 2026-12-27: the kiosk on any screen, values without OpenLinkHub, warnings
#
# Usage: python3 -m quartercore [--url http://127.0.0.1:27003] [--minimized]
#        [--screenshot file.png [--page serial|settings|profiles[:name]|lighting[:effect]]]   (grab the window and exit, for tests)

import argparse
import getpass
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from . import __version__, i18n, style, webviews
from .alerts import Alerts
from .backend import Backend
from .customwidgets.manager import CustomWidgets
from .edge import Edge
from .edgeeditor import EdgeEditor
from .headset import Headset
from .controller import Controller
from .cooler import Cooler
from .lightdevice import LightDevice
from .mouse import Mouse
from .homeassistant import HomeAssistant
from .edgelayout import CELL
from .keyboard import Keyboard
from .kiosk import WINDOW, Kiosk
from .homelabwidgets import make_snapshot_provider
from .launchwidgets import make_icon_provider
from .lighting import Lighting
from .localsystem import LocalSystem
from .profiles import Profiles
from .settings import Settings
from .tray import Tray
from .updates import Updates, restart

HERE = Path(__file__).resolve().parent
INSTANCE = "quartercore-" + getpass.getuser()


def create_window(engine, context, path, keep):
    """Makes a window from a QML file. The component goes into keep: when it is
    deleted, Qt deletes the window too (the XENEON EDGE kiosk closed after a second)."""
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(path)))
    window = component.create(context)
    if window is None:
        print(component.errorString(), file=sys.stderr)
        return None
    keep.append(component)
    return window


def already_running():
    """Asks a running Quartercore to show its window; True when there is one."""
    socket = QLocalSocket()
    socket.connectToServer(INSTANCE)
    if not socket.waitForConnected(300):
        return False
    socket.write(b"show\n")
    socket.waitForBytesWritten(300)
    socket.disconnectFromServer()
    return True


def main():
    parser = argparse.ArgumentParser(prog="quartercore")
    parser.add_argument("--url", help="OpenLinkHub address, overrides the setting")
    parser.add_argument("--minimized", action="store_true", help="start with only the tray icon")
    parser.add_argument("--screenshot", help=argparse.SUPPRESS)
    parser.add_argument("--page", default="", help=argparse.SUPPRESS)
    args = parser.parse_args()

    # The KDE style when it is installed (Plasma), otherwise Fusion
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle(style.pick(style.import_folders()))
        QQuickStyle.setFallbackStyle("Fusion")

    # Own HTML widgets show in web views; QtWebEngine must start before the application
    web_views = webviews.initialize()

    app = QApplication(sys.argv)
    app.setApplicationName("Quartercore")
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("quartercore")
    icon = str(HERE / "icon.svg")
    app.setWindowIcon(QIcon(icon))

    if not args.screenshot and already_running():
        return 0

    settings = Settings()
    translator = i18n.JsonTranslator(app)
    translator.set_language(i18n.resolve(settings.language))
    app.installTranslator(translator)

    backend = Backend(args.url or os.environ.get("OLH_URL") or settings.serverUrl)
    tray_available = QSystemTrayIcon.isSystemTrayAvailable() and not args.screenshot

    engine = QQmlApplicationEngine()
    webviews.prepare(engine, web_views)
    engine.addImageProvider("appicon", make_icon_provider())
    engine.addImageProvider("snapshot", make_snapshot_provider())
    context = engine.rootContext()
    context.setContextProperty("backend", backend)
    context.setContextProperty("settings", settings)
    profiles = Profiles(backend)
    context.setContextProperty("profiles", profiles)
    lighting = Lighting(backend)
    context.setContextProperty("lighting", lighting)
    keyboard = Keyboard(backend)
    context.setContextProperty("keyboard", keyboard)
    headset = Headset(backend)
    context.setContextProperty("headset", headset)
    mouse_device = Mouse(backend)
    context.setContextProperty("mouseDevice", mouse_device)
    controller_device = Controller(backend)
    context.setContextProperty("controllerDevice", controller_device)
    cooler_device = Cooler(backend)
    context.setContextProperty("coolerDevice", cooler_device)
    light_device = LightDevice(backend)
    context.setContextProperty("lightDevice", light_device)
    home_assistant = HomeAssistant(settings, app)
    context.setContextProperty("homeAssistant", home_assistant)
    edge = Edge(backend, home_assistant=home_assistant)
    context.setContextProperty("edge", edge)
    custom_widgets = CustomWidgets(app, web_views=web_views)
    context.setContextProperty("customWidgets", custom_widgets)
    edge_editor = EdgeEditor(backend, edge, custom_widgets=custom_widgets)
    context.setContextProperty("edgeEditor", edge_editor)
    kiosk = Kiosk(settings, edge, app, parent=app)
    context.setContextProperty("kiosk", kiosk)
    # Overview, tray and warnings without OpenLinkHub
    windows = []
    local = LocalSystem(app, visible=lambda: not backend.connected and any(w.isVisible() for w in windows),
                        wanted=lambda: settings.alerts or not backend.connected)
    backend.set_local(local)
    alerts = Alerts(settings, backend, local, parent=app)  # noqa: F841 (runs by itself)
    updates = Updates(custom_widgets, settings, unsaved=lambda: edge_editor.dirty, parent=app)
    context.setContextProperty("appUpdates", updates)
    context.setContextProperty("appVersion", __version__)
    context.setContextProperty("languages", [{"code": "system", "name": ""}]
                               + [{"code": k, "name": v} for k, v in i18n.LANGUAGES.items()])
    context.setContextProperty("trayAvailable", tray_available)
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    window = engine.rootObjects()[0]
    windows.append(window)

    def show_window(toggle=False):
        if toggle and window.isVisible():
            window.hide()
            return
        window.show()
        window.raise_()
        window.requestActivate()

    def restart_app():
        restart(minimized=not window.isVisible())
        app.quit()

    updates.restartNeeded.connect(restart_app)
    updates.reviewNeeded.connect(lambda: (window.setProperty("section", "edge"), show_window()))
    if not args.screenshot:
        updates.start()

    def apply_language():
        code = i18n.resolve(settings.language)
        texts = i18n.load(code)
        if translator.texts != texts:
            translator.texts = texts
            engine.retranslate()

    settings.changed.connect(apply_language)

    # Keep running in the tray when the window is closed (see onClosing in Main.qml)
    app.setQuitOnLastWindowClosed(not tray_available)
    if tray_available:
        def open_edge_editor():
            window.setProperty("section", "edge")
            show_window()
        tray = Tray(backend, icon, show_window, app.quit, app, settings, open_edge_editor)
        tray.show()

    # A second start shows this window instead of opening another one
    server = QLocalServer(app)
    if not args.screenshot:
        QLocalServer.removeServer(INSTANCE)
        server.listen(INSTANCE)
        server.newConnection.connect(lambda: (server.nextPendingConnection().close(), show_window()))

    # The native kiosk, made when it is first turned on
    edge_window = []
    edge_component = []
    placed = []         # where the kiosk is now, so other settings don't move it again

    def update_edge():
        screen = kiosk.screen()
        edge.set_screen_name(screen.name() if screen else "")
        wanted = settings.edgeKiosk and (screen is not None or kiosk.windowed) and not args.screenshot
        if wanted and not edge_window:
            created = create_window(engine, context, HERE / "qml" / "EdgeWindow.qml", edge_component)
            if created is None:
                return
            edge_window.append(created)
        if not edge_window:
            return
        win = edge_window[0]
        if not wanted:
            win.hide()
            return
        place = WINDOW if screen is None else screen.name()
        if win.isVisible() and placed == [place]:
            return
        if win.isVisible():
            win.hide()
        placed[:] = [place]
        if screen is None:
            win.setFlags(Qt.WindowType.Window)
            win.setMinimumSize(QSize(320, 180))
            win.resize(1280, max(180, round(1280 * edge.rows * CELL[1] / (edge.columns * CELL[0]))))
            win.showNormal()
        else:
            win.setFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
            win.setScreen(screen)
            win.setGeometry(screen.geometry())
            win.showFullScreen()

    settings.changed.connect(update_edge)
    app.screenAdded.connect(lambda _s: update_edge())
    app.screenRemoved.connect(lambda _s: update_edge())
    update_edge()

    backend.start()
    local.start()
    if not (args.minimized and tray_available):
        show_window()

    if args.screenshot:
        # profiles:<name> opens that profile
        section, _, profile = args.page.partition(":")
        if section in ("settings", "profiles", "lighting", "edge"):
            QTimer.singleShot(1500, lambda: window.setProperty("section", section))
            if profile and section == "profiles":
                QTimer.singleShot(3000, lambda: profiles.select(profile))
            elif profile and section == "lighting":
                QTimer.singleShot(3000, lambda: lighting.selectEffect(profile))
            elif profile == "store" and section == "edge":
                # edge:store opens the widget store
                QTimer.singleShot(3000, lambda: window.findChild(QObject, "widgetStore").open())
            elif profile.startswith("custom:") and section == "edge":
                # edge:custom:<folder> selects that own widget in the editor
                QTimer.singleShot(3000, lambda: edge_editor.select(profile))
            elif profile and section == "edge":
                # edge:<widget id> selects that widget in the editor
                QTimer.singleShot(3000, lambda: edge_editor.select("widget:" + profile))
        elif args.page == "kiosk":
            # Renders the kiosk at 2560 x 720, also without a XENEON EDGE screen
            created = create_window(engine, context, HERE / "qml" / "EdgeWindow.qml", edge_component)
            if created is None:
                return 1
            edge_window.append(created)
            edge_window[0].show()
            window = edge_window[0]
        elif args.page:
            # <serial>:<tab>[:<key id>] opens a keyboard tab, e.g. KB1:keys:10
            serial, _, rest = args.page.partition(":")
            tab, _, key_id = rest.partition(":")
            QTimer.singleShot(1500, lambda: backend.selectDevice(serial))
            if tab:
                QTimer.singleShot(3000, lambda: keyboard.tabRequested.emit(tab, int(key_id or -1)))

        def grab():
            window.grabWindow().save(args.screenshot)
            app.quit()
        QTimer.singleShot(5000, grab)

    code = app.exec()
    # Delete the QML first, so its bindings don't read a deleted backend
    del engine
    return code


if __name__ == "__main__":
    sys.exit(main())

import sys
import signal
import argparse
import os
import socket
from pathlib import Path


def _ipc_socket_path() -> str:
    # Keep it in the same folder as history.json so it’s predictable.
    data_dir = Path.home() / ".clipboard-manager"
    data_dir.mkdir(exist_ok=True)
    return str(data_dir / "ipc.sock")


def _try_send_ipc(message: str, timeout_s: float = 0.03) -> bool:
    """
    Fast client path used by hotkeys:
    - No Qt imports
    - Best-effort connect with tiny timeout
    """
    path = _ipc_socket_path()
    try:
        client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        client.settimeout(timeout_s)
        client.connect(path)
        client.sendall(message.encode("utf-8", errors="ignore"))
        client.close()
        return True
    except Exception:
        return False


def main():
    parser = argparse.ArgumentParser(prog="clipboard-manager", add_help=True)
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show the window near the cursor (default when invoked from hotkey).",
    )
    parser.add_argument(
        "--toggle",
        action="store_true",
        help="Toggle show/hide of the window near the cursor.",
    )
    parser.add_argument(
        "--background",
        action="store_true",
        help="Start in background (do not show the window).",
    )
    args, _unknown = parser.parse_known_args()
    if args.background:
        requested_action = "BACKGROUND"
    elif args.toggle:
        requested_action = "TOGGLE"
    elif args.show:
        requested_action = "SHOW"
    else:
        # Default for launching from menu/terminal is to show.
        requested_action = "SHOW"

    # ---- Single-instance fast path (no Qt import) ----
    # If a previous instance is already running (common when bound to a hotkey),
    # tell it to show/toggle and exit immediately instead of spawning a full Qt app.
    if _try_send_ipc(requested_action):
        return

    # Heavy imports only for the real (first) instance.
    from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
    from PySide6.QtGui import QIcon, QAction
    from PySide6.QtCore import Qt, QSocketNotifier

    from clipboard_manager.storage import Storage
    from clipboard_manager.clipboard_monitor import ClipboardMonitor
    from clipboard_manager.app import ClipboardManagerWindow, Icon

    # Enable HiDPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Clipboard Manager")
    app.setApplicationDisplayName("Clipboard Manager")

    # Handle SIGINT gracefully
    signal.signal(signal.SIGINT, lambda *args: app.quit())

    storage = Storage()
    monitor = ClipboardMonitor()
    window = ClipboardManagerWindow(storage, monitor)

    # ---- IPC server (Unix domain socket) ----
    ipc_path = _ipc_socket_path()
    try:
        if os.path.exists(ipc_path):
            os.unlink(ipc_path)
    except Exception:
        pass

    server_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server_sock.bind(ipc_path)
    server_sock.listen(20)
    server_sock.setblocking(False)

    def _close_ipc():
        try:
            server_sock.close()
        except Exception:
            pass
        try:
            if os.path.exists(ipc_path):
                os.unlink(ipc_path)
        except Exception:
            pass

    app.aboutToQuit.connect(_close_ipc)

    def _handle_ipc():
        while True:
            try:
                conn, _addr = server_sock.accept()
            except BlockingIOError:
                break
            except Exception:
                break
            try:
                conn.settimeout(0.02)
                data = conn.recv(64) or b""
                msg = data.decode("utf-8", errors="ignore").strip().upper()
                if msg.startswith("TOGGLE"):
                    if window.isVisible():
                        window.hide()
                    else:
                        window.show_near_cursor()
                elif msg.startswith("SHOW"):
                    window.show_near_cursor()
                elif msg.startswith("BACKGROUND"):
                    pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    notifier = QSocketNotifier(server_sock.fileno(), QSocketNotifier.Read, app)
    notifier.activated.connect(lambda _fd: _handle_ipc())

    # System tray
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = QSystemTrayIcon(app)
        # Use a simple built-in icon fallback; ideally we'd ship an icon
        tray.setIcon(QIcon(Icon.pixmap("clipboard", 22, "#0a84ff")))
        tray.setToolTip("Clipboard Manager")

        menu = QMenu()
        show_action = QAction("Show Manager", menu)
        show_action.triggered.connect(window.show_near_cursor)
        menu.addAction(show_action)

        menu.addSeparator()

        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(app.quit)
        menu.addAction(quit_action)

        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: window.show_near_cursor() if reason == QSystemTrayIcon.Trigger else None)
        tray.show()
    else:
        tray = None
        window.show()

    # If started from a hotkey/menu, show immediately unless requested background.
    if requested_action in ("SHOW", "TOGGLE"):
        window.show_near_cursor()

    # Poll signal handler so SIGINT works when using Qt event loop
    from PySide6.QtCore import QTimer
    _poll_timer = QTimer()
    _poll_timer.timeout.connect(lambda: None)
    _poll_timer.start(500)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

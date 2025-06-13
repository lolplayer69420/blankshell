"""Notification daemon."""

import sys
sys.path.append("..")

from .. import app
from ..common import notification_popup
from pathlib import Path
import subprocess
from os import environ

INSTANCE_NAME = "notification-daemon"
THEMES_FOLDER = Path(__file__).parent.parent.resolve() / "common" / \
                "notification-popup" / "themes"
DEFAULT_THEME = environ["DEFAULT_THEME"]

from gi.repository import (
    AstalNotifd as Notifd,
    AstalIO,
    Astal,
    Gtk,
    Gio
)


class Daemon(Astal.Application):
    """Main Daemon class."""
    def __init__(self, instance_name: str) -> None:
        super().__init__(instance_name=INSTANCE_NAME)
        self._hide_popup = False
        self._notifd_singleton = Notifd.Notifd.get_default()
        self._popups = [notification_popup.Popup(monitor)
                        for monitor in self.get_monitors()]
        self._notifd_singleton.connect("notified", self._show_window)
        self._notification_list = self._notifd_singleton.get_notifications()
        self._notification_list.sort(
            key=lambda notification: notification.get_id()
        )

    def do_astal_application_request(self, msg: str,
                                     connection: Gio.SocketConnection) -> None:
        split_msg = msg.split(sep=":")

        match split_msg[0]:
            case "hide-popup":
                self._hide_popup = True

                for popup in self._popups:
                    popup._hide_window()

                AstalIO.write_sock(connection, "ok")
            case "show-popup":
                self._hide_popup = False
                AstalIO.write_sock(connection, "ok")
            case "switch-theme":
                if len(split_msg) != 2 or not len(split_msg[1]):
                    AstalIO.write_sock(
                        f"usage: astal -i {INSTANCE_NAME} switch-theme:[theme]"
                    )
                    return None

                theme_path = str(THEMES_FOLDER / split_msg[1] / "style.scss")
                self.apply_scss(theme_path, True)
            case _:
                AstalIO.write_sock(connection, f"invalid option: {msg}")

    def do_activate(self) -> None:
        self.hold()
        self.apply_scss(THEMES_FOLDER / DEFAULT_THEME / "style.scss")

    def _show_window(self, _, id: int, replaced: bool) -> None:
        self._notification_list = self._notifd_singleton.get_notifications()
        self._notification_list.sort(
            key=lambda notification: notification.get_id()
        )

        if self._notifd_singleton.get_dont_disturb() or self._hide_popup:
            return None

        notification = self._notifd_singleton.get_notification(id)
        
        for popup in self._popups:
            popup.show_popup(notification)

    def apply_scss(self, path: str) -> str:
        try:
            css_path = f"/tmp/{INSTANCE_NAME}-style.css"
            subprocess.check_call(["sass", path, css_path])
            self.apply_css(css_path, True)
        except subprocess.CalledProcessError:
            print("Failed to compile SCSS file")
            exit(1)


def main() -> None:
    """Widget entry point."""
    daemon_app = Daemon(INSTANCE_NAME)

    try:
        daemon_app.acquire_socket()
        daemon_app.run(None)
    except Exception as e:
        print(AstalIO.send_message(INSTANCE_NAME, "".join(sys.argv[1:])))


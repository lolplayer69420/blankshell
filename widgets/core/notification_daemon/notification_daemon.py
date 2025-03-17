"""Notification daemon."""

import sys
sys.path.append("..")

from .. import app
from pathlib import Path

INSTANCE_NAME = "notification-daemon"

from gi.repository import (
    AstalNotifd as Notifd,
    AstalIO,
    Astal,
    Gtk,
    Gio
)

from . import popup


def search_notification(notification_id: int,
                        array: list[Notifd.Notification]) -> Notifd.Notification:
    """Search for a notification in a list of notifications sorted by their ids.

    :param id: int - The notification id.
    :param array: list[Notifd.Notification] - The notification list.
    :return: Notifd.Notification - The notification object with the 
    corresponding id, or None if no notification has such id.
    """
    high = len(array) - 1
    low = 0

    while low <= high:
        print(low, high)
        mid = (low + high) // 2
        current_id = array[mid].get_id()

        if current_id == notification_id:
            return array[mid]
        elif current_id < notification_id:
            low = mid + 1
        elif current_id > notification_id:
            high = mid - 1

    return None

class Daemon(Astal.Application):
    """Main Daemon class."""
    def __init__(self, instance_name: str) -> None:
        super().__init__(instance_name=INSTANCE_NAME)
        self._hide_popup = False
        self._notifd_singleton = Notifd.Notifd.get_default()
        self._popups = [popup.Popup(monitor) for monitor in self.get_monitors()]
        self._notifd_singleton.connect("notified", self._show_window)
        self._notification_list = self._notifd_singleton.get_notifications()
        self._notification_list.sort(
            key=lambda notification: notification.get_id()
        )

    def do_astal_application_request(self, msg: str,
                                     connection: Gio.SocketConnection) -> None:
        match msg:
            case "hide-popup":
                self._hide_popup = True

                for popup in self._popups:
                    popup._hide_window()

                AstalIO.write_sock(connection, "ok")
            case "show-popup":
                self._hide_popup = False
                AstalIO.write_sock(connection, "ok")
            case "switch-theme":
                AstalIO.write_sock(connection, "not implemented")
            case _:
                AstalIO.write_sock(connecttion, f"invalid option: {msg}")

    def do_activate(self) -> None:
        self.hold()
        self.apply_css(str(Path(__file__).parent.parent.resolve() / "common"
                           / "popup.css"),
                       True)

    def _show_window(self, _, id: int, replaced: bool) -> None:
        self._notification_list = self._notifd_singleton.get_notifications()
        self._notification_list.sort(
            key=lambda notification: notification.get_id()
        )

        if self._notifd_singleton.get_dont_disturb():
            return None

        notification = self._notifd_singleton.get_notification(id)
        
        if not self._hide_popup:
            for popup in self._popups:
                popup.show_popup(notification)


def main() -> None:
    """Widget entry point."""
    daemon_app = Daemon(INSTANCE_NAME)

    try:
        daemon_app.acquire_socket()
        daemon_app.run(None)
    except Exception as e:
        print(AstalIO.send_message(INSTANCE_NAME, "".join(sys.argv[1:])))


"""Notifications widget."""

import sys
sys.path.append("..")

from gi.repository import (
    AstalNotifd as Notifd,
    GObject,
    Astal,
    Gtk
)

from ..notification_daemon import popup


class NotificationList(Gtk.Grid):
    """Notification list widget."""
    def __init__(self) -> None:
        """Notification list widget."""
        super().__init__()

        Astal.widget_set_class_names(self, ["notification-list"])

        self._last_row = 0
        self._notifd_singleton = Notifd.Notifd.get_default()
        notification_list = self._notifd_singleton.get_notifications()
        self._notification_popup_list = []

        title = Gtk.Label("Notifications", halign=Gtk.Align.START)
        dnd_switch = Gtk.Switch(halign=Gtk.Align.END)
        dnd_switch.set_state(self._notifd_singleton.get_dont_disturb())
        dnd_switch.connect(
            "state-set",
            lambda *_: self._notifd_singleton.set_dont_disturb(
                dnd_switch.get_active()
            )
        )

        clear_button = Gtk.Button(label="Clear All",
                                  halign=Gtk.Align.END)

        clear_button.connect(
            "clicked",
            lambda *_: list(map(lambda n: n.dismiss_notification(),
                            self._notification_popup_list))
        )

        Astal.widget_set_class_names(title, ["title"])
        Astal.widget_set_class_names(dnd_switch, ["dnd-switch"])
        Astal.widget_set_class_names(clear_button, ["clear-all-button"])

        self.attach(title, 0, 0, 6, 1)
        self.attach_next_to(clear_button, title, Gtk.PositionType.RIGHT,
                            2, 1)
        self.attach_next_to(dnd_switch, clear_button, Gtk.PositionType.RIGHT,
                            2, 1)

        scrolled_window = Gtk.ScrolledWindow(hexpand=True)
        scrolled_window.set_min_content_height(90)

        Astal.widget_set_class_names(scrolled_window, ["list"])

        self._notifications_grid = Gtk.Box(spacing=4,
                                           orientation=Gtk.Orientation.VERTICAL)

        for notification in notification_list:
            self._refresh_notification_list(None, notification.get_id(), False)

        scrolled_window.add(self._notifications_grid)
        self._notifd_singleton.connect("notified", self._refresh_notification_list)
        self.attach_next_to(scrolled_window, title, Gtk.PositionType.BOTTOM,
                            10, 1)

    def _refresh_notification_list(self, _, id: int, replaced: bool) -> None:
        """Refresh the notification list."""
        # TODO: Encontrar una forma de arreglar esto
        notification = self._notifd_singleton.get_notification(id)
        notification_contents = popup.PopupLayout(notification, False)

        self._notifications_grid.pack_start(notification_contents, False, False,
                                            0)

        self._notification_popup_list.append(notification_contents)


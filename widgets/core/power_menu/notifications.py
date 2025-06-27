"""Notifications widget."""

import sys
sys.path.append("..")

from gi.repository import (
AstalNotifd as Notifd,
    GObject,
    Astal,
    Gtk
)

from ..common import notification_popup

class NotificationList(Gtk.Grid):
    """Notification list widget class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Notification list widget constructor."""
        super().__init__()

        Astal.widget_set_class_names(self, ["notification-list"])

        self._notifd_singleton = Notifd.Notifd.get_default()
        self._notifd_singleton.connect("resolved", self._resolved_handler)
        self._notifd_singleton.connect("notified", self._refresh_notification_list)
        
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

        header_box = Gtk.Box(spacing=350, halign=Gtk.Align.START)
        header_box.pack_start(title, False, False, 0)
        
        control_buttons = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        control_buttons.pack_start(clear_button, False, False, 0)
        control_buttons.pack_start(dnd_switch, False, False, 0)

        header_box.pack_start(control_buttons, False, False, 0)
        
        Astal.widget_set_class_names(title, ["title"])
        Astal.widget_set_class_names(dnd_switch, ["dnd-switch"])
        Astal.widget_set_class_names(header_box, ["notification-list-header"])

        self.attach(header_box, 0, 0, 1, 1)

        scrolled_window = Gtk.ScrolledWindow(hexpand=True)
        scrolled_window.set_min_content_height(90)

        Astal.widget_set_class_names(scrolled_window,
                                     ["notification-list-contents"])

        self._notifications_grid = Gtk.Box(spacing=2,
                                           orientation=Gtk.Orientation.VERTICAL)

        for notification in notification_list:
            self._refresh_notification_list(None, notification.get_id(), False)

        scrolled_window.add(self._notifications_grid)
        self.attach_next_to(scrolled_window, header_box, Gtk.PositionType.BOTTOM,
                            10, 1)
        self._resolved_handler()

    def _refresh_notification_list(self, _, id: int, replaced: bool) -> None:
        """Refresh the notification list."""
        if len(self._notifd_singleton.get_notifications()) == 1:
            try:
                self._notifications_grid.get_children()[0].destroy()
            except IndexError:
                pass

        notification = self._notifd_singleton.get_notification(id)
        notification_contents = notification_popup.PopupLayout(notification)

        self._notifications_grid.pack_start(notification_contents, False, False,
                                            0)
        self._notification_popup_list.append(notification_contents)

        notification_contents.show_all()

    def _resolved_handler(self, *_) -> None:
        """resolved signal handler."""
        if not self._notifd_singleton.get_notifications():
            no_notifications_msg = Gtk.Box(
                halign=Gtk.Align.CENTER,
                valign=Gtk.Align.CENTER,
                orientation=Gtk.Orientation.VERTICAL,
                spacing=7
            )

            no_notifications_icon = Gtk.Label("\ue7f6")
            no_notifications_label = Gtk.Label(
                "There are no pending notifications."
            )

            Astal.widget_set_class_names(no_notifications_icon,
                                         ["no-notifications-msg",
                                          "no-notifications-icon"])
            Astal.widget_set_class_names(no_notifications_label,
                                         ["no-notifications-msg",
                                          "no-notifications-label"])

            Astal.widget_set_css(no_notifications_icon, "font-size: 80px")
            Astal.widget_set_css(no_notifications_msg, "margin-top: 100px")

            no_notifications_msg.pack_start(no_notifications_icon,
                                            False, False, 0)
            no_notifications_msg.pack_start(no_notifications_label,
                                            False, False, 0)

            self._notifications_grid.pack_start(no_notifications_msg,
                                                False, False, 0)

            no_notifications_msg.show_all()


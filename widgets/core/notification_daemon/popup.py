"""Notification popup."""
# TODO: Probar los cambios
from __future__ import annotations

import sys
sys.path.append("..")

from .. import app
from typing import Optional
from pathlib import Path

from gi.repository import (
    AstalNotifd as Notifd,
    GdkPixbuf,
    AstalIO,
    Pango,
    Astal,
    Gtk,
    Gdk
)

import subprocess

NOTIFICATION_TIMEOUT = 7000


class PopupLayout(Gtk.Grid):
    """Notification popup layout."""

    def __init__(self, notification: Notifd.Notification, is_a_popup: bool,
                 window: Optional[Astal.Window] = None,
                 monitor_width: Optional[int] = None) -> None:
        """Notification popup layout.

        :param window: Astal.Window - The parent window.
        :param monitor_width: int - The monitor width in px.
        :param notification: AstalNotifd.Notification - The notification object.
        """
        super().__init__()

        Astal.widget_set_class_names(self, ["popup-layout"])

        self._window = window
        self._notification = notification
        self._close_button = Gtk.Button(label="", halign=Gtk.Align.END)

        if is_a_popup:
            self._close_button.connect("clicked", 
                                       lambda *_: window._hide_window())
        else:
            self._notification.connect("invoked", lambda *_: self.destroy())
            self._close_button.connect("clicked", self._dismiss_notification)

        self._create_layout(notification, is_a_popup)

        if is_a_popup:
            margin = (monitor_width // 2) - 270
            Astal.widget_set_css(self, f"margin-right: {margin}px")

    def _create_layout(self, notification: Notifd.Notification,
                       is_a_popup: bool) -> None:
        summary = notification.get_summary()
        body = notification.get_body()
        image_url = notification.get_image()

        if not image_url:
            image_url = str(Path(__file__).parent.parent.resolve() / "common"
                / "warning.png")

        title = Gtk.Label(label=notification.get_app_name().capitalize())

        image = Gtk.Box()
        summary_label = Gtk.Label(label=summary, halign=Gtk.Align.START)
        body_label = Gtk.Label(label=body, wrap=True,
                               wrap_mode=Pango.WrapMode.WORD,
                               max_width_chars=40, halign=Gtk.Align.START)
        urgency_label = Gtk.Label()

        if is_a_popup:
            if notification.get_urgency() == Notifd.Urgency.CRITICAL:
                Astal.widget_set_class_names(urgency_label, ["critical-label"])
                Astal.widget_set_css(urgency_label, "margin-left: 30em")
                urgency_label.set_label("CRITICAL")
            else:
                Astal.widget_set_css(self._close_button, "margin-left: 30em")

        top_grid = Gtk.Grid()
        
        top_grid.attach(title, 0, 0, 1, 4)
        top_grid.attach_next_to(self._close_button, title, Gtk.PositionType.RIGHT,
                                1, 1)
        top_grid.attach_next_to(urgency_label, self._close_button,
                                Gtk.PositionType.LEFT, 1, 4)

        content_grid = Gtk.Grid()
        text_grid = Gtk.Grid(halign=Gtk.Align.START)
        
        content_grid.attach(image, 0, 0, 4, 4)
        text_grid.attach(summary_label, 0, 0, 4, 1)
        text_grid.attach_next_to(body_label, summary_label,
                                 Gtk.PositionType.BOTTOM, 4, 1)
        content_grid.attach_next_to(text_grid, image, Gtk.PositionType.RIGHT,
                                    4, 2)

        action_buttons = self.get_actions()

        Astal.widget_set_css(text_grid, "margin: 12px 0 0 15px")
        Astal.widget_set_css(image, f"background-image: url('{image_url}')")
        Astal.widget_set_class_names(top_grid, ["popup-top"])
        Astal.widget_set_class_names(content_grid, ["content"])
        Astal.widget_set_class_names(image, ["notification-image"])
        Astal.widget_set_class_names(summary_label, ["summary"])
        Astal.widget_set_class_names(body_label, ["body"])
        Astal.widget_set_class_names(self._close_button, ["close-button"])
        Astal.widget_set_class_names(title, ["title"])

        self.attach(top_grid, 0, 0, 1, 8)
        self.attach_next_to(content_grid, top_grid, Gtk.PositionType.BOTTOM,
                            2, 4)

        if action_buttons is not None:
            self.attach_next_to(action_buttons, content_grid,
                                Gtk.PositionType.BOTTOM, 1, 4)
            Astal.widget_set_css(action_buttons, "margin: 0 0.4em 0.4em")

    def _dismiss_notification(self, *_) -> None:
        self._notification.dismiss()
        self.destroy()
    
    @classmethod
    def new_for_list(cls, notification: Notifd.Notification) -> PopupLayout:
        """Constructor for creating the widget for a notification list.

        :param notification: Notifd.Notification - The notification object.
        """
        return cls(notification, False)

    @classmethod
    def new_for_popup(cls, notification: Notifd.Notification,
                      window: Astal.Window,
                      monitor_width: int) -> PopupLayout:
        """Constructor for creating the widget for a popup.

        :param notification: Notifd.Notification - The notification object.
        :param window: Astal.Window - The window to which the widget will be
        added.
        :param monitor_width: int - The monitor width.
        """
        return cls(notification, True, window, monitor_width)

    def get_actions(self) -> Optional[Gtk.Grid]:
        if not self._notification.get_actions():
            return None

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                      spacing=8)
        Astal.widget_set_class_names(box, ["actions"])

        def do_invocation(id: int) -> None:
            self._notification.invoke(id)

        for action in self._notification.get_actions():
            button = Gtk.Button(label=action.label)
            button.connect("clicked", lambda *_: do_invocation(action.id))
            box.pack_start(button, False, False, 0)

        return box


class Popup(Astal.Window):
    """Notification popup."""
    
    def __init__(self, monitor: Gdk.Monitor) -> None:
        """Notification popup.

        :param notification: AstalNotifd.Notification - The notification object.
        :param monitor: Gdk.Monitor - The target monitor.
        """
        super().__init__(anchor=Astal.WindowAnchor.RIGHT |
                                Astal.WindowAnchor.RIGHT |
                                Astal.WindowAnchor.TOP,
                         exclusivity=Astal.Exclusivity.EXCLUSIVE,
                         gdkmonitor=monitor,
                         visible=False)

        self._monitor_width = monitor.get_geometry().width
        self._notification_contents = None

    def show_popup(self, notification: Notifd.Notification) -> None:
        if self._notification_contents is not None:
            self._notification_contents.destroy()

        self._current_notification = notification
        self._notification_contents = PopupLayout.new_for_popup(notification,
                                                                self,
                                                                self._monitor_width)
        notification.connect("invoked", self._hide_window)

        if not self.get_visible():
            self.set_visible(True)

        self._timer = AstalIO.Time.timeout(NOTIFICATION_TIMEOUT,
                                           self._hide_window)
        self.add(self._notification_contents)
        self.show_all()

    def _hide_window(self, *_) -> None:
        """resolved signal handler."""
        self.set_visible(False)


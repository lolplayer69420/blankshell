"""Notification popup."""
from __future__ import annotations

import sys
sys.path.append("..")

from .. import app
from . import common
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
    """Notification popup layout.

    :method __init__: None - The constructor for this class. 
    """

    def __init__(self, notification: Notifd.Notification, 
                 window: Optional[Astal.Window] = None) -> None:
        """Notification popup layout.

        :param notification: AstalNotifd.Notification - The notification object.
        :param window: Optional[Astal.Window] - The parent window, if there is one.
        """
        super().__init__()

        self._notification = notification
        self._window = window

        Astal.widget_set_class_names(self, ["popup-layout"])

        self._create_layout(notification, window is None)

        Astal.widget_set_css(self, "margin: 6px 6px")

    def _create_layout(self, notification: Notifd.Notification,
                       is_a_popup: bool) -> None:
        """Create the popup layout.

        :param notification: Notifd.Notification - An object representing an
        incoming notification.
        :param is_a_popup: bool - Indicates if the widget is a desktop popup or
        a popup being shown in the quick menu.
        """
        callback = None

        if is_a_popup:
            callback = lambda *_: self._window.set_visible(False)
        else:
            callback = self._dismiss_notification

        top_bar = common.TopBar(notification.get_app_name().capitalize(),
                                callback)

        summary = notification.get_summary()
        body = notification.get_body()
        image_url = notification.get_image()

        if not image_url:
            image_url = str(Path(__file__).parent.parent.resolve() / "common"
                            / "warning.png")

        image = Gtk.Box()
        summary_label = Gtk.Label(label=summary, halign=Gtk.Align.START,
                                  xalign=0)
        body_label = Gtk.Label(label=body, wrap=True, use_markup=True,
                               wrap_mode=Pango.WrapMode.WORD,
                               max_width_chars=40, halign=Gtk.Align.START,
                               xalign=0)
        urgency_label = Gtk.Label()

        if notification.get_urgency() == Notifd.Urgency.CRITICAL:
            Astal.widget_set_class_names(urgency_label, ["critical-label"])
            Astal.widget_set_css(urgency_label, "margin-left: 30em")
            urgency_label.set_label("CRITICAL")
        
        content_grid = Gtk.Grid()
        text_grid = Gtk.Grid(halign=Gtk.Align.START)
        
        content_grid.attach(image, 0, 0, 4, 4)
        text_grid.attach(summary_label, 0, 0, 4, 1)
        text_grid.attach_next_to(body_label, summary_label,
                                 Gtk.PositionType.BOTTOM, 4, 1)
        content_grid.attach_next_to(text_grid, image, Gtk.PositionType.RIGHT,
                                    4, 2)

        action_buttons = self._get_actions()

        Astal.widget_set_css(text_grid, "margin: 12px 0 0 15px")
        Astal.widget_set_css(image, f"background-image: url('{image_url}')")
        Astal.widget_set_class_names(content_grid, ["content"])
        Astal.widget_set_class_names(image, ["notification-image"])
        Astal.widget_set_class_names(summary_label, ["summary"])
        Astal.widget_set_class_names(body_label, ["body"])

        self.attach(top_bar, 0, 0, 1, 8)
        self.attach_next_to(content_grid, top_bar, Gtk.PositionType.BOTTOM,
                            2, 4)

        if action_buttons is not None:
            self.attach_next_to(action_buttons, content_grid,
                                Gtk.PositionType.BOTTOM, 1, 4)
            Astal.widget_set_css(action_buttons, "margin: 0 0.4em 0.4em")

    def _dismiss_notification(self, *_) -> None:
        """Dismiss the notification."""
        self._notification.dismiss()
        self.destroy()
    
    def _get_actions(self) -> Optional[Gtk.Grid]:
        """Get the actions available for the current notification."""
        if not self._notification.get_actions():
            return None

        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                      spacing=8, hexpand=True)
        Astal.widget_set_class_names(box, ["actions"])

        def do_invocation(id: int) -> None:
            self._notification.invoke(id)

        for action in self._notification.get_actions():
            button = Gtk.Button(label=action.label)
            button.connect("clicked", lambda *_: do_invocation(action.id))
            box.pack_end(button, False, False, 0)

        return box


class Popup(Astal.Window):
    """Notification popup.

    :method __init__: None - The constructor for this class. Takes a Gdk.Monitor
    object as its first parameter. 
    :method show_popup: None - Show the notification passed to its notification
    parameter.
    """
    
    def __init__(self, monitor: Gdk.Monitor) -> None:
        """Notification popup.

        :param monitor: Gdk.Monitor - The target monitor.
        """
        super().__init__(
            anchor=Astal.WindowAnchor.TOP | Astal.WindowAnchor.RIGHT,
            layer=Astal.Layer.OVERLAY,
            exclusivity=Astal.Exclusivity.EXCLUSIVE,
            gdkmonitor=monitor,
            visible=False
        )

        self._notification_contents = None

    def show_popup(self, notification: Notifd.Notification) -> None:
        """Show a notification as a popup.

        :param notification: Notifd.Notification - An object representing a
        notification.
        """
        if self._notification_contents is not None:
            self._notification_contents.destroy()

        self._current_notification = notification
        self._notification_contents = PopupLayout(notification, self)
        notification.connect("invoked", self._hide_window)

        if not self.get_visible():
            self.set_visible(True)

        self._timer = AstalIO.Time.timeout(NOTIFICATION_TIMEOUT,
                                           self._hide_window)
        self.add(self._notification_contents)
        self.show_all()

    def _hide_window(self, *_) -> None:
        """Hide the popup."""
        self.set_visible(False)


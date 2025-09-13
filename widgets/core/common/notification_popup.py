#TODO: ubir.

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

NOTIFICATION_TIMEOUT = 10000


class Popup(Gtk.Grid):
    """Notification popup layout.

    :method __init__: None - The constructor for this class. 
    """

    def __init__(self, notification: Notifd.Notification,
                 is_a_popup: bool = False) -> None:
        """Notification popup layout.

        :param notification: AstalNotifd.Notification - The notification object.
        :param window: Optional[Astal.Window] - The parent window, if there is one.
        """
        super().__init__()

        self._notification = notification

        Astal.widget_set_class_names(self, ["popup-layout"])

        self._create_layout(notification, is_a_popup)

        Astal.widget_set_css(self, "margin: 6px 6px")

    def _create_layout(self, notification: Notifd.Notification,
                       is_a_popup: bool) -> None:
        #TODO: Completar este docstring.
        """Create the popup layout.

        :param notification: Notifd.Notification - An object representing an
        incoming notification.
        :param is_a_popup: bool - Indicates if the widget is a desktop popup or
        a popup being shown in the quick menu.
        """
        callback = None

        if is_a_popup:
            callback = lambda *_: self.destroy()
        else:
            callback = self.dismiss_notification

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

    def dismiss_notification(self, *_) -> None:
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


class NotificationList(Astal.Window):
    """Notification list class.

    :method __init__: None - The constructor for this class. Takes a Gdk.Monitor
    object as its first parameter.
    :method show_popup: None - Show a notification popup.
    """
    def __init__(self, monitor: Gdk.Monitor) -> None:
        """Notification list constructor.

        :param monitor: Gdk.Monitor - The monitor where the notification popups
        will be shown.
        """
        super().__init__(anchor=Astal.WindowAnchor.RIGHT |
                                Astal.WindowAnchor.RIGHT |
                                Astal.WindowAnchor.TOP,
                         exclusivity=Astal.Exclusivity.EXCLUSIVE,
                         gdkmonitor=monitor,
                         visible=False)
        self._monitor = monitor
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15,
                             hexpand=True)
        self._count = 0
        scrolling_window = Gtk.ScrolledWindow(hexpand=True)
        scrolling_window.set_min_content_height(800)
        scrolling_window.set_min_content_width(600)
        scrolling_window.add(self._list)
        self.add(scrolling_window)
        AstalIO.Time.interval(NOTIFICATION_TIMEOUT, self.hide_window)

    def show_popup(self, notification: Notifd.Notification) -> None:
        """Show a notification popup.

        :param notification: Notifd.Notification - An object representing a
        notification.
        """
        popup = Popup(notification, True)

        popup.connect("destroy", self._destroy_handler)

        self._list.pack_start(popup, False, False, 0)
        self.show_all()

        self._count += 1

    def _destroy_handler(self, *_) -> None:
        self._count -= 1
        
        if not self._count:
            self.set_visible(False)

    def hide_window(self) -> None:
        self.set_visible(False)
        self._list.foreach(lambda popup: popup.destroy())


"""Power popup."""

import sys
sys.path.append("..")

import platform

from gi.repository import (
    AstalNotifd as Notifd,
    Astal,
    Gtk
)

from pathlib import Path
from .. import app
from ..common import common
import subprocess
from enum import IntEnum


CLOSE_SESSION_SCRIPT_PATH = str(
    Path(__file__).parent.resolve() / "close_session"
)


def _clear_all_notifications() -> None:
    """Clear all notifications before closing the session."""
    notifd_singleton = Notifd.Notifd.get_default()

    for notification in notifd_singleton.get_notifications():
        notification.dismiss()

#TODO: Arreglar esto
def shutdown_system(_) -> None:
    """Shutdown the system."""
    _clear_all_notifications()
    subprocess.run([CLOSE_SESSION_SCRIPT_PATH, "shutdown now"])


def reboot_system(_) -> None:
    """Reboot the system."""
    _clear_all_notifications()
    subprocess.run([CLOSE_SESSION_SCRIPT_PATH, "reboot"])


def suspend_system(_) -> None:
    """Suspend the system."""
    subprocess.run(["systemctl", "suspend"])


class Buttons(Gtk.Box):
    """Button box."""
    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL,
                         spacing=0)
        Astal.widget_set_class_names(self, ["power-popup-center"])

        shutdown_button_contents = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                           spacing=20)
        Astal.widget_set_class_names(shutdown_button_contents,
                                     ["button-contents"])

        restart_button_contents = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                         spacing=20)
        Astal.widget_set_class_names(restart_button_contents,
                                     ["button-contents"])

        suspend_button_contents = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                          spacing=20)
        Astal.widget_set_class_names(suspend_button_contents,
                                     ["button-contents"])

        shutdown_button_label = Gtk.Label("Turn off", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(shutdown_button_label, ["button-labels"])

        restart_button_label = Gtk.Label("Restart", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(restart_button_label, ["button-labels"])
        
        suspend_button_label = Gtk.Label("Suspend", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(suspend_button_label, ["button-labels"])

        shutdown_button_icon = Gtk.Label("\ue8ac", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(shutdown_button_icon,
                                     ["shutdown-icon", "icons"])
        Astal.widget_set_css(shutdown_button_icon, "font-size: 60px")

        restart_button_icon = Gtk.Label("\ue5d5", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(restart_button_icon,
                                     ["restart-icon", "icons"])
        Astal.widget_set_css(restart_button_icon, "font-size: 60px")

        suspend_button_icon = Gtk.Label("\ue51c", halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(suspend_button_icon,
                                     ["suspend-icon", "icons"])
        Astal.widget_set_css(suspend_button_icon, "font-size: 60px")

        shutdown_button_contents.pack_start(shutdown_button_icon, False, False, 0)
        shutdown_button_contents.pack_end(shutdown_button_label, False, False, 0)

        restart_button_contents.pack_start(restart_button_icon, False, False, 0)
        restart_button_contents.pack_end(restart_button_label, False, False, 0)

        suspend_button_contents.pack_start(suspend_button_icon, False, False, 0)
        suspend_button_contents.pack_end(suspend_button_label, False, False, 0)

        shutdown_button = Gtk.Button(child=shutdown_button_contents)
        shutdown_button.connect("clicked", shutdown_system)
        Astal.widget_set_css(shutdown_button, "margin: 10px")
        Astal.widget_set_class_names(shutdown_button, ["power-buttons"])

        restart_button = Gtk.Button(child=restart_button_contents)
        restart_button.connect("clicked", reboot_system)
        Astal.widget_set_css(restart_button, "margin: 10px")
        Astal.widget_set_class_names(restart_button, ["power-buttons"])
        
        suspend_button = Gtk.Button(child=suspend_button_contents)
        suspend_button.connect("clicked", suspend_system)
        Astal.widget_set_css(suspend_button, "margin: 10px")
        Astal.widget_set_class_names(suspend_button, ["power-buttons"])

        self.pack_start(shutdown_button, False, False, 40)
        self.pack_start(restart_button, False, False, 40)
        self.pack_start(suspend_button, False, False, 40)


class PowerPopup(Astal.Window):
    """Power popup window class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Power popup window constructor."""
        super().__init__(
            exclusivity=Astal.Exclusivity.EXCLUSIVE,
            keymode=Astal.Keymode.EXCLUSIVE
        )

        buttons = Buttons()

        top_bar = common.TopBar("Turn off computer")
        footer = Gtk.Box(spacing=50)

        cancel_button = Gtk.Button("Cancel", halign=Gtk.Align.END)
        cancel_button.connect("clicked", lambda *_: self.set_visible(False))

        footer.pack_end(cancel_button, False, False, 0)

        layout = Astal.CenterBox(
            start_widget=top_bar,
            center_widget=buttons,
            end_widget=footer,
            vertical=True
        )

        Astal.widget_set_css(layout, "margin: 30px")
        Astal.widget_set_class_names(layout, ["power-popup"])
        Astal.widget_set_class_names(footer, ["power-popup-footer"])

        self.add(layout)

        self.show_all()


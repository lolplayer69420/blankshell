"""Power menu"""
import sys

sys.path.append("..")

import gi
import os
import pwd
from textwrap import shorten
from datetime import datetime
from typing import Optional
from time import sleep
from math import modf, floor
import subprocess
from .. import app

from . import (
    notifications,
    music,
    power_popup,
)

from gi.repository import (
    Astal,
    AstalIO,
    Gtk,
    Gio,
    Gdk,
    GLib,
    GObject,
    GdkPixbuf,
    AstalMpris as Mpris,
    AstalNetwork as Network,
    AstalWp as Wp
)

import subprocess
from pathlib import Path
from os import environ

SYNC = GObject.BindingFlags.SYNC_CREATE
CLOSE_SESSION_SCRIPT_PATH = str(
    Path(__file__).parent.resolve() / "close_session"
)

profile_image_path = str(Path(environ["HOME"]) / ".profile_img")


def logoff(_) -> None:
    """Close the current session."""
    subprocess.run([CLOSE_SESSION_SCRIPT_PATH, "hyprctl dispatch exit"])


def close_widget() -> None:
    """Close the widget."""
    AstalIO.send_message("notification-daemon", "show-popup")
    exit(0)


class ShutdownMenuButton(Gtk.ToggleButton):
    """Shutdown menu widget."""
    def __init__(self) -> None:
        super().__init__(label="", vexpand=True)
        Astal.widget_set_class_names(self, ["shutdown-button"])
        menu = power_popup.PowerPopup()
        menu.set_visible(False)

        self.bind_property("active", menu, "visible",
                           GObject.BindingFlags.BIDIRECTIONAL)


class Sliders(Gtk.Grid):
    """Slider box."""
    def __init__(self) -> None:
        """Slider box constructor."""
        super().__init__()

        audio_slider_box = Gtk.Box()
        current_speaker = Wp.get_default().get_audio().get_default_speaker()
        Astal.widget_set_class_names(self, ["slider-box"])

        volume_icon = Astal.Icon()
        Astal.widget_set_class_names(volume_icon, ["icon"])
        current_speaker.bind_property("volume-icon", volume_icon, "icon", SYNC)
        
        def set_volume(slider: Astal.Slider) -> None:
            current_speaker.set_volume(slider.get_value())

        audio_slider_box.add(volume_icon)

        volume_level_slider = Astal.Slider(hexpand=True)
        current_speaker.bind_property("volume", volume_level_slider, "value", SYNC)
        volume_level_slider.connect("dragged", set_volume)

        audio_slider_box.add(volume_level_slider)

        screen_brightness_slider = Astal.Slider(hexpand=True)

        Astal.widget_set_class_names(screen_brightness_slider,
                                     ["screen-brightness-slider"])

        self.attach(audio_slider_box, 0, 0, 1, 4)


class TopBox(Gtk.Box):
    """Top box."""
    def __init__(self) -> None:
        """Top box constructor."""
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL)
        Astal.widget_set_class_names(self, ["top-box"])

        shutdown_menu_button = ShutdownMenuButton()
        logoff_button = Gtk.Button(label="")
        logoff_button.connect("clicked", logoff)
        Astal.widget_set_class_names(logoff_button, ["logoff-button"])
        user_info = UserInfo()

        self.pack_start(user_info, False, False, 0)
        self.pack_end(logoff_button, False, False, 0)
        self.pack_end(shutdown_menu_button, False, False, 0)


class UserInfo(Gtk.Grid):
    """User info widget."""
    def __init__(self) -> None:
        """User info widget constructor."""
        super().__init__()

        Astal.widget_set_class_names(self, ["user-info"])

        profile_picture = Gtk.Box()
        Astal.widget_set_css(
            profile_picture,
            f'background-image: url("{environ['HOME'] + '/.profile_img'}")'
        )

        Astal.widget_set_class_names(profile_picture, ["profile-picture"])
        self.attach(profile_picture, 0, 0, 2, 2)

        self.username_label = Gtk.Label()
        self.set_greeting_msg()
        Astal.widget_set_class_names(self.username_label, ["username"])
        self.attach_next_to(self.username_label, profile_picture,
                            Gtk.PositionType.RIGHT,
                            100, 2)

        AstalIO.Time.interval(600000, self.set_greeting_msg)

    def set_greeting_msg(self) -> None:
        """Refresh greeting message."""
        current_hour = datetime.now().time().hour
        username = pwd.getpwuid(os.geteuid()).pw_name

        if current_hour in range(19, 24):
            self.username_label.set_label(f"Good night, {username}")
        elif current_hour in range(13, 19):
            self.username_label.set_label(f"Good afternoon, {username}")
        else:
            self.username_label.set_label(f"Good morning, {username}")


class MiddleBox(Gtk.Grid):
    """Middle box"""
    def __init__(self) -> None:
        """Middle box constructor"""
        super().__init__()

        Astal.widget_set_css(self, "margin-top: -4.5em")
        sliders = Sliders()
        self.attach(sliders, 0, 0, 1, 4)

        music_widget = music.MusicWidget()
        self.attach_next_to(music_widget, sliders, Gtk.PositionType.BOTTOM,
                            4, 8)


class BottomBox(Gtk.Grid):
    """Bottom box."""
    def __init__(self) -> None:
        """Bottom box constructor."""
        super().__init__()
        Astal.widget_set_class_names(self, ["bot-box"])

        notification_list = notifications.NotificationList()

        self.attach(notification_list, 0, 0, 1, 1)


class Widget(Astal.Window):
    """Power menu main widget class.

    :method __init__: None - The constructor for this class. Takes a Gdk.Monitor
    object as its first parameter.
    """
    def __init__(self, monitor: Gdk.Monitor) -> None:
        """Power menu main widget.

        :param monitor: Gdk.Monitor - An object representing the monitor where the
        widget will be shown.
        """
        super().__init__(
            anchor=Astal.WindowAnchor.RIGHT
                   | Astal.WindowAnchor.RIGHT
                   | Astal.WindowAnchor.TOP,
            gdkmonitor=monitor,
            exclusivity=Astal.Exclusivity.EXCLUSIVE,
            keymode=Astal.Keymode.EXCLUSIVE
        )

        Astal.widget_set_class_names(self, ["power-menu"])

        self._is_cursor_on_widget = False
        main_box = Astal.CenterBox(
            start_widget=TopBox(),
            center_widget=MiddleBox(),
            end_widget=BottomBox()
        )

        Astal.widget_set_class_names(main_box, ["main-box"])
        main_box.set_vertical(True)
        main_box.set_spacing(90)

        self.add(main_box)

        self.connect("key-press-event", self._key_press_event_handler)

        self.show_all()

    def _key_press_event_handler(self, _, event: Gdk.EventKey) -> None:
        """Keypress event handler."""
        if event.keyval == Gdk.KEY_Escape:
            close_widget()


def main() -> None:
    """Widget entry point."""
    AstalIO.send_message("notification-daemon", "hide-popup")
    app.start_widget(Widget, "power-menu",
                     Path(__file__).parent.resolve(), sys.argv)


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
from . import notifications
from . import music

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

profile_image_path = str(Path(environ["HOME"]) / ".profile_img")


def shutdown_system(_) -> None:
    """Shutdown the system."""
    subprocess.run(["systemctl", "poweroff"])


def reboot_system(_) -> None:
    """Reboot the system."""
    subprocess.run(["systemctl", "reboot"])


def logoff(_) -> None:
    """Close the current session."""
    subprocess.run(["hyprctl", "dispatch", "exit"])


def reboot_to_firmware_setup(_) -> None:
    """Reboot the system to the firmware setup (only available
    on UEFI systems as far as i know)"""
    subprocess.run(["systemctl", "reboot", "--firmware-setup"])


def suspend_system(_) -> None:
    """Suspend the system."""
    subprocess.run(["systemctl", "suspend"])


def close_widget() -> None:
    """Close the widget."""
    AstalIO.send_message("notification-daemon", "show-popup")
    exit(0)


class ShutdownMenuButton(Gtk.MenuButton):
    """Shutdown menu widget."""
    def __init__(self) -> None:
        # TODO: Cambiar esto por algo mas estilizable
        super().__init__(label="", vexpand=True)
        Astal.widget_set_class_names(self, ["shutdown-button"])
        menu = Gtk.Popover()
        menu_contents = Gtk.ListBox()
        Astal.widget_set_class_names(menu, ["shutdown-button-menu"])
        Astal.widget_set_class_names(menu_contents, ["menu-contents"])

        items = [("Shutdown", shutdown_system), ("Reboot", reboot_system),
                 ("Suspend", suspend_system), ("Reboot to firmware setup",
                 reboot_to_firmware_setup)]

        for i in range(len(items)):
            menu_item = Gtk.Button(items[i][0], halign=Gtk.Align.START,
                                   hexpand=True)
            menu_item.connect("clicked", items[i][1])
            
            row = Gtk.ListBoxRow()
            row.add(menu_item)
            Astal.widget_set_class_names(row, ["menu-item"])
            menu_contents.insert(row, i)

        menu.add(menu_contents)
        self.connect("clicked", lambda *_: menu.show_all())
        menu.set_transitions_enabled(False)
        self.set_popover(menu)


class Sliders(Gtk.Grid):
    """Here goes all the sliders."""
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


class TopBox(Gtk.Grid):
    """Top box."""
    def __init__(self) -> None:
        """Top box constructor."""
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL)
        Astal.widget_set_class_names(self, ["top-box"])

        shutdown_menu_button = ShutdownMenuButton()
        logoff_button = Gtk.Button(label="")
        logoff_button.connect("clicked", logoff)
        Astal.widget_set_class_names(logoff_button, ["logoff-button"])
        Astal.widget_set_css(shutdown_menu_button, "margin-left: 32px")
        user_info = UserInfo()

        self.attach(user_info, 0, 0, 1, 1)
        self.attach_next_to(shutdown_menu_button, user_info,
                            Gtk.PositionType.RIGHT, 1, 1)
        self.attach_next_to(logoff_button, shutdown_menu_button,
                            Gtk.PositionType.RIGHT, 1, 1)


class UserInfo(Gtk.Grid):
    """User info widget."""
    def __init__(self) -> None:
        """User info widget constructor."""
        super().__init__()

        Astal.widget_set_class_names(self, ["user-info"])

        pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
            filename=profile_image_path,
            width=42,
            height=42,
            preserve_aspect_ratio=True
        )

        profile_picture = Gtk.Image()
        profile_picture.set_from_pixbuf(pixbuf)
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
    """Power menu main widget."""
    # TODO: Terminar y probar esto
    def __init__(self, monitor: Gdk.Monitor) -> None:
        super().__init__(
            anchor=Astal.WindowAnchor.RIGHT
                   | Astal.WindowAnchor.RIGHT
                   | Astal.WindowAnchor.TOP,
            gdkmonitor=monitor,
            exclusivity=Astal.Exclusivity.EXCLUSIVE,
            keymode=Astal.Keymode.EXCLUSIVE
        )

        AstalIO.send_message("notification-daemon", "hide-popup")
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
        if event.keyval == Gdk.KEY_Escape:
            close_widget()


def main() -> None:
    """Widget entry point."""
    widget_root = Path(__file__).parent.resolve()

    dark_scss_theme_file_path = str(widget_root / "themes" /
                                    os.environ["DARK_THEME"] 
                                    / "style.scss")
    light_scss_theme_file_path = str(widget_root / "themes" /
                                     os.environ["LIGHT_THEME"]
                                     / "style.scss")

    app.start_widget(Widget, "power-menu",
                     dark_scss_theme_file_path,
                     light_scss_theme_file_path,
                     sys.argv)


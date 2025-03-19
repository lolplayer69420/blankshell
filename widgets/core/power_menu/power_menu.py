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


class MusicWidget(Gtk.Grid):
    """Music widget."""
    mpris_context = Mpris.get_default()
    players = mpris_context.get_players()

    class ElapsedTimeIndicator(Gtk.Grid):
        """ Elapsed time indicator."""
        def __init__(self, player) -> None:
            """Elapsed time indicator constructor."""
            super().__init__()

            Astal.widget_set_class_names(self, ["ellapsed-time-indicator"])
            self.slider = Astal.Slider(hexpand=False)
            self.slider.set_size_request(300, 1)
            self.total_time = Gtk.Label()
            self.set_column_spacing(4)
            Astal.widget_set_css(self, "margin-bottom: -22px")

            self.set_player(player)

            Astal.widget_set_class_names(self.slider, ["time-slider"])
            Astal.widget_set_class_names(self.total_time, ["total-time"])
            Astal.widget_set_css(self.total_time, "font-family: Rubik")
            self.attach(self.slider, 0, 0, 1, 4)
            self.attach_next_to(self.total_time, self.slider,
                                Gtk.PositionType.RIGHT,
                                1, 2)

        def set_player(self, player) -> None:
            """Set the current player"""
            try:
                self.player = player
                self.player.connect("notify::length", self._refresh_total_time)
                self.player.connect("notify::position", self._refresh_slider)
                self.slider.connect("dragged", self._set_song_position)
                self._refresh_total_time()
                self._refresh_slider()
            except AttributeError:
                self.slider.set_value(0.0)
                self.total_time.set_label("0:00")

        def _set_song_position(self, *_) -> None:
            """Set the song position."""
            self.player.set_position(self.slider.get_value())

        def _refresh_slider(self, *_) -> None:
            """Refresh the slider."""
            self.slider.set_value(self.player.get_position())

        def _refresh_total_time(self, *_) -> None:
            """Refresh the total time label and the maximum slider value."""
            raw_value = self.player.get_length()
            minutes = floor(raw_value / 60)
            seconds = int(floor(raw_value % 60))

            self.total_time.set_label(f"{int(minutes)}:{str(seconds).zfill(2)}")
            self.slider.set_max(raw_value)

    class PlayStopButton(Gtk.Button):
        """Playback play/stop button."""
        def __init__(self, player) -> None:
            """Playback play/stop button constructor."""
            super().__init__()

            try:
                self.player = player
                self.connect("clicked", self.on_clicked)
                self.player.connect("notify::playback-status",
                                    self.set_button_label)
                self.player.connect("notify::can-pause",
                                    self.set_class)
                self.set_button_label()
                self.set_class()
            except AttributeError:
                self.set_label("")
                self.set_class()

        def set_class(self, *_) -> None:
            """Set the button class."""
            if self.player is not None and self.player.get_can_pause():
                Astal.widget_set_class_names(self, ["play-stop-button"])
            else:
                Astal.widget_set_class_names(self, ["play-stop-button-disabled"])

        def on_clicked(self, *_) -> None:
            """Clicked signal handler"""
            self.player.play_pause()

        def set_button_label(self, *_) -> None:
            """Set button label depending on the playback status"""
            status = self.player.get_playback_status()

            if status == Mpris.PlaybackStatus.PLAYING:
                self.set_label("")
            else:
                self.set_label("")

    def __init__(self) -> None:
        """Music widget constructor."""
        super().__init__()
        self.mpris_context.connect("player-added", self.refresh_player_list)
        self.mpris_context.connect("player-closed", self.refresh_player_list)

        Astal.widget_set_class_names(self, ["music-widget"])

        self.title = Gtk.Label()
        self.cover = Gtk.Box()
        self.artist = Gtk.Label()
        title_and_artist = Gtk.Grid()
        self.player = None
        self.ellapsed_time_indicator = self.ElapsedTimeIndicator(self.player)

        Astal.widget_set_class_names(self.cover, ["song-cover"])
        Astal.widget_set_class_names(self.title, ["song-title"])
        Astal.widget_set_class_names(self.artist, ["artist"])
        self.attach(self.cover, 0, 0, 4, 4)
        self.set_song_data(None)

        title_and_artist.attach(self.title, 0, 0, 1, 1)
        title_and_artist.attach_next_to(self.artist, self.title,
                                        Gtk.PositionType.RIGHT, 1, 1)

        Astal.widget_set_css(title_and_artist, "margin-top: 10px")

        self.attach_next_to(title_and_artist, self.cover, Gtk.PositionType.RIGHT, 
                            1, 1)

        play_stop_button = self.PlayStopButton(
            self.players[0] if self.players else None
        )
        playback_control_buttons = Gtk.Grid()
        playback_control_buttons.set_column_spacing(4)

        playback_control_buttons.attach(play_stop_button, 0, 0, 1, 1)
        self.backward_button = Gtk.Button(label="")
        self.backward_button.connect("clicked", lambda *_: self.player.previous())
        self.forward_button = Gtk.Button(label="")
        self.forward_button.connect("clicked", lambda *_: self.player.next())

        playback_control_buttons.attach_next_to(self.backward_button,
                                                play_stop_button,
                                                Gtk.PositionType.LEFT, 1, 1)
        playback_control_buttons.attach_next_to(self.forward_button,
                                                play_stop_button,
                                                Gtk.PositionType.RIGHT, 1, 1)

        self.attach(playback_control_buttons, 4, 1, 3, 1)
        self.attach(self.ellapsed_time_indicator, 4, 2, 1, 4)

        self.refresh_player_list()
        
        Astal.widget_set_css(playback_control_buttons, "margin-left: 0.1em")

    def refresh_player_list(self, *_) -> None:
        """Refresh player list"""
        self.players = self.mpris_context.get_players()

        if not self.players:
            self.title = Gtk.Label("Nothing's playing")
            self.set_playback_button_classes()
        else:
            self.player = self.players[0]
            self.ellapsed_time_indicator.set_player(self.player)
            self.player.connect("notify", self.set_song_data)
            self.player.connect("notify::can-go-next",
                                self.set_playback_button_classes)
            self.player.connect("notify::can-go-previous",
                                self.set_playback_button_classes)
            self.set_playback_button_classes()
            self.set_song_data()

    def set_playback_button_classes(self, *_) -> None:
        """Set the playback button classes."""
        if not self.players or self.player is None:
            Astal.widget_set_class_names(self.forward_button,
                                         ["forward-button-disabled"])
            Astal.widget_set_class_names(self.backward_button,
                                         ["backward-button-disabled"])
            return None

        if not self.player.get_can_go_previous():
            Astal.widget_set_class_names(self.forward_button,
                                         ["forward-button-disabled"])
        else:
            Astal.widget_set_class_names(self.forward_button,
                                         ["forward-button"])

        if not self.player.get_can_go_next():
            Astal.widget_set_class_names(self.backward_button,
                                         ["backward-button-disabled"])
        else:
            Astal.widget_set_class_names(self.backward_button,
                                         ["backward-button"])

    def set_song_data(self, *_) -> None:
        """Set song data."""
        try:
            cover_image = self.player.get_cover_art()
        except AttributeError:
            pass

        if self.player is None or cover_image is None:
            self.title.set_label("Nothing's playing")
            self.artist.set_label("")
            Astal.widget_set_css(self.cover, 
                                 "background-color: #262626")
            Astal.widget_set_css(self, "border-radius: 3px")
        else:
            song_title = shorten(self.player.get_title(), 25,
                                 placeholder="...")
            song_artist = shorten(self.player.get_artist(), 25,
                                  placeholder="...")
            self.title.set_label(song_title)
            self.artist.set_label(song_artist)
            Astal.widget_set_css(
                self.cover, f"""background-image: linear-gradient(90deg,
                                transparent 0%,
                                rgba(38, 38, 38, 1) 95%),
                url('{cover_image}')"""
            )


class ShutdownMenuButton(Gtk.MenuButton):
    """Shutdown menu widget."""
    def __init__(self) -> None:
        super().__init__(label="", vexpand=True)

        menu = Gtk.Menu()
        items = [("Shutdown", shutdown_system), ("Reboot", reboot_system),
                 ("Suspend", suspend_system), ("Reboot to firmware setup",
                 reboot_to_firmware_setup)]

        for item in items:
            menu_item = Gtk.MenuItem(item[0])
            menu_item.connect("activate", item[1])
            menu.append(menu_item)

        menu.show_all()
        self.set_popup(menu)
        Astal.widget_set_class_names(self, ["shutdown-button"])


class Sliders(Gtk.Grid):
    """Here goes all the sliders."""
    def __init__(self) -> None:
        """Slider box constructor."""
        super().__init__()

        audio_slider_box = Gtk.Box()
        current_speaker = Wp.get_default().get_audio().get_default_speaker()
        Astal.widget_set_class_names(self, ["slider-box"])

        volume_icon = Astal.Icon()
        Astal.widget_set_class_names(volume_icon, ["volume-icon"])
        current_speaker.bind_property("volume-icon", volume_icon, "icon", SYNC)
        
        def set_volume(slider: Astal.Slider) -> None:
            current_speaker.set_volume(slider.get_value())

        audio_slider_box.add(volume_icon)

        volume_level_slider = Astal.Slider(hexpand=True)
        Astal.widget_set_class_names(volume_level_slider, ["volume-level-slider"])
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

        Astal.widget_set_css(self, "margin-bottom: -50px")

        sliders = Sliders()
        self.attach(sliders, 0, 0, 1, 4)

        music_widget = MusicWidget()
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
        Astal.widget_set_class_names(self, ["power_menu"])

        self._is_cursor_on_widget = False
        main_box = Astal.CenterBox(
            start_widget=TopBox(),
            center_widget=MiddleBox(),
            end_widget=BottomBox()
        )

        Astal.widget_set_class_names(main_box, ["main"])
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
    app.start_widget(Widget, "power-menu",
                     str(Path(__file__).parent.resolve() / "style.css"), sys.argv)


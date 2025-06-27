"""Bar main file."""
import sys
sys.path.append("..")

from re import sub
from typing import Optional
from pathlib import Path
import subprocess
import json
import os
from .. import app

from gi.repository import (
    Astal,
    AstalIO,
    Gtk,
    Gdk,
    GLib,
    GObject,
    AstalWp as Wp,
    AstalNetwork as Network,
    AstalTray as Tray,
    AstalHyprland as Hyprland,
    AstalNotifd as Notifd
)

SYNC = GObject.BindingFlags.SYNC_CREATE
POWER_MENU = [str(Path(__file__).parent.parent.parent.resolve() / "launcher"),
              "power_menu"]


def exec_command(_, command: list[str]) -> None:
    """Execute a command.

    :param args: list[str] - The command to be executed.
    """
    process = subprocess.Popen(command)


class Workspaces(Gtk.Box):
    """Workspaces widget class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Workspaces widget constructor."""
        super().__init__()
        Astal.widget_set_class_names(self, ["workspaces"])
        hypr = Hyprland.get_default()
        hypr.connect("notify::workspaces", self._sync)
        hypr.connect("notify::focused-workspace", self._sync)
        self._sync()

    def _sync(self, *_):
        """Sync widget with Hyprland."""
        hypr = Hyprland.get_default()
        for child in self.get_children():
            child.destroy()

        workspaces = [workspace for workspace in hypr.get_workspaces()]
        workspaces.sort(key=lambda workspace: workspace.get_id())

        for ws in workspaces:
            self.add(self.button(ws))

    def _button(self, workspace: AstalHyprland.Workspace):
        """Add a workspace button.

        :param workspace: AstalHyprland.Workspace - An object representing a
        workspace.
        """
        hypr = Hyprland.get_default()
        button = Gtk.Button(visible=True)
        button.add(Gtk.Label(visible=True, label=""))

        if hypr.get_focused_workspace() == workspace:
            Astal.widget_set_class_names(button, ["focused"])
        else:
            Astal.widget_set_class_names(button, ["button"])

        button.connect("clicked", lambda *_: workspace.focus())
        return button


class Time(Gtk.Box):
    """Time widget class.

    :method __init__: The constructor for this class. Allows to set the hour and
    date format.
    """
    def __init__(self, hour_format: Optional[str] = "%I:%M %p",
                 date_format: Optional[str] = "%A, %d %B, %Y") -> None:
        """Time widget constructor.

        :param hour_format: Optional[str] - Sets the format used to display
        the hour. The default format is '%I:%M %p'.
        :param date_format: Optional[str] - Sets the format used to display
        the date. The default format is '%A, %d %B, %Y.'
        """
        super().__init__(orientation=Gtk.Orientation.VERTICAL,
                         halign=Gtk.Align.CENTER)
        Astal.widget_set_class_names(self, ["time"])
        self.hour_format = hour_format
        self.date_format = date_format
        self.hour_label = Gtk.Label(halign=Gtk.Align.START)
        self.date_label = Gtk.Label()
        self.hour_interval = AstalIO.Time.interval(1000, self._sync_hour)
        self.add(self.hour_label)
        self.add(self.date_label)
        Astal.widget_set_class_names(self.hour_label, ["hour"])
        Astal.widget_set_class_names(self.date_label, ["date"])
        self.date_interval = AstalIO.Time.interval(600000, self._sync_date)
        self.connect("destroy", self.hour_interval.cancel)
        self.connect("destroy", self.date_interval.cancel)
        self.sync_date()
        self.sync_hour()
    
    def _sync_hour(self) -> None:
        """Sync hour."""
        self.hour_label.set_text(GLib.DateTime.new_now_local().format(
            self.hour_format
        ))

    def _sync_date(self) -> None:
        """Sync date."""
        self.date_label.set_text(GLib.DateTime.new_now_local().format(
            self.date_format
        ).capitalize())


class Left(Gtk.Box):
    """Left side box class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Left box constructor."""
        super().__init__(hexpand=True, halign=Gtk.Align.START)
        self.add(Time())


class Center(Gtk.Box):
    """Central box class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Central widget constructor."""
        super().__init__()
        self.add(Workspaces())


class QuickMenuButton(Gtk.Button):
    """Quick menu button class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Quick menu button contructor."""
        super().__init__()
        Astal.widget_set_class_names(self, ["quick-menu-button"])
        self.connect("clicked", exec_command, POWER_MENU)

        self._notifd_singleton = Notifd.Notifd.get_default()
        self._notifd_singleton.connect("notify", self.sync)
        icon_box = Gtk.Box(spacing=10)

        power_icon = Gtk.Label("\ue8ac")
        self._notification_icon = Gtk.Label("\ue7f4")

        Astal.widget_set_class_names(power_icon, ["power-icon"])
        Astal.widget_set_class_names(self._notification_icon,
                                     ["notification-icon"])

        icon_box.pack_start(self._notification_icon, False, False, 10)
        icon_box.pack_end(power_icon, False, False, 10)

        self.set_property("child", icon_box)

    def sync(self, *_) -> None:
        """Sync widget with the notifications."""
        if self._notifd_singleton.get_notifications():
            self._notification_icon.set_label("\ue7f7")
        else:
            self._notification_icon.set_label("\ue7f4")

        if self._notifd_singleton.get_dont_disturb():
            self._notification_icon.set_label("\ue7f6")


class Volume(Gtk.Box):
    """Volume indicator widget class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self, volume_command: list[str]) -> None:
        """Volume indicator constructor."""
        super().__init__()
        pulseaudio_button = Gtk.Button()
        current_speaker = Wp.get_default().get_audio().get_default_speaker()

        Astal.widget_set_class_names(pulseaudio_button, ["pulseaudio-button"])
        pulseaudio_button.connect("clicked", exec_command, volume_command)
        volume_icon = Astal.Icon()
        current_speaker.bind_property("volume-icon", volume_icon, "icon",
                                      SYNC)
        pulseaudio_button.set_property("image", volume_icon)

        self.add(pulseaudio_button)


class NetworkStatus(Astal.Icon):
    """Network status widget class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Network status widget constructor."""
        super().__init__()
        Astal.widget_set_class_names(self, ["network"])
        network = Network.get_default()
        
        if network is None:
            self.set_icon("")

        wifi = network.get_wifi()

        if wifi is None:
            wired = network.get_wired()
            wired.bind_property("device", self, "tooltip-text", SYNC)
            wired.bind_property("icon-name", self, "icon", SYNC)
        else:
            wifi.bind_property("ssid", self, "tooltip-text", SYNC)
            wifi.bind_property("icon-name", self, "icon", SYNC)


class Right(Gtk.Box):
    """Right box class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Right widget constructor."""
        super().__init__(hexpand=True, halign=Gtk.Align.END)
        self.add(Volume(["pavucontrol"]))
        self.add(NetworkStatus())
        quick_menu_button = QuickMenuButton()
        self.add(quick_menu_button)


class Widget(Astal.Window):
    """Main bar class.

    :method __init__: None - The constructor for this class. Takes a Gdk.Monitor
    object as a parameter.
    """
    def __init__(self, monitor: Gdk.Monitor) -> None:
        """Main bar constructor.

        :param monitor: Gdk.Monitor - The target monitor.
        """
        super().__init__(
            anchor=Astal.WindowAnchor.LEFT
            | Astal.WindowAnchor.RIGHT
            | Astal.WindowAnchor.TOP,
            gdkmonitor=monitor,
            exclusivity=Astal.Exclusivity.EXCLUSIVE
        )

        Astal.widget_set_class_names(self, ["bar"])

        self.add(
            Astal.CenterBox(
                start_widget=Left(),
                center_widget=Center(),
                end_widget=Right()
            )
        )

        self.show_all()


def main() -> None:
    """Widget entry point."""
    app.start_widget(Widget, "bar",
                     Path(__file__).parent.resolve(), sys.argv[1:])


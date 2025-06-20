"""Common widget components."""

import sys
sys.path.append("..")
from typing import Optional, Callable

from .. import app

from gi.repository import (
    Astal,
    Gtk
)


class TopBar(Gtk.Box):
    """Generic top bar."""
    def __init__(self, title: str, show_close_button: bool, 
                 close_button_callback: Callable) -> None:
        super().__init__(self, orientation=Gtk.Orientation.HORIZONTAL,
                         hexpand=True, spacing=400)
        Astal.widget_set_class_names(self, ["top-bar"])

        title = Gtk.Label(label=title)
        Astal.widget_set_class_names(title, ["title"])
        self.pack_start(title, False, False, 0)

        if show_close_button:
            close_button = Gtk.Button(label='\ue5cd', halign=Gtk.Align.END)
            Astal.widget_set_class_names(close_button, ["close-button"])
            close_button.connect("clicked", close_button_callback)
            self.pack_end(close_button, False, False, 0)


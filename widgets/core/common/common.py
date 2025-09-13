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
    """Windows-like top bar class.

    :method __init__: None - The constructor for this class. Takes a string
    to use as title and a callable for the close button as parameters.
    """
    def __init__(self, title: str,
                 close_button_callback: Optional[Callable] = None) -> None:
        """Windows-like top bar constructor.

        :param title: str - The title of the bar.
        :param close_button_callback: A callback that will be called by the
        close button when clicked.
        """
        super().__init__(hexpand=True)
        Astal.widget_set_class_names(self, ["top-bar"])

        title_label = Gtk.Label(label=title)
        Astal.widget_set_class_names(title_label, ["title"])
        self.pack_start(title_label, False, False, 0)

        if close_button_callback is not None:
            close_button = Gtk.Button(label='\ue5cd', halign=Gtk.Align.END)
            Astal.widget_set_class_names(close_button, ["close-button"])
            close_button.connect("clicked", close_button_callback)
            self.pack_end(close_button, False, False, 0)


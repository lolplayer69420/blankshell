"""Icon lookup."""

import json

from os import environ

from gi.repository import (
    GdkPixbuf,
    Astal,
    Gtk
)

from pathlib import Path
from enum import IntEnum, auto


ICON_TABLE = json.load(str(Path(__file__).parent.resolve() /
                       "icons" / "themes" / environ["CURRENT_THEME"] 
                       / "icons.json"))


class ThemeIcons(IntEnum):
    NOTIFICATIONS_SMALL=auto
    SHUTDOWN_SMALL=auto
    LOGOFF_MEDIUM=auto


def _load_image(path: str, size: str) -> GdkPixbuf.GdkPixbuf:
    """Create a pixbuf from an image.

    :param path: str - The image path.
    :param size: str - The desired size.
    :return: GdkPixbuf.GdkPixbuf - The image in form of a GdkPixbuf.
    """
    size = 0

    match size:
        case SMALL:
            size = 16
        case MEDIUM:
            size = 24
        case LARGE:
            size = 48

    return GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, True)


def load_theme_icon(icon: ThemeIcons) -> Gtk.Widget:
    """Load an icon from a theme.

    :param icon: ThemeIcons - The icon enum.
    :return: Gtk.Widget - The icon widget.
    """
    icon_data = ICON_TABLE[icon.name]

    if icon_data["type"] == "TEXT_ICON":
        return Gtk.Label(label=icon_data["contents"])

    return Astal.Icon(
        pixbuf=_load_image(icon_data["path"], icon.name.split("_")[-1])
    )


"""App launcher."""

import sys

sys.path.append("..")

from .. import app
from pathlib import Path

from gi.repository import (
    Gtk,
    Gdk,
    GLib,
    Astal,
    AstalApps,
    GdkPixbuf
)


class AppButton(Gtk.Button):
    def __init__(self, app: AstalApps.Application) -> None:
        super().__init__()

        Astal.widget_set_class_names(self, ["app-button"])
        
        contents = Gtk.Box(spacing=10, orientation=Gtk.Orientation.HORIZONTAL)

        icon = Gtk.Image()
        icon_theme = Gtk.IconTheme()
        icon_name = app.get_icon_name()

        try:
            icon.set_from_pixbuf(
                GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    icon_name,
                    48,
                    48,
                    True
                )
            )
        except GLib.GError:
            icon_info = icon_theme.lookup_icon(icon_name, 48, 0)

            if icon_info is not None:
                icon.set_from_pixbuf(
                    GdkPixbuf.Pixbuf.new_from_file_at_scale(
                        icon_info.get_filename(),
                        48,
                        48,
                        True
                    )
                )

        name = Gtk.Label(app.get_name())

        contents.pack_start(icon, False, False, 0)
        contents.pack_start(name, False, False, 0)

        self.set_property("child", contents)
        self.connect("clicked", self._launch_application, app)

    def _launch_application(self, _, app: AstalApps.Application) -> None:
        """Launch the selected application."""
        app.launch()
        exit()


class AppLauncherLayout(Gtk.Box):
    """App launcher layout."""
    def __init__(self) -> None:
        super().__init__(spacing=5, orientation=Gtk.Orientation.HORIZONTAL)
        Astal.widget_set_css(self, "min-width: 10cm")

        Astal.widget_set_class_names(self, ["app-launcher"])

        self._input_box = Gtk.Entry(
            placeholder_text="Search for applications.",
            halign=Gtk.Align.FILL,
            valign=Gtk.Align.CENTER
        )

        Astal.widget_set_class_names(self._input_box, ["input-box"])

        layout_box = Gtk.Box(
            halign=Gtk.Align.FILL,
            valign=Gtk.Align.FILL,
            orientation=Gtk.Orientation.VERTICAL,
            spacing=10
        )

        side_box = Gtk.Box(
            valign=Gtk.Align.FILL, 
            orientation=Gtk.Orientation.VERTICAL
        )

        self._list_start = 0
        self._list_end = 10
        self._current_position = 0
        self._current_query = []

        title = Gtk.Label("Applications", angle=90)
        Astal.widget_set_class_names(title, ["title"])

        side_box.pack_end(title, False, False, 0)
        Astal.widget_set_class_names(side_box, ["side-box"])

        layout_box.pack_start(self._input_box, False, False, 0)
        
        scrolled_window = Gtk.ScrolledWindow(halign=Gtk.Align.START,
                                             hexpand=True)

        Astal.widget_set_css(scrolled_window, "min-width: 17cm")

        self._app_finder = AstalApps.Apps()
        self._app_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)

        scrolled_window.add(self._app_list)

        Astal.widget_set_class_names(scrolled_window, ["app-list"])

        layout_box.pack_start(scrolled_window, False, False, 0)

        self.pack_start(side_box, False, False, 0)
        self.pack_end(layout_box, False, False, 0)

        self._input_box.connect("notify::text", self._refresh_app_list,
                                False)
        self._refresh_app_list(None, None, True)

    def _refresh_app_list(self, _, __, load_all_apps: bool) -> None:
        self._list_start = 0
        self._list_end = 10
        self._app_list.foreach(lambda widget, *_: widget.destroy())

        if not load_all_apps:
            to_load = self._app_finder.fuzzy_query(
                self._input_box.get_text()
            )[self._list_start:self._list_end]
            self._current_query = self._app_finder.fuzzy_query(
                self._input_box.get_text()
            )
        else:
            to_load = self._app_finder.get_list()[self._list_start:self._list_end]
            self._current_query = self._app_finder.get_list()

        for app in to_load:
            self._app_list.pack_start(AppButton(app), False, False, 0)

        self._app_list.show_all()

    def redraw_list(self) -> None:
        """Load buttons as the user scrolls."""
        if self._current_position < self._list_end:
            self._current_position += 1
            return None

        self._list_start = self._list_end
        self._list_end += 10

        for app in self._current_query:
            self._app_list.pack_start(AppButton(app), False, False, 0)

        self._app_list.show_all()

    def key_up_handler(self) -> None:
        "Key up handler."
        self._current_position -= 1


class Widget(Astal.Window):
    def __init__(self, monitor: Gdk.Monitor) -> None:
        super().__init__(
            layer=Astal.Layer.OVERLAY,
            gdkmonitor=monitor,
            exclusivity=Astal.Exclusivity.EXCLUSIVE,
            keymode=Astal.Keymode.EXCLUSIVE
        )

        self._app_launcher_layout = AppLauncherLayout()

        self.add(self._app_launcher_layout)

        self.connect("key-press-event", self._key_press_event_handler)

        self.show_all()

    def _key_press_event_handler(self, _, event: Gdk.EventKey) -> None:
        if event.keyval == Gdk.KEY_Escape:
            exit()

        if event.keyval == Gdk.KEY_Down:
            self._app_launcher_layout.redraw_list()

        if event.keyval == Gdk.KEY_Up:
            self._app_launcher_layout.key_up_handler()


def main() -> None:
    app.start_widget(Widget, "appmenu",
                     Path(__file__).parent.resolve(), sys.argv)


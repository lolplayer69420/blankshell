"""App core."""
from typing import Type
from pathlib import Path
import subprocess
import gi
from os import environ

required_namespaces = [("Astal", "3.0"), ("AstalIO", "0.1"), 
                       ("Gtk", "3.0"), ("Gdk", "3.0"), ("GdkPixbuf", "2.0"), 
                       ("Gio", "2.0"), ("GObject", "2.0"), ("AstalNetwork", "0.1"), 
                       ("AstalWp", "0.1"), ("AstalNetwork", "0.1"), 
                       ("AstalTray", "0.1"), ("AstalMpris", "0.1"),
                       ("AstalHyprland", "0.1"), ("AstalNotifd", "0.1"),
                       ("Pango", "1.0"), ("AstalApps", "0.1")]

for namespace in required_namespaces:
    gi.require_version(namespace[0], namespace[1])

from gi.repository import Astal, AstalIO, Gio
DEFAULT_THEME = environ["DEFAULT_THEME"]


class _App(Astal.Application):
    """Generic app class."""
    def __init__(self, widget_class: Type[Astal.Window],
                 instance_name: str, widget_root: Path) -> None:
        super().__init__(instance_name=instance_name)
        self._instance_name = instance_name
        self._widget_class = widget_class
        self._root = widget_root

    def do_astal_application_request(self, msg: str,
                                     connection: Gio.SocketConnection) -> None:
        """astal_application_request handler."""
        split_msg = msg.split(sep=":")

        match split_msg[0]:
            case "switch-theme":
                if len(split_msg) != 2 or not split_msg[1]:
                    AstalIO.write_sock(
                        f"usage: astal -i {self._instance_name} switch-theme:[theme]"
                    )
                    return None
                else:
                    self.apply_scss(
                        str(self._root / "themes" / split_msg[1] / "style.scss")
                    )

    def do_activate(self) -> None:
        """activate handler."""
        self.hold()
        self.apply_scss(self._root / "themes" / DEFAULT_THEME / "style.scss")

        for monitor in self.get_monitors():
            self.add_window(self._widget_class(monitor))

    def apply_scss(self, path: str) -> str:
        """Compile an SCSS file.

        :param path: str - The SCSS file path.
        :return: str - The resulting CSS file path.
        """
        try:
            css_file_path = f"/tmp/{self._instance_name}-style.css"
            subprocess.check_call(["sass", path, css_file_path])
            self.apply_css(str(css_file_path), True) 
        except subprocess.CalledProcessError:
            print("Failed to convert SCSS file!")
            exit(1)


def start_widget(widget_class: Type[Astal.Window], instance_name: str,
                 widget_root: Path, argv: list[str]) -> None:
    """Start a widget.

    :param widget_class: Type[Astal.Window] - The widget.
    :param instance_name: str - The instance name.
    :param css_file_path: str - The CSS file path.
    """
    app = _App(widget_class, instance_name, widget_root)

    try:
        app.acquire_socket()
        app.run(None)
    except Exception as e:
        print(AstalIO.send_message(instance_name, "".join(argv[1:])))


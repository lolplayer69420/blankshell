"""App core."""
from typing import Type
import gi

required_namespaces = [("Astal", "3.0"), ("AstalIO", "0.1"), 
                       ("Gtk", "3.0"), ("Gdk", "3.0"), ("GdkPixbuf", "2.0"), 
                       ("Gio", "2.0"), ("GObject", "2.0"), ("AstalNetwork", "0.1"), 
                       ("AstalWp", "0.1"), ("AstalNetwork", "0.1"), 
                       ("AstalTray", "0.1"), ("AstalMpris", "0.1"),
                       ("AstalHyprland", "0.1"), ("AstalNotifd", "0.1"),
                       ("Pango", "1.0")]

for namespace in required_namespaces:
    gi.require_version(namespace[0], namespace[1])

from gi.repository import Astal, AstalIO, Gio


class _App(Astal.Application):
    """Generic app class."""
    def __init__(self, widget_class: Type[Astal.Window],
                 instance_name: str, css_file_path: str) -> None:
        super().__init__(instance_name=instance_name)
        self._instance_name = instance_name
        self._widget_class = widget_class
        self._css_file_path = css_file_path

    def do_astal_application_request(self, msg: str,
        connection: Gio.SocketConnection) -> None:
        """astal_application_request handler."""
        print(msg)
        AstalIO.write_sock(connection, "hello")

    def do_activate(self) -> None:
        """activate handler."""
        self.hold()
        self.apply_css(self._css_file_path, True)

        for monitor in self.get_monitors():
            self.add_window(self._widget_class(monitor))


def start_widget(widget_class: Type[Astal.Window], instance_name: str,
                 css_file_path: str, argv: list[str]) -> None:
    """Start a widget.

    :param widget_class: Type[Astal.Window] - The widget.
    :param instance_name: str - The instance name.
    :param css_file_path: str - The CSS file path.
    """
    app = _App(widget_class, instance_name, css_file_path)

    try:
        app.acquire_socket()
        app.run(None)
    except Exception as e:
        print(AstalIO.send_message(instance_name, "".join(argv[1:])))


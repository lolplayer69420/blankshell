"""Widget launcher"""

import sys
import importlib
from pathlib import Path
from utils import versions
from os.path import isfile

required_namespaces = [("Astal", "3.0"), ("AstalIO", "0.1"), 
                       ("Gtk", "3.0"), ("Gdk", "3.0"), ("GdkPixbuf", "2.0"), 
                       ("Gio", "2.0"), ("GObject", "2.0"), ("AstalNetwork", "0.1"), 
                       ("AstalWp", "0.1"), ("AstalNetwork", "0.1"), 
                       ("AstalTray", "0.1"), ("AstalMpris", "0.1"),
("AstalHyprland", "0.1"), ("AstalNotifd", "0.1")]

versions.check_versions(required_namespaces)

from gi.repository import Astal, AstalIO, Gio

requested_widget = sys.argv[1]

widget = importlib.import_module(f"{requested_widget}.{requested_widget}")

css_file = str(Path(__file__).parent.resolve() / requested_widget / "style.css")

if not isfile(css_file):
    print(f"{sys.argv[0]}: css file not found for widget {requested_widget}")
    exit(1)


class App(Astal.Application):
    """Widget entry point."""
    def do_astal_application_request(self, msg: str,
                                     conn: Gio.SocketConnection) -> None:
        """request signal handler."""
        print(msg)
        Astal.write_sock(conn, "hello")

    def do_activate(self) -> None:
        """activate signal handler."""
        self.hold()
        self.apply_css(css_file, True)

        # TODO: Implementar una forma de saber si hay que mostrar un widget en todas las pantallas o no

        for monitor in self.get_monitors():
            self.add_window(widget.Widget(monitor))


app = App(instance_name=requested_widget)

if __name__ == "__main__":
    try:
        print(app.acquire_socket())
        app.run(None)
    except Exception as e:
        print(AstalIO.send_message(requested_widget, "".join(sys.argv[1])))


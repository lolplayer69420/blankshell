"""App core."""
#TODO: Arreglar los docstrings de este archivo.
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
CURRENT_THEME_FILE_PATH = "/tmp/current_theme"


class _App(Astal.Application):
    """Generic astal widget class, this class will initialize a widget.

    :method __init__: None - The constructor for this class.
    :method do_astal_application_request: None - A request handler. This method
    handles all the requests comming from the `astal -i` command or from other
    widgets.
    :method do_activate: None - This method handles the activate signal, once
    that signal arrives it will show the widget on screen.
    """
    def __init__(self, widget_class: Type[Astal.Window],
                 instance_name: str, widget_root: Path) -> None:
        """Generic astal widget constructor.

        :param widget_class: Type[Astal.Window] - A class inherited from 
        Astal.Window that represents the widget to be shown.
        :param instance_name: str - The instance name for this widget.
        :param widget_root: pathlib.Path - An object representing the root path of
        the widget.
        """
        super().__init__(instance_name=instance_name)
        self._instance_name = instance_name
        self._widget_class = widget_class
        self._root = widget_root

    def do_astal_application_request(self, msg: str,
                                     connection: Gio.SocketConnection) -> None:
        """Astal widget request handler.

        :param msg: str - The received message.
        :param connection: Gio.SocketConnection - A socket to respond to the
        request.
        """
        split_msg = msg.split(sep=":")

        match split_msg[0]:
            case "switch-theme":
                if len(split_msg) != 2 or not split_msg[1]:
                    AstalIO.write_sock(
                        connection,
                        f"usage: astal -i {self._instance_name}"
                         " switch-theme:[theme]",
                        None
                    )
                    return None
                else:
                    self.apply_scss(
                        str(self._root / "themes" / split_msg[1] / "style.scss")
                    )

                    AstalIO.write_sock(
                        connection, "done", None
                    )

            case _:
                AstalIO.write_sock(
                    connection,
                    f"{self._instance_name}: unknown request: {split_msg[0]}"
                )
                return None

    def do_activate(self) -> None:
        """activate handler."""
        self.hold()

        if not Path(CURRENT_THEME_FILE_PATH).is_file():
            self.apply_scss(
                self._root / "themes" / DEFAULT_THEME / "style.scss"
            )
        else:
            with open(CURRENT_THEME_FILE_PATH, "r",
                      encoding="utf-8") as current_theme_file:
                current_theme = current_theme_file.readline().strip("\n")
                self.apply_scss(
                    self._root / "themes" / current_theme / "style.scss"
                )

        for monitor in self.get_monitors():
            self.add_window(self._widget_class(monitor))

    def apply_scss(self, path: str) -> str:
        """Compile an SCSS file.

        :param path: str - The SCSS file path.
        :return: str - The resulting CSS file path.
        """
        try:
            css_file_path = f"/tmp/{self._instance_name}-style.css"
            subprocess.check_output(["sass", path, css_file_path],
                                    stderr=subprocess.STDOUT)
            self.apply_css(str(css_file_path), True) 
        except subprocess.CalledProcessError as err:
            sass_error_msg = err.output.decode("utf-8")
            raise RuntimeError(f"Failed to convert SCSS file: {sass_error_msg}")


def start_widget(widget_class: Type[Astal.Window], instance_name: str,
                 widget_root: Path, argv: list[str] ) -> None:
    """Start a widget.

    :param widget_class: Type[Astal.Window] - The widget.
    :param instance_name: str - The instance name.
    :param widget_root: pathlib.Path - An object representing the widget root path.
    """
    app = _App(widget_class, instance_name, widget_root)

    try:
        app.acquire_socket()
        app.run(None)
    except Exception as e:
        #TODO: Lanzar la excepcion otra vez.
        print(AstalIO.send_message(instance_name, "".join(argv[1:])))


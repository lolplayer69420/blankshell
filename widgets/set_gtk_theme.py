"""Set GTK theme."""

from sys import argv
import subprocess

#TODO: Añadir catppuccin-latte
AVAILABLE_THEMES = {"oxocarbon": "Adwaita-dark", "catppuccin-latte": "Adwaita"}

subprocess.check_call(["gsettings", "set", "org.gnome.desktop.interface",
                       "gtk-theme", AVAILABLE_THEMES[argv[1]]])


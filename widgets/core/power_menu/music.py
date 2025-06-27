"""Music controls."""

from gi.repository import (
    AstalMpris as Mpris,
    GObject,
    Astal,
    Gtk
)

from textwrap import shorten
from pathlib import Path


class PlayStopButton(Gtk.Button):
    """Play-stop button class.

    :method __init__: None - The constructor for this class, takes an
    Mpris.Player object as first parameter.
    """
    def __init__(self, player: Mpris.Player) -> None:
        """Play-stop button constructor.

        :param player: Mpris.Player - The player object.
        """
        super().__init__()
        Astal.widget_set_class_names(self, ["playback-control-buttons",
                                            "pause-button"])

        try:
            self._player = player
            self.connect("clicked", self._on_clicked)
            self._player.bind_property("can-pause", self, "sensitive",
                                       GObject.BindingFlags.SYNC_CREATE)
            self._player.connect("notify::playback-status",
                                 self._set_button_label)
            self._set_button_label()
        except AttributeError as err:
            self.set_label('\ue034')
            self.set_sensitive(False)

    def _set_button_label(self, *_) -> None:
        """Set the button label depending of the playback status."""
        status = self._player.get_playback_status()

        if status == Mpris.PlaybackStatus.PLAYING:
            self.set_label('\ue034')
        else:
            self.set_label('\ue037')

    def _on_clicked(self, *_) -> None:
        """clicked signal handler."""
        self._player.play_pause()


class TimeIndicator(Gtk.Box):
    """Time Indicator class.

    :method __init__: None - The constructor for this class. Takes an
    Mpris.Player object as its first parameter.
    """
    def __init__(self, player: Mpris.Player) -> None:
        """Time Indicator constructor.

        :param player: Mpris.Player - The player object.
        """
        super().__init__()
        Astal.widget_set_class_names(self, ["time-indicator"])
        Astal.widget_set_css(self, "margin: 7px 0px")
        self._player = player
        self._slider = Astal.Slider(hexpand=True)
        self._elapsed_time = Gtk.Label()
        self._total_time = Gtk.Label()

        def set_song_position(*_):
            self._player.set_position(
                self._slider.get_value() * self._player.get_length()
            )
            self._refresh_widget()

        self._slider.connect(
            "dragged",
            set_song_position
        )

        Astal.widget_set_class_names(self._slider, ["slider"])
        Astal.widget_set_class_names(self._elapsed_time, ["time-labels"])
        Astal.widget_set_class_names(self._total_time, ["time-labels"])
        Astal.widget_set_css(self._elapsed_time, "margin-right: 10px")
        Astal.widget_set_css(self._total_time, "margin-left: 10px")

        self.pack_start(self._elapsed_time, False, False, 0)
        self.pack_start(self._slider, False, False, 0)
        self.pack_start(self._total_time, False, False, 0)

        def _refresh_widget_wrapper(*_) -> None:
            # :skull:
            if self._player.get_playback_status() == Mpris.PlaybackStatus.PLAYING:
                self._refresh_widget()

        try:
            self._player.connect("notify::position", _refresh_widget_wrapper)
            self._refresh_widget()
        except AttributeError:
            self._total_time.set_label("00:00")
            self._elapsed_time.set_label("00:00")
            self._slider.set_value(0)
            self._slider.set_sensitive(False)

    def _refresh_widget(self, *_) -> None:
        """Refresh the widget."""
        total_song_length = self._player.get_length()
        elapsed_song_time = self._player.get_position()
        song_progress = elapsed_song_time / total_song_length

        total_length_minutes = str(int(total_song_length // 60)).zfill(2)
        total_length_seconds = str(int(total_song_length % 60)).zfill(2)
        elapsed_time_minutes = str(int(elapsed_song_time // 60)).zfill(2)
        elapsed_time_seconds = str(int(elapsed_song_time % 60)).zfill(2)

        self._slider.set_value(song_progress)
        self._total_time.set_label(
            f"{total_length_minutes}:{total_length_seconds}"
        )
        self._elapsed_time.set_label(
            f"{elapsed_time_minutes}:{elapsed_time_seconds}"
        )


class MusicWidget(Gtk.Grid):
    """Music control widget class.

    :method __init__: None - The constructor for this class.
    """
    def __init__(self) -> None:
        """Music control widget constructor."""
        super().__init__(column_spacing=0)
        Astal.widget_set_class_names(self, ["music-controls"])

        self._mpris_singleton = Mpris.Mpris.get_default()
        self._players = self._mpris_singleton.get_players()

        def _refresh_player_list(*_) -> None:
            self._players = self._mpris_singleton.get_players()
            self._players[0].connect("notify::cover-art", self._set_cover_art)
            self._create_widget(self._players[0])

        self._mpris_singleton.connect(
            "notify::players",
            _refresh_player_list
        )

        self._current_player = 0
        self._cover_art = Gtk.Box(halign=Gtk.Align.START, 
                                  orientation=Gtk.Orientation.VERTICAL)

        if self._players:
            self._players[0].connect("notify::cover-art", self._set_cover_art)
            self._create_widget(self._players[0])
        else:
            self._create_widget(None)

    def _set_cover_art(self, *_) -> None:
        """Set the song cover art."""
        current_player = self._players[self._current_player]

        Astal.widget_set_css(
            self._cover_art,
            f'background-image: url("{current_player.get_cover_art()}")'
        )

    def _set_player(self) -> None:
        """Set the current player"""
        try:
            self._players[self._current_player].connect(
                "notify::cover-art",
                self._set_cover_art
            )
        except IndexError:
            return None

        self.forall(lambda widget: widget.destroy())
        self._cover_art = Gtk.Box(hexpand=False, halign=Gtk.Align.START)
        self._create_widget(self._players[self._current_player])
        self.show_all()

    def _set_previous_player(self, *_) -> None:
        """Set the previous player."""
        self._current_player -= 1
        self._set_player()

    def _set_next_player(self, *_) -> None:
        """Set the next player."""
        self._current_player += 1
        self._set_player()

    def _create_widget(self, player: Mpris.Player) -> None:
        """Creates the widget.

        :param player: Mpris.Player - The player object.
        """
        previous_player_button = Gtk.Button("\ue5cb")
        next_player_button = Gtk.Button("\ue5cc")
        previous_player_button.connect("clicked", self._set_previous_player)
        next_player_button.connect("clicked", self._set_next_player)

        if len(self._players) == 1:
            previous_player_button.set_sensitive(False)
            next_player_button.set_sensitive(False)

        player_selection_buttons = Gtk.Box(spacing=5)

        Astal.widget_set_class_names(previous_player_button,
                                     ["player-select-buttons"])
        Astal.widget_set_class_names(next_player_button,
                                     ["player-select-buttons"])
        
        player_selection_buttons.pack_start(previous_player_button, False,
                                            False, 0)
        player_selection_buttons.pack_start(next_player_button, False, False,
                                            0)

        time_indicator = TimeIndicator(player)
        pause_button = PlayStopButton(player)

        previous_button = Gtk.Button("\ue045")
        next_button = Gtk.Button("\ue044")
        previous_button.connect("clicked", lambda *_: player.previous())
        next_button.connect("clicked", lambda *_: player.next())

        artist_label = Gtk.Label(halign=Gtk.Align.START)
        title_label = Gtk.Label(halign=Gtk.Align.START)

        title_and_artist = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,
                                   halign=Gtk.Align.START,
                                   valign=Gtk.Align.START)
        title_and_artist.pack_start(title_label, False, False, 0)
        title_and_artist.pack_start(artist_label, False, False, 0)

        song_info = Gtk.Box(halign=Gtk.Align.START,
                            valign=Gtk.Align.START)
        Astal.widget_set_class_names(song_info, ["song-info"])

        song_info.pack_start(self._cover_art, False, False, 0)
        song_info.pack_start(title_and_artist, False, False, 0)

        Astal.widget_set_class_names(previous_button, ["playback-control-buttons"])
        Astal.widget_set_class_names(next_button, ["playback-control-buttons"])
        Astal.widget_set_class_names(artist_label, ["artist"])
        Astal.widget_set_class_names(title_label, ["title"])
        Astal.widget_set_class_names(self._cover_art, ["song-cover"])
        Astal.widget_set_css(title_and_artist, "margin-left: 12px")

        try:
            Astal.widget_set_css(
                self._cover_art, 
                f'background-image: url("{player.get_art_url()}")'
            )

            player.bind_property("can-go-previous", previous_button, "sensitive",
                                 GObject.BindingFlags.SYNC_CREATE)
            player.bind_property("can-go-next", next_button, "sensitive",
                                 GObject.BindingFlags.SYNC_CREATE)
            player.bind_property(
                "artist", artist_label, "label",
                GObject.BindingFlags.SYNC_CREATE,
                lambda _, text: shorten(text, 50, placeholder="...")
            )
            player.bind_property(
                "title", title_label, "label",
                GObject.BindingFlags.SYNC_CREATE,
                lambda _, text: shorten(text, 50, placeholder="...")
            )
        except AttributeError:
            default_music_img = str(Path(__file__).parent.parent.resolve()
                                    / "common" / "music.png")
            print(default_music_img)
            previous_button.set_sensitive(False)
            next_button.set_sensitive(False)

            Astal.widget_set_css(
                self._cover_art,
                f'background-image: url("{str(default_music_img)}")'
            )

            title_label.set_label("Nothing's Playing!")

        Astal.widget_set_css(previous_button, "padding: 0px 8px")
        Astal.widget_set_css(pause_button, "padding: 0px 8px")
        Astal.widget_set_css(next_button, "padding: 0px 8px")

        playback_control_buttons = Gtk.Box(spacing=6)
        playback_control_buttons.pack_start(previous_button, False, False, 0)
        playback_control_buttons.pack_start(pause_button, False, False, 0)
        playback_control_buttons.pack_start(next_button, False, False, 0)
        Astal.widget_set_css(playback_control_buttons, "margin-left: -3px")

        control_buttons = Gtk.Box(spacing=400)
        control_buttons.pack_start(playback_control_buttons, False, False,
                                   0)
        control_buttons.pack_start(player_selection_buttons, False, False,
                                   0)

        self.attach(song_info, 0, 0, 1, 1)

        controls = Gtk.Box(spacing=0, orientation=Gtk.Orientation.VERTICAL,
                           hexpand=True)
        Astal.widget_set_class_names(controls, ["control-box"])

        controls.pack_start(time_indicator, False, False, 0)
        controls.pack_end(control_buttons, False, False, 0)

        self.attach_next_to(controls, song_info, Gtk.PositionType.BOTTOM,
                            1, 1)

        self.queue_draw()


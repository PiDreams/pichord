from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.audio import soundfont
from app.audio.chords import describe, midi_of
from app.audio.engine import AudioError
from app.audio.patches import step_patch
from app.context import AppContext
from app.input.hotkeys import bindings as keyboard_bindings
from app.input.keymap import PAD_IDS, PAD_ROWS
from app.library.validation import ValidationError
from app.storage.settings import ENGINE_VOICES
from app.ui.widgets import (
    KeyCaptureDialog,
    Panel,
    ScreenHeader,
    SoundPickerDialog,
    button,
    label,
    truncate,
)

PAGE_SHAPES = ("●", "■", "▲")


class PadButton(QPushButton):
    def __init__(self, key_id: str, parent=None):
        super().__init__("", parent)
        self.key_id = key_id
        self.setObjectName("Pad")
        self.setMinimumSize(94, 96)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("assigned", False)
        self.setProperty("selected", False)
        self.setProperty("looping", False)
        inner = QVBoxLayout(self)
        inner.setContentsMargins(8, 12, 8, 12)
        inner.setSpacing(4)
        self.key_label = QLabel(key_id)
        self.key_label.setObjectName("PadKey")
        self.name_label = QLabel("No sound")
        self.name_label.setObjectName("PadName")
        for child in (self.key_label, self.name_label):
            child.setAlignment(Qt.AlignCenter)
            child.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        inner.addStretch(1)
        inner.addWidget(self.key_label)
        inner.addWidget(self.name_label)
        inner.addStretch(1)

    def show_state(
        self,
        sample_name: str | None,
        shortcut: str = "",
        selected: bool = False,
        looping: bool = False,
    ) -> None:
        assigned = sample_name is not None
        key_hint = f"Computer key: {shortcut.upper()}" if shortcut else "No computer key"
        loop_hint = "Looping" if looping else "Not looping"
        key_text = f"{self.key_id}{'  ↻' if looping else ''}"
        name_text = truncate(sample_name, 16) if assigned else "No sound"
        if self.key_label.text() != key_text:
            self.key_label.setText(key_text)
        if self.name_label.text() != name_text:
            self.name_label.setText(name_text)
        self.setToolTip(f"{sample_name or 'No sound assigned'}\n{loop_hint}\n{key_hint}")
        changed = (
            self.property("assigned") != assigned
            or self.property("selected") != selected
            or self.property("looping") != looping
        )
        if changed:
            self.setProperty("assigned", assigned)
            self.setProperty("selected", selected)
            self.setProperty("looping", looping)
            for widget in (self, self.key_label, self.name_label):
                widget.style().unpolish(widget)
                widget.style().polish(widget)


class HomeScreen(QWidget):
    message = Signal(str)
    keyboard_changed = Signal()

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context
        self.pads: dict[str, PadButton] = {}
        self.names: dict[str, str | None] = {pad_id: None for pad_id in PAD_IDS}
        self.bindings = keyboard_bindings(context.settings.get("keyboard_map"))
        self.selected = PAD_IDS[0]
        self.track_page = 0
        self.setFocusPolicy(Qt.StrongFocus)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 16)
        layout.setSpacing(10)

        header_row = QHBoxLayout()
        header_row.addWidget(ScreenHeader("Play", "Press a pad, or press 1 to 8"))
        header_row.addStretch(1)
        self.audio_badge = label("Audio starting", "Badge")
        header_row.addWidget(self.audio_badge, alignment=Qt.AlignTop)
        layout.addLayout(header_row)

        self.notice = label("", "Warn")
        self.notice.hide()
        layout.addWidget(self.notice)

        screen = Panel()
        screen.setObjectName("OledScreen")
        screen_layout = QVBoxLayout(screen)
        screen_layout.setContentsMargins(18, 12, 18, 14)
        screen_layout.setSpacing(8)

        chord_head = QHBoxLayout()
        chord_head.setSpacing(8)
        chord_head.addWidget(label("CHORD", "OledText"))
        chord_head.addStretch(1)
        self.selection_label = label(f"{self.selected.upper()} SELECTED", "OledText")
        chord_head.addWidget(self.selection_label)
        screen_layout.addLayout(chord_head)
        self.chord_name = label("—", "OledChord")
        screen_layout.addWidget(self.chord_name)
        self.chord_notes = label("PLAY A PAD TO SEE THE CHORD", "OledNotes")
        screen_layout.addWidget(self.chord_notes)

        patch_row = QHBoxLayout()
        patch_row.setSpacing(6)
        back_patch = button("◀")
        back_patch.setObjectName("PatchStep")
        back_patch.setFixedWidth(46)
        back_patch.clicked.connect(lambda: self.change_patch(-1))
        patch_row.addWidget(back_patch)
        self.patch_label = label("", "PatchName")
        self.patch_label.setAlignment(Qt.AlignCenter)
        patch_row.addWidget(self.patch_label, 1)
        next_patch = button("▶")
        next_patch.setObjectName("PatchStep")
        next_patch.setFixedWidth(46)
        next_patch.clicked.connect(lambda: self.change_patch(1))
        patch_row.addWidget(next_patch)
        screen_layout.addLayout(patch_row)

        tab_row = QHBoxLayout()
        tab_row.setSpacing(6)
        self.tab_group = QButtonGroup(self)
        self.tab_group.setExclusive(True)
        self.tabs: list[QPushButton] = []
        for index, (title, tint) in enumerate((("LOOPS", "loops"), ("KEY", "key"), ("SOUND", "sound"))):
            tab = button(title)
            tab.setObjectName("ScreenTab")
            tab.setProperty("tint", tint)
            tab.setCheckable(True)
            tab.clicked.connect(lambda checked=False, page=index: self.show_tab(page))
            self.tab_group.addButton(tab, index)
            tab_row.addWidget(tab, 1)
            self.tabs.append(tab)
            if index == 0:
                tab.setChecked(True)
        screen_layout.addLayout(tab_row)

        self.pages = QStackedWidget()
        self.pages.setMinimumHeight(146)
        self.pages.addWidget(self._build_loops_page())
        self.pages.addWidget(self._build_key_page())
        self.pages.addWidget(self._build_sound_page())
        screen_layout.addWidget(self.pages)
        layout.addWidget(screen)

        board = Panel()
        grid = QGridLayout(board)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.setSpacing(6)
        for row_index, row in enumerate(PAD_ROWS):
            span = 6 // len(row)
            for column_index, key_id in enumerate(row):
                pad = PadButton(key_id)
                pad.clicked.connect(lambda checked=False, identifier=key_id: self.press_pad(identifier))
                grid.addWidget(pad, row_index, column_index * span, 1, span)
                self.pads[key_id] = pad
        layout.addWidget(board, 1)

        layout.addWidget(
            label("Tap a pad to choose it, then change its loop, key or sound above. Esc stops everything.", "Subtle")
        )

        footer = Panel()
        footer_row = QHBoxLayout(footer)
        footer_row.setContentsMargins(16, 10, 16, 10)
        footer_row.setSpacing(10)
        self.now_playing = label("Nothing playing", "Value")
        footer_row.addWidget(self.now_playing, 1)
        footer_row.addWidget(label("Volume", "Subtle"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(130)
        self.volume.valueChanged.connect(self.volume_changed)
        footer_row.addWidget(self.volume)
        layout.addWidget(footer)

        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._refresh_live)
        self._timer.start()

        self._footer = QTimer(self)
        self._footer.setSingleShot(True)
        self._footer.setInterval(1400)
        self._footer.timeout.connect(self._settle_footer)

    def _build_loops_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)
        self.track_state: list[QWidget] = []
        self.track_name: list[QWidget] = []
        for index in range(2):
            row = QFrame()
            row.setObjectName("OledTrack")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(12, 7, 12, 7)
            row_layout.setSpacing(10)
            row_layout.addWidget(label(f"TRACK {index + 1}", "OledText"))
            name = label("—", "OledValue")
            name.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            row_layout.addWidget(name, 1)
            state = label("EMPTY", "OledText")
            state.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            state.setMinimumWidth(70)
            state.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
            row_layout.addWidget(state)
            self.track_state.append(state)
            self.track_name.append(name)
            page_layout.addWidget(row)
        pager = QHBoxLayout()
        pager.setSpacing(6)
        self.track_page_label = label("", "OledText")
        pager.addWidget(self.track_page_label)
        pager.addStretch(1)
        back = button("◀")
        back.clicked.connect(lambda: self.page_tracks(-1))
        pager.addWidget(back)
        forward = button("▶")
        forward.clicked.connect(lambda: self.page_tracks(1))
        pager.addWidget(forward)
        page_layout.addLayout(pager)
        actions = QHBoxLayout()
        actions.setSpacing(6)
        self.loop_button = button("Loop")
        self.loop_button.setCheckable(True)
        self.loop_button.clicked.connect(self.toggle_loop)
        actions.addWidget(self.loop_button)
        stop = button("Stop all")
        stop.clicked.connect(self.stop_all)
        actions.addWidget(stop)
        actions.addStretch(1)
        page_layout.addLayout(actions)
        return page

    def _build_key_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)
        self.key_info = label("", "OledValue")
        page_layout.addWidget(self.key_info)
        page_layout.addWidget(label("THE KEY THAT PLAYS THIS PAD ON A COMPUTER", "OledText"))
        row = QHBoxLayout()
        set_key = button("Set key")
        set_key.clicked.connect(self.edit_key)
        row.addWidget(set_key)
        row.addStretch(1)
        page_layout.addLayout(row)
        page_layout.addStretch(1)
        return page

    def _build_sound_page(self) -> QWidget:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(6)
        self.sound_info = label("", "OledValue")
        page_layout.addWidget(self.sound_info)
        self.engine_info = label("", "OledText")
        page_layout.addWidget(self.engine_info)
        page_layout.addWidget(label("THE SOUND THIS PAD PLAYS", "OledText"))
        row = QHBoxLayout()
        choose = button("Change sound")
        choose.clicked.connect(self.change_sound)
        row.addWidget(choose)
        row.addStretch(1)
        page_layout.addLayout(row)
        page_layout.addStretch(1)
        return page

    def show_tab(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        self._refresh_live()

    def select_pad(self, key_id: str) -> None:
        if key_id not in self.pads:
            return
        self.selected = key_id
        self._refresh_live()

    def change_patch(self, step: int) -> None:
        voice, preset, name = step_patch(self._voice(), self._instrument(), step)
        self.context.settings.set("engine_voice", voice)
        self.context.settings.set("soundfont_preset", preset)
        self.context.settings.save()
        self.refresh()
        self.trigger_pad(self.selected)
        self.message.emit(f"{name} selected.")

    def press_pad(self, key_id: str) -> None:
        if key_id not in self.pads:
            return
        self.select_pad(key_id)
        self.trigger_pad(key_id)

    def page_tracks(self, step: int) -> None:
        pages = self._track_pages()
        self.track_page = min(max(0, self.track_page + step), max(0, pages - 1))
        self._refresh_live()

    def _voice(self) -> str:
        value = str(self.context.settings.get("engine_voice") or "samples")
        return value if value in ENGINE_VOICES else "samples"

    def _instrument(self) -> int:
        return int(self.context.settings.get("soundfont_preset") or 0)

    def _soundfont(self) -> str:
        return str(self.context.settings.get("soundfont") or "")

    def _voice_label(self) -> str:
        voice = self._voice()
        if voice != "SoundFont":
            return voice
        preset = self._instrument()
        if 0 <= preset < len(soundfont.INSTRUMENTS):
            return soundfont.INSTRUMENTS[preset][0]
        return "SoundFont"

    def _looping_pads(self) -> list[str]:
        looping = self.context.engine.looping_keys
        return [pad_id for pad_id in PAD_IDS if pad_id in looping]

    def _track_pages(self) -> int:
        return max(1, (len(self._looping_pads()) + 1) // 2)

    def change_sound(self) -> None:
        samples = self.context.library.list()
        if not samples:
            self.message.emit("Import sounds in the library first.")
            return
        dialog = SoundPickerDialog(
            self.selected,
            samples,
            self.context.keymap.sample_for(self.selected),
            self,
        )
        if dialog.exec() != QDialog.Accepted:
            return
        sample_id = dialog.sample_id()
        try:
            self.context.keymap.assign(self.selected, sample_id)
        except ValidationError as exc:
            self.message.emit(exc.message)
            return
        self.refresh()
        if sample_id is None:
            self.message.emit(f"{self.selected} has no sound.")
            return
        sample = self.context.library.get(sample_id)
        name = sample.name if sample is not None else "that sound"
        self.message.emit(f"{self.selected} now plays {name}.")

    def edit_key(self) -> None:
        dialog = KeyCaptureDialog(self.selected, self.bindings.get(self.selected, ""), self)
        if dialog.exec() != QDialog.Accepted:
            return
        mapping = dict(self.bindings)
        previous = self.bindings.get(self.selected, "")
        key = dialog.key
        if key:
            for other, bound in list(self.bindings.items()):
                if other != self.selected and bound == key:
                    mapping[other] = previous
        mapping[self.selected] = key
        self.context.settings.set("keyboard_map", mapping)
        self.context.settings.save()
        self.bindings = keyboard_bindings(mapping)
        self.refresh()
        self.keyboard_changed.emit()
        if key:
            self.message.emit(f"{self.selected} plays on {key.upper()}.")
        else:
            self.message.emit(f"{self.selected} has no computer key.")

    def toggle_loop(self) -> None:
        key_id = self.selected
        if key_id in self.context.engine.looping_keys:
            self.context.engine.stop(key_id)
            self.message.emit(f"{key_id} stopped.")
            self._refresh_live()
            return
        assignment = self.context.keymap.load().get(key_id)
        volume = assignment.volume if assignment is not None else 1.0
        voice = self._voice()
        if voice == "samples":
            if assignment is None or not assignment.sample_id:
                self.message.emit(f"{key_id} has no sound yet. Choose one first.")
                self._refresh_live()
                return
            sample = self.context.library.get(assignment.sample_id)
            if sample is None:
                self.message.emit(f"The sound on {key_id} is missing from the library.")
                self._refresh_live()
                return
            try:
                self.context.engine.trigger(
                    key_id,
                    sample.path(self.context.paths),
                    volume,
                    loop=True,
                )
            except AudioError as exc:
                self.message.emit(exc.message)
                self._refresh_live()
                return
            name = sample.name
        else:
            midi = midi_of(key_id)
            if midi is None:
                self.message.emit(f"{key_id} has no pitch to play.")
                return
            try:
                self.context.engine.play_note(
                    key_id,
                    voice,
                    midi,
                    volume,
                    loop=True,
                    preset=self._instrument(),
                    soundfont_path=self._soundfont(),
                )
            except AudioError as exc:
                self.message.emit(exc.message)
                self._refresh_live()
                return
            name = self._voice_label()
        self.message.emit(f"{key_id} is looping.")
        self.now_playing.setText(f"{key_id}   ·   {name}")
        self._footer.start()
        self._refresh_live()

    def trigger_pad(self, key_id: str) -> None:
        voice = self._voice()
        assignment = self.context.keymap.load().get(key_id)
        volume = assignment.volume if assignment is not None else 1.0
        if voice != "samples":
            midi = midi_of(key_id)
            if midi is None:
                self.message.emit(f"{key_id} has no pitch to play.")
                return
            try:
                self.context.engine.play_note(
                    key_id,
                    voice,
                    midi,
                    volume,
                    preset=self._instrument(),
                    soundfont_path=self._soundfont(),
                )
            except AudioError as exc:
                self.message.emit(exc.message)
                return
            self.now_playing.setText(f"{key_id}   ·   {self._voice_label()}")
            self._footer.start()
            self._refresh_live()
            return
        if assignment is None or not assignment.sample_id:
            self.message.emit(f"{key_id} has no sound yet. Assign one from the library.")
            return
        sample = self.context.library.get(assignment.sample_id)
        if sample is None:
            self.message.emit(f"The sound on {key_id} is missing from the library.")
            return
        try:
            self.context.engine.trigger(key_id, sample.path(self.context.paths), volume)
        except AudioError as exc:
            self.message.emit(exc.message)
            return
        self.now_playing.setText(f"{key_id}   ·   {sample.name}")
        self._footer.start()
        self._refresh_live()

    def stop_all(self) -> None:
        self.context.engine.stop_all()
        self._footer.stop()
        self.now_playing.setText("Nothing playing")
        self.track_page = 0
        self._refresh_live()

    def _settle_footer(self) -> None:
        loops = len(self._looping_pads())
        if loops > 1:
            self.now_playing.setText(f"{loops} loops running")
        elif loops == 1:
            self.now_playing.setText("1 loop running")
        else:
            self.now_playing.setText("Nothing playing")

    def volume_changed(self, value: int) -> None:
        level = value / 100.0
        self.context.engine.set_master_volume(level)
        self.context.settings.set("master_volume", level)

    def _refresh_live(self) -> None:
        looping = self._looping_pads()
        pages = max(1, (len(looping) + 1) // 2)
        self.track_page = min(self.track_page, pages - 1)
        visible = looping[self.track_page * 2 : self.track_page * 2 + 2]
        for index in range(2):
            if index < len(visible):
                pad_id = visible[index]
                self.track_state[index].setText("PLAYING")
                self.track_name[index].setText(f"{pad_id}  ·  {self.names.get(pad_id) or ''}".strip().upper())
            else:
                self.track_name[index].setText("—")
                self.track_state[index].setText("EMPTY")
        shape = PAGE_SHAPES[self.track_page % len(PAGE_SHAPES)]
        self.track_page_label.setText(f"{shape}  {self.track_page + 1}/{pages}")

        sounding = [key for key in self.context.engine.active_keys if key in PAD_IDS]
        chord = describe(sounding)
        if chord.notes:
            self.chord_name.setText(chord.label)
            self.chord_notes.setText("  ·  ".join(chord.notes).upper())
        else:
            self.chord_name.setText("—")
            self.chord_notes.setText("PLAY A PAD TO SEE THE CHORD")

        for key_id, pad in self.pads.items():
            pad.show_state(
                self.names.get(key_id),
                self.bindings.get(key_id, ""),
                key_id == self.selected,
                key_id in self.context.engine.looping_keys,
            )
        self.selection_label.setText(f"{self.selected.upper()} SELECTED")
        key = self.bindings.get(self.selected, "")
        self.key_info.setText(f"{self.selected.upper()}   ·   {key.upper() if key else 'NO KEY'}")
        self.sound_info.setText(
            f"{self.selected.upper()}   ·   {(self.names.get(self.selected) or 'no sound').upper()}"
        )
        self.engine_info.setText(f"ENGINE   ·   {self._voice_label().upper()}")
        self.patch_label.setText(self._voice_label().upper())
        self.loop_button.blockSignals(True)
        self.loop_button.setChecked(self.selected in self.context.engine.looping_keys)
        self.loop_button.blockSignals(False)
        if not self._footer.isActive():
            self._settle_footer()

    def refresh(self) -> None:
        assignments = self.context.keymap.load()
        self.bindings = keyboard_bindings(self.context.settings.get("keyboard_map"))
        voice = self._voice()
        label_text = self._voice_label()
        for key_id in PAD_IDS:
            assignment = assignments.get(key_id)
            name = None
            if voice != "samples":
                name = label_text
            elif assignment is not None and assignment.sample_id:
                sample = self.context.library.get(assignment.sample_id)
                name = sample.name if sample is not None else "Missing sample"
            self.names[key_id] = name
        self.volume.blockSignals(True)
        self.volume.setValue(int(round(float(self.context.settings.get("master_volume")) * 100)))
        self.volume.blockSignals(False)
        engine = self.context.engine
        if engine.available:
            self.audio_badge.setText(f"Audio ready · {engine.sample_rate} Hz")
            self.notice.hide()
        else:
            self.audio_badge.setText("Audio unavailable")
            self.notice.setText(engine.last_error or "No audio output device was found.")
            self.notice.show()
        self._refresh_live()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()
        self.setFocus()

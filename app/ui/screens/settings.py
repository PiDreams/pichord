from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.audio import soundfont
from app.audio.effects import EFFECTS
from app.audio.synth import clean_params as synth_params
from app.config import ORG_NAME, VERSION
from app.context import AppContext
from app.formatting import format_size
from app.input.hotkeys import bindings as keyboard_bindings
from app.input.keymap import PAD_KEYS, PAD_ROWS
from app.sharing.client import SharingClient, SharingError
from app.sharing.urls import normalise_service_url
from app.storage.settings import ENGINE_VOICES, THEMES
from app.ui.widgets import KeyCaptureDialog, Panel, ScreenHeader, button, confirm, info, label, warn

THEME_LABELS = {"mocha": "Mocha", "mist": "Mist blue", "midnight": "Midnight"}


class SettingsScreen(QWidget):
    message = Signal(str)
    theme_changed = Signal(str)
    settings_saved = Signal()

    def __init__(self, context: AppContext, parent=None):
        super().__init__(parent)
        self.context = context

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        layout.addWidget(ScreenHeader("Settings", "Sound, appearance, sharing and storage"))

        sound = Panel()
        sound_layout = QVBoxLayout(sound)
        sound_layout.setContentsMargins(18, 16, 18, 16)
        sound_layout.setSpacing(10)
        sound_layout.addWidget(label("Sound", "Section"))
        volume_row = QHBoxLayout()
        volume_row.addWidget(label("Master volume", "Subtle"))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.valueChanged.connect(self._volume_changed)
        volume_row.addWidget(self.volume, 1)
        self.volume_value = label("80%", "Value")
        volume_row.addWidget(self.volume_value)
        sound_layout.addLayout(volume_row)
        voice_row = QHBoxLayout()
        voice_row.addWidget(label("Sound engine", "Subtle"))
        self.voice_box = QComboBox()
        titles = {
            "samples": "Sample pads",
            "SoundFont": "FluidSynth SoundFont",
            "FM Piano": "FM piano",
            "FM Bell": "FM bell",
        }
        for name in ENGINE_VOICES:
            self.voice_box.addItem(titles.get(name, name), name)
        voice_row.addWidget(self.voice_box, 1)
        sound_layout.addLayout(voice_row)
        font_row = QHBoxLayout()
        font_row.addWidget(label("SoundFont", "Subtle"))
        self.font_field = QLineEdit()
        self.font_field.setPlaceholderText("Path to an .sf2 file, empty for assets/soundfonts")
        font_row.addWidget(self.font_field, 1)
        sound_layout.addLayout(font_row)
        instrument_row = QHBoxLayout()
        instrument_row.addWidget(label("Synth", "Subtle"))
        self.instrument_box = QComboBox()
        for index, (name, _program) in enumerate(soundfont.INSTRUMENTS):
            self.instrument_box.addItem(name, index)
        instrument_row.addWidget(self.instrument_box, 1)
        sound_layout.addLayout(instrument_row)
        self.font_status = label("", "Subtle")
        sound_layout.addWidget(self.font_status)
        self.audio_info = label("", "Subtle")
        sound_layout.addWidget(self.audio_info)
        layout.addWidget(sound)

        effects = Panel()
        effects_layout = QVBoxLayout(effects)
        effects_layout.setContentsMargins(18, 16, 18, 16)
        effects_layout.setSpacing(8)
        effects_layout.addWidget(label("Effects", "Section"))
        effects_layout.addWidget(label("Applies to everything the pads play, in the order below.", "Subtle"))
        self.effect_sliders: dict[str, QSlider] = {}
        self.effect_values: dict[str, QLabel] = {}
        for name, title in (
            ("drive", "Drive"),
            ("filter", "Filter"),
            ("chorus", "Chorus"),
            ("tremolo", "Tremolo"),
            ("delay", "Delay"),
            ("reverb", "Reverb"),
        ):
            row = QHBoxLayout()
            row.addWidget(label(title, "Subtle"))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            slider.valueChanged.connect(self._effect_changed)
            row.addWidget(slider, 1)
            value = label("0%", "Value")
            row.addWidget(value)
            effects_layout.addLayout(row)
            self.effect_sliders[name] = slider
            self.effect_values[name] = value
        filter_row = QHBoxLayout()
        filter_row.addWidget(label("Filter type", "Subtle"))
        self.filter_box = QComboBox()
        for name, text in (("off", "Off"), ("lowpass", "Low-pass"), ("highpass", "High-pass")):
            self.filter_box.addItem(text, name)
        filter_row.addWidget(self.filter_box, 1)
        effects_layout.addLayout(filter_row)
        cutoff_row = QHBoxLayout()
        cutoff_row.addWidget(label("Cutoff", "Subtle"))
        self.cutoff = QSlider(Qt.Horizontal)
        self.cutoff.setRange(120, 12000)
        self.cutoff.valueChanged.connect(self._effect_changed)
        cutoff_row.addWidget(self.cutoff, 1)
        self.cutoff_value = label("2400 Hz", "Value")
        cutoff_row.addWidget(self.cutoff_value)
        effects_layout.addLayout(cutoff_row)
        layout.addWidget(effects)

        synth = Panel()
        synth_layout = QVBoxLayout(synth)
        synth_layout.setContentsMargins(18, 16, 18, 16)
        synth_layout.setSpacing(8)
        synth_layout.addWidget(label("Synth controls", "Section"))
        synth_layout.addWidget(
            label("Shapes the built-in engine. SoundFont patches ignore these.", "Subtle")
        )
        self.synth_specs = (
            ("attack", "Attack", 0, 2000, 1000.0, " ms"),
            ("decay", "Decay", 10, 4000, 1000.0, " ms"),
            ("sustain", "Sustain", 0, 100, 100.0, " %"),
            ("release", "Release", 20, 2000, 1000.0, " ms"),
            ("cutoff", "Cutoff", 80, 12000, 1.0, " Hz"),
            ("resonance", "Resonance", 50, 800, 100.0, " %"),
            ("unison", "Unison", 1, 4, 1.0, ""),
            ("detune", "Detune", 0, 40, 1.0, " ct"),
            ("fm_ratio", "FM ratio", 25, 1200, 100.0, ""),
            ("fm_index", "FM index", 0, 1200, 100.0, ""),
        )
        self.synth_sliders: dict[str, QSlider] = {}
        self.synth_values: dict[str, QLabel] = {}
        for name, title, low, high, _scale, _unit in self.synth_specs:
            row = QHBoxLayout()
            row.addWidget(label(title, "Subtle"))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(low, high)
            slider.valueChanged.connect(self._synth_changed)
            row.addWidget(slider, 1)
            value = label("", "Value")
            row.addWidget(value)
            synth_layout.addLayout(row)
            self.synth_sliders[name] = slider
            self.synth_values[name] = value
        reset_synth = button("Reset synth controls")
        reset_synth.clicked.connect(self._reset_synth)
        synth_layout.addWidget(reset_synth, alignment=Qt.AlignLeft)
        layout.addWidget(synth)

        appearance = Panel()
        appearance_layout = QVBoxLayout(appearance)
        appearance_layout.setContentsMargins(18, 16, 18, 16)
        appearance_layout.setSpacing(10)
        appearance_layout.addWidget(label("Appearance", "Section"))
        theme_row = QHBoxLayout()
        theme_row.addWidget(label("Theme", "Subtle"))
        self.theme_box = QComboBox()
        for name in THEMES:
            self.theme_box.addItem(THEME_LABELS.get(name, name.title()), name)
        theme_row.addWidget(self.theme_box, 1)
        appearance_layout.addLayout(theme_row)
        self.boot_box = QCheckBox("Play the boot animation")
        appearance_layout.addWidget(self.boot_box)
        self.motion_box = QCheckBox("Reduce motion")
        appearance_layout.addWidget(self.motion_box)
        layout.addWidget(appearance)

        keyboard = Panel()
        keyboard_layout = QVBoxLayout(keyboard)
        keyboard_layout.setContentsMargins(18, 16, 18, 16)
        keyboard_layout.setSpacing(10)
        keyboard_layout.addWidget(label("Computer keyboard", "Section"))
        keyboard_layout.addWidget(
            label(
                "Click a pad and press the key that should play it. Backspace clears a key, Esc cancels.",
                "Subtle",
            )
        )
        self.keyboard_map = keyboard_bindings(context.settings.get("keyboard_map"))
        self.key_buttons: dict[str, QPushButton] = {}
        grid = QGridLayout()
        grid.setSpacing(8)
        for row_index, row in enumerate(PAD_ROWS):
            span = 6 // len(row)
            for column_index, pad_id in enumerate(row):
                bind = button("")
                bind.setObjectName("KeyBind")
                bind.clicked.connect(lambda checked=False, identifier=pad_id: self._capture_key(identifier))
                grid.addWidget(bind, row_index, column_index * span, 1, span)
                self.key_buttons[pad_id] = bind
        keyboard_layout.addLayout(grid)
        restore = button("Restore default keys")
        restore.clicked.connect(self._restore_keys)
        keyboard_layout.addWidget(restore, alignment=Qt.AlignLeft)
        self._refresh_key_buttons()
        layout.addWidget(keyboard)

        sharing = Panel()
        sharing_layout = QVBoxLayout(sharing)
        sharing_layout.setContentsMargins(18, 16, 18, 16)
        sharing_layout.setSpacing(10)
        sharing_layout.addWidget(label("PiChord Sharing", "Section"))
        sharing_layout.addWidget(
            label("Uploads wait in a local backlog until the service is reachable.", "Subtle")
        )
        self.sharing_box = QCheckBox("Send queued uploads automatically")
        sharing_layout.addWidget(self.sharing_box)
        url_row = QHBoxLayout()
        url_row.addWidget(label("Service", "Subtle"))
        self.url_field = QLineEdit()
        self.url_field.setPlaceholderText("https://share.example.com")
        url_row.addWidget(self.url_field, 1)
        sharing_layout.addLayout(url_row)
        token_row = QHBoxLayout()
        token_row.addWidget(label("Token", "Subtle"))
        self.token_field = QLineEdit()
        self.token_field.setEchoMode(QLineEdit.Password)
        self.token_field.setPlaceholderText("Optional access token")
        token_row.addWidget(self.token_field, 1)
        test = button("Check connection")
        test.clicked.connect(self._test_connection)
        token_row.addWidget(test)
        sharing_layout.addLayout(token_row)
        layout.addWidget(sharing)

        storage = Panel()
        storage_layout = QVBoxLayout(storage)
        storage_layout.setContentsMargins(18, 16, 18, 16)
        storage_layout.setSpacing(8)
        storage_layout.addWidget(label("Storage", "Section"))
        self.storage_info = label("", "Subtle")
        storage_layout.addWidget(self.storage_info)
        self.path_info = label(str(context.paths.root), "Subtle")
        storage_layout.addWidget(self.path_info)
        layout.addWidget(storage)

        footer = QHBoxLayout()
        save = button("Save settings", primary=True)
        save.clicked.connect(self.save)
        footer.addWidget(save)
        reset = button("Reset settings")
        reset.clicked.connect(self.reset)
        footer.addWidget(reset)
        about = button(f"About {ORG_NAME}")
        about.clicked.connect(self.about)
        footer.addWidget(about)
        footer.addStretch(1)
        footer.addWidget(label(f"Version {VERSION}", "Subtle"))
        layout.addLayout(footer)
        layout.addStretch(1)

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def _synth_state(self) -> dict[str, float]:
        return {
            name: self.synth_sliders[name].value() / scale
            for name, _title, _low, _high, scale, _unit in self.synth_specs
        }

    def _synth_changed(self, _value: int = 0) -> None:
        for name, _title, _low, _high, _scale, unit in self.synth_specs:
            self.synth_values[name].setText(f"{self.synth_sliders[name].value()}{unit}")
        self.context.engine.configure_synth(self._synth_state())

    def _reset_synth(self) -> None:
        self.context.settings.set("synth", {})
        self.context.settings.save()
        self.context.engine.configure_synth({})
        self.refresh()
        self.message.emit("Synth controls reset to the voice defaults.")

    def _effect_changed(self, value: int) -> None:
        for name, slider in self.effect_sliders.items():
            self.effect_values[name].setText(f"{slider.value()}%")
        self.cutoff_value.setText(f"{self.cutoff.value()} Hz")
        self._apply_effects()

    def _effect_state(self) -> dict[str, float]:
        return {name: slider.value() / 100.0 for name, slider in self.effect_sliders.items()}

    def _apply_effects(self) -> None:
        self.context.engine.configure_effects(
            self._effect_state(),
            list(EFFECTS),
            str(self.filter_box.currentData()),
            float(self.cutoff.value()),
        )

    def _volume_changed(self, value: int) -> None:
        self.volume_value.setText(f"{value}%")
        self.context.engine.set_master_volume(value / 100.0)

    def _capture_key(self, pad_id: str) -> None:
        dialog = KeyCaptureDialog(pad_id, self.keyboard_map.get(pad_id, ""), self)
        if dialog.exec() != QDialog.Accepted:
            return
        previous = self.keyboard_map.get(pad_id, "")
        key = dialog.key
        if key:
            for other, bound in list(self.keyboard_map.items()):
                if other != pad_id and bound == key:
                    self.keyboard_map[other] = previous
        self.keyboard_map[pad_id] = key
        self._refresh_key_buttons()
        if key:
            self.message.emit(f"{pad_id} plays on {key.upper()}. Save settings to keep it.")
        else:
            self.message.emit(f"{pad_id} has no computer key. Save settings to keep it.")

    def _restore_keys(self) -> None:
        self.keyboard_map = dict(PAD_KEYS)
        self._refresh_key_buttons()
        self.message.emit("Default keys restored. Save settings to keep them.")

    def _refresh_key_buttons(self) -> None:
        for pad_id, bind in self.key_buttons.items():
            key = self.keyboard_map.get(pad_id, "")
            bind.setText(f"{pad_id}\n{key.upper()}" if key else f"{pad_id}\n—")

    def refresh(self) -> None:
        settings = self.context.settings
        self.volume.blockSignals(True)
        self.volume.setValue(int(round(float(settings.get("master_volume")) * 100)))
        self.volume.blockSignals(False)
        self.volume_value.setText(f"{self.volume.value()}%")
        index = self.theme_box.findData(settings.get("theme"))
        self.theme_box.setCurrentIndex(index if index >= 0 else 0)
        voice_index = self.voice_box.findData(settings.get("engine_voice"))
        self.voice_box.setCurrentIndex(voice_index if voice_index >= 0 else 0)
        self.font_field.setText(str(settings.get("soundfont") or ""))
        preset_index = self.instrument_box.findData(int(settings.get("soundfont_preset") or 0))
        self.instrument_box.setCurrentIndex(preset_index if preset_index >= 0 else 0)
        font_ok, font_detail = soundfont.status(self.font_field.text().strip())
        self.font_status.setText(font_detail)
        self.instrument_box.setEnabled(font_ok)
        params = synth_params(settings.get("synth"), str(settings.get("engine_voice")))
        for name, _title, _low, _high, scale, unit in self.synth_specs:
            slider = self.synth_sliders[name]
            slider.blockSignals(True)
            slider.setValue(int(round(params[name] * scale)))
            slider.blockSignals(False)
            self.synth_values[name].setText(f"{slider.value()}{unit}")
        state = settings.get("effects") or {}
        for name, slider in self.effect_sliders.items():
            slider.blockSignals(True)
            slider.setValue(int(round(float(state.get(name, 0.0)) * 100)))
            slider.blockSignals(False)
            self.effect_values[name].setText(f"{slider.value()}%")
        filter_index = self.filter_box.findData(settings.get("effect_filter"))
        self.filter_box.setCurrentIndex(filter_index if filter_index >= 0 else 0)
        self.cutoff.blockSignals(True)
        self.cutoff.setValue(int(float(settings.get("effect_cutoff") or 2400)))
        self.cutoff.blockSignals(False)
        self.cutoff_value.setText(f"{self.cutoff.value()} Hz")
        self.boot_box.setChecked(bool(settings.get("boot_animation")))
        self.motion_box.setChecked(bool(settings.get("reduce_motion")))
        self.sharing_box.setChecked(bool(settings.get("sharing_enabled")))
        self.keyboard_map = keyboard_bindings(settings.get("keyboard_map"))
        self._refresh_key_buttons()
        self.url_field.setText(str(settings.get("sharing_url") or ""))
        self.token_field.setText(str(settings.get("sharing_token") or ""))
        engine = self.context.engine
        if engine.available:
            self.audio_info.setText(f"Audio output ready at {engine.sample_rate} Hz on {engine.device_name}")
        else:
            self.audio_info.setText(engine.last_error or "Audio output is not available.")
        summary = self.context.storage_summary()
        self.storage_info.setText(
            f"{summary['library_files']} samples using {format_size(summary['library_bytes'])}. "
            f"{format_size(summary['free_bytes'])} free on this device."
        )

    def save(self) -> None:
        url_text = self.url_field.text().strip()
        try:
            url = normalise_service_url(url_text) if url_text else ""
        except ValueError as exc:
            warn(self, str(exc))
            return
        settings = self.context.settings
        settings.set("master_volume", self.volume.value() / 100.0)
        settings.set("engine_voice", self.voice_box.currentData())
        settings.set("soundfont", self.font_field.text().strip())
        settings.set("soundfont_preset", int(self.instrument_box.currentData() or 0))
        settings.set("synth", self._synth_state())
        settings.set("effects", self._effect_state())
        settings.set("effect_order", list(EFFECTS))
        settings.set("effect_filter", str(self.filter_box.currentData()))
        settings.set("effect_cutoff", float(self.cutoff.value()))
        settings.set("theme", self.theme_box.currentData())
        settings.set("boot_animation", self.boot_box.isChecked())
        settings.set("reduce_motion", self.motion_box.isChecked())
        settings.set("keyboard_map", self.keyboard_map)
        settings.set("sharing_url", url)
        settings.set("sharing_token", self.token_field.text().strip())
        settings.set("sharing_enabled", self.sharing_box.isChecked())
        settings.save()
        self.context.engine.set_master_volume(float(settings.get("master_volume")))
        self.context.engine.configure_synth(settings.get("synth"))
        self.context.engine.configure_effects(
            settings.get("effects"),
            settings.get("effect_order"),
            str(settings.get("effect_filter")),
            float(settings.get("effect_cutoff")),
        )
        self.theme_changed.emit(str(settings.get("theme")))
        self.context.configure_sharing(str(settings.get("sharing_url") or ""), str(settings.get("sharing_token") or ""))
        if settings.get("sharing_enabled") and settings.get("sharing_url"):
            self.context.start_sync()
        self.settings_saved.emit()
        self.refresh()
        self.message.emit("Settings saved.")

    def reset(self) -> None:
        if not confirm(self, "Reset settings", "Return every setting to its default value?"):
            return
        self.context.settings.reset()
        self.context.settings.save()
        settings = self.context.settings
        self.context.engine.set_master_volume(float(settings.get("master_volume")))
        self.context.engine.configure_synth(settings.get("synth"))
        self.context.engine.configure_effects(
            settings.get("effects"),
            settings.get("effect_order"),
            str(settings.get("effect_filter")),
            float(settings.get("effect_cutoff")),
        )
        self.theme_changed.emit(str(settings.get("theme")))
        self.refresh()
        self.settings_saved.emit()
        self.message.emit("Settings reset to defaults.")

    def _test_connection(self) -> None:
        url_text = self.url_field.text().strip()
        if not url_text:
            warn(self, "Enter the sharing service address first.")
            return
        try:
            client = SharingClient(url_text, self.token_field.text().strip())
            payload = client.ping()
        except ValueError as exc:
            warn(self, str(exc))
            return
        except SharingError as exc:
            warn(self, exc.message)
            return
        name = payload.get("name") if isinstance(payload, dict) else None
        detail = f"Connected to {name}." if name else "The sharing service is reachable."
        info(self, detail)

    def about(self) -> None:
        info(
            self,
            "PiChord is a handheld sample instrument made by PiDream Studios.\n\n"
            f"Version {VERSION}\n"
            "Local samples, saved pads and an offline upload backlog.",
        )

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

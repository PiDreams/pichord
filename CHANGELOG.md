# Changelog

## Unreleased

Added:

- Computer keyboard mapping in Settings, with a key per pad, swapping when a key is reused and a default restore
- Chord display above the pads, naming the notes that are sounding
- 8 bundled starter sounds that install into a Starter sounds folder and fill the pads on first launch, with a Library action to fill empty pads again
- `scripts/make_starter_sounds.py`, which regenerates the bundled sounds
- Per-pad looping from the home screen, marked on the pad and released by Stop all
- Change sound on the home screen, a searchable sound picker for the selected pad
- Loops tab listing looping pads as track rows, two per page, with a shape marker for the page
- Key tab that sets the computer key for the selected pad without leaving the home screen

Changed:

- The home screen no longer plays sounds from the pads: touching a pad selects it, and playing stays on the handheld buttons
- Home screen laid out like the HiChord display, with the chord readout, Loops, Key and Sound tabs, and a compact pad strip
- Eight pads in the handheld layout: two long keys on top, three keys in the middle and three on the bottom, as C3 to C4
- OLED-style instrument screen with a monospace readout, colour-coded tabs and ivory keys
- Built-in synth engine with Saw, Sine, FM piano, FM bell and Strings voices, chosen in Settings and playable with or without samples
- FluidSynth SoundFont engine with 14 synth patches instead of acoustic instruments, an .sf2 path setting and a status line that names what is missing
- Square, triangle, unison saw, dream pad and sub bass voices join the built-in synth
- Synth controls panel with ADSR, cutoff, resonance, unison, detune, FM ratio and FM index, saved in presets
- Preset library with 17 factory sounds, save, rename, duplicate, delete and search on the new Sounds screen
- Patch stepper on the main screen, walking every synth and auditioning it on the selected pad
- Effects chain with drive, low/high-pass filter, chorus, tremolo, delay and reverb, adjustable in Settings
- Bigger chord readout, a visible selection ring, colour-coded tabs, two-tier pad labels and a footer that reports running loops
- Computer keyboard pad triggers now work on every screen and are ignored while typing in a text field
- Interface now uses a portrait layout, with the navigation bar across the top and the pads in two columns

## 0.1.0 - 2026-11-26

First local-first build of PiChord Standard.

Added:

- Touchscreen interface with home, library, files, sharing and settings screens
- 16 pad layout with saved sample assignments and per-pad volume
- WAV and MP3 playback with overlapping voices, master volume and preview
- Sample library with search, sorting, folders, rename, move, delete and details
- Import validation with a 100 MB per-file limit and duplicate detection
- SQLite storage for samples, pad mappings and the upload queue
- Offline upload backlog with retry delays, cancellation and restart recovery
- Sharing client with HTTPS enforcement and response validation
- Mocha, mist blue and midnight themes
- Boot animation with a pixel cat and logo reveal
- Diagnostics reports and rotating logs
- Windows launcher with first-run environment setup, and keyboard pad triggers for desktop testing
- Test suite covering the storage, library, audio mixer, sharing layers and window startup

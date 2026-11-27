# Changelog

## Unreleased

Added:

- Computer keyboard mapping in Settings, with a key per pad, swapping when a key is reused and a default restore

Changed:

- Computer keyboard pad triggers now work on every screen and are ignored while typing in a text field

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

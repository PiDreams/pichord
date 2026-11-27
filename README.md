# PiChord

PiChord is a handheld sample instrument for the Raspberry Pi 5, built by PiDream Studios. It runs a touchscreen interface with 16 playable pads, plays WAV and MP3 samples, keeps a sample library on the device, and works without a network connection.

This repository contains the software for the Standard model. The Mini, Pro and Studio models are planned and reuse this codebase.

## What works today

- Application window with touch-friendly navigation
- 16 pads mapped to samples, saved between launches
- WAV and MP3 playback with overlap, master volume and preview
- Sample import, rename, delete, move and folder organisation
- Search, sorting and metadata (length, rate, channels, size)
- 100 MB limit per imported file, enforced before a copy is made
- SQLite library, key mappings and upload queue
- Offline upload backlog that survives restarts and resumes when the service is reachable
- Settings for volume, theme, boot animation and sharing
- Boot animation with a pixel cat, logo reveal and a skip touch
- Diagnostics written to the data folder on exit
- Windows, Linux and macOS support for desktop testing, with keyboard triggers for the pads

Sharing needs a service. The client and API contract are in place, the service itself is not part of this repository. Queueing an upload works without one.

## Requirements

- Python 3.11 or newer
- PySide6, numpy, sounddevice, soundfile, httpx
- Raspberry Pi OS 64-bit on the target device, ALSA audio
- FFmpeg only if the installed libsndfile cannot decode a given MP3

## Run from source

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```

On Windows, double-click `run.bat` or run `.\run.bat` in a terminal from the project folder. The first run creates `.venv`, installs the runtime requirements and starts PiChord; later runs only start it. `scripts\check.bat` runs the tests and the linter in the same environment.

## Data folder

PiChord keeps everything under `~/PiChord` and never writes into the source tree:

```
PiChord/
  samples/       imported audio, with subfolders
  imports/       scratch space for incoming transfers
  exports/       copies made for transfer to a computer
  recordings/    reserved for a later release
  cache/         decoded audio cache
  logs/          application log and diagnostics reports
  pichord.db     library, pad mappings and upload queue
  settings.json  user settings
```

Set `PICHORD_HOME` to use a different folder, which is useful for testing.

## Tests

```
python -m pytest
python -m ruff check app tests
```

Windows: `scripts\check.bat`.

The test suite covers validation, metadata reading, the library, settings, schema migrations, pad mappings, the upload queue, the sharing client contract, the sync worker and the audio mixer. It does not need an audio device or a display.

## Layout

```
app/            application code
  ui/           screens, widgets, theme, boot animation
  audio/        decoding, mixing and playback
  input/        pad layout and mapping
  library/      sample files, metadata and validation
  storage/      SQLite and settings
  sharing/      queue, client and sync worker
  system/       logging and diagnostics
assets/         logos
docs/           setup, architecture, decisions, guides and API notes
scripts/        development and release scripts
tests/          automated tests
```

## Documentation

- `docs/setup.md` desktop and Raspberry Pi setup, including autostart
- `docs/architecture.md` modules, schema and upload flow
- `docs/decisions.md` choices made for the first release
- `docs/user-guide.md` day-to-day use
- `docs/file-transfer.md` moving samples on and off the device
- `docs/sharing-api.md` client and server contract

## Status

Version 0.1.0 is the first local-first build. Samples, pads and settings are in place. Sharing is client-side only. Recording, looping and effects are not part of this release.

## Licence

MIT, see `LICENSE`.

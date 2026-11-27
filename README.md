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
- Windows, Linux and macOS support for desktop testing, with keyboard triggers for the pads on every screen, remappable in Settings

Sharing needs a service. The client and API contract are in place, the service itself is not part of this repository. Queueing an upload works without one.

## Setup

### What you need

- Python 3.11 or newer (3.12 is what the current release was tested with)
- Git
- A working audio output device
- Raspberry Pi OS 64-bit on the handheld itself; a desktop OS is enough for testing
- FFmpeg only if the installed libsndfile cannot decode a particular MP3

The runtime dependencies are PySide6, numpy, sounddevice, soundfile and httpx. They are installed from `requirements.txt`.

### Windows

1. Install Python 3.11 or newer from python.org and tick **Add python.exe to PATH** during setup. Check it in a new terminal with `python --version`.
2. Install Git for Windows, then clone the repository:

```
git clone https://github.com/PiDreams/pichord.git
cd pichord
```

3. Start the app by double-clicking `run.bat`, or from a terminal in that folder:

```
.\run.bat
```

The first run creates `.venv`, installs the requirements and opens PiChord. Later runs only open it. To install the development tools and check the project:

```
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
scripts\check.bat
```

If PowerShell blocks activation scripts, you do not need to activate anything: call `.venv\Scripts\python.exe` directly, or use `run.bat`. If a terminal says `run.bat` is not recognized, prefix it with `.\` because the current folder is not searched for programs.

### Linux desktop

Install the system audio libraries first. PortAudio is needed by sounddevice; libsndfile ships with the soundfile wheel but the system copy is useful for other tools.

```
sudo apt update
sudo apt install -y git python3-venv python3-pip libportaudio2 libsndfile1 ffmpeg
git clone https://github.com/PiDreams/pichord.git
cd pichord
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```

Use `python3` here rather than `python`. Fedora and Arch need the equivalent packages: `portaudio`, `libsndfile`, `ffmpeg`.

### macOS

```
brew install python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```

sounddevice uses CoreAudio, so no extra system package is needed. The first launch may ask for microphone or audio permission depending on the macOS version; PiChord only plays audio.

### Raspberry Pi 5

Raspberry Pi OS 64-bit, Bookworm or newer, with the desktop session.

```
sudo apt update
sudo apt full-upgrade
sudo apt install -y git python3-venv python3-pip libportaudio2 libsndfile1 ffmpeg

aplay -l
speaker-test -c 2 -t sine -l 1

git clone https://github.com/PiDreams/pichord.git ~/pichord
cd ~/pichord
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m app
```

Fix the audio device with `raspi-config` or `alsamixer` if the speaker test is silent. Booting straight into PiChord, the systemd unit and the full device procedure are in `docs/setup.md`.

### Check the install

1. Start the app. The home screen shows `Audio ready` and the sample rate next to it.
2. Import a WAV or MP3 in Library, select it, and choose Preview. You should hear it.
3. Assign it to a pad, play it, then restart the app and confirm the pad still plays.
4. Open Settings and confirm the storage line shows the data folder and free space.
5. Exit normally. `~/PiChord/logs/` should contain `pichord.log` and a diagnostics report.

Run the automated checks at any time:

```
python -m pytest
python -m ruff check app tests
```

On Windows use `scripts\check.bat`, which runs both in the virtual environment.

### Configuration

Settings live in the app under Settings and are stored in `~/PiChord/settings.json`. The data folder can be moved with an environment variable, which is useful to keep test libraries separate:

```
PICHORD_HOME=/tmp/pichord-dev python run.py
```

On Windows:

```
set PICHORD_HOME=C:\temp\pichord
.\run.bat
```

No credentials belong in the repository. A sharing service address and optional token are entered in Settings and saved in the local data folder.

### Troubleshooting

- **Audio unavailable.** PiChord reports the reason on the home screen. Check the device with `aplay -l` and `speaker-test -c 2`, or the Windows sound settings, then restart the app. Nothing else in the app needs audio to work.
- **An MP3 will not play.** Install FFmpeg and restart. WAV playback does not need it.
- **A sample is rejected.** Only WAV and MP3 up to 100 MB are accepted, and the file must contain readable audio.
- **Wrong data folder.** Remove `PICHORD_HOME` or point it somewhere writable; the folder must not be inside the source tree.
- **Linux shows no window.** Start from a graphical session or set `DISPLAY`. On a headless machine use the tests instead.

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

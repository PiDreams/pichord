# Setup

## Desktop development

Ubuntu, macOS or Windows with Python 3.11 or newer.

```
git clone https://github.com/PiDreams/pichord.git
cd pichord
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python run.py
```

On Windows, `.\run.bat` does the same work in one step: it creates `.venv`, installs `requirements.txt` and starts the app. `scripts\check.bat` runs the tests and lint in that environment. Git Bash users can follow the commands above with `.venv\Scripts\activate`.

On Linux, audio needs PortAudio:

```
sudo apt install libportaudio2 libsndfile1 ffmpeg
```

`ffmpeg` is optional and only used when libsndfile cannot decode an MP3.

Set `PICHORD_HOME` to keep test data away from your real library:

```
PICHORD_HOME=/tmp/pichord-dev python run.py
```

## Raspberry Pi OS

Tested target: Raspberry Pi OS 64-bit, Bookworm, Raspberry Pi 5, with the desktop session.

1. Write the image with Raspberry Pi Imager. Set the hostname to `pichord`, create the user, enable SSH, and set the locale and Wi-Fi in the imager options.
2. Boot, then update:

```
sudo apt update
sudo apt full-upgrade
sudo apt install -y git python3-venv python3-pip libportaudio2 libsndfile1 ffmpeg
```

3. Check the output device before installing anything else:

```
aplay -l
speaker-test -c 2 -t sine -l 1
```

Fix the audio device in `raspi-config` or `alsamixer` if that produces no sound. PiChord uses the default output and will report an error if none opens.

4. Install the app:

```
git clone https://github.com/PiDreams/pichord.git ~/pichord
cd ~/pichord
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m app
```

5. Confirm the app starts, imports a WAV, plays it, assigns it to a pad and that the pad still plays after a restart.

## Autostart on the device

Create `/etc/systemd/system/pichord.service`:

```
[Unit]
Description=PiChord
After=graphical.target sound.target
Wants=graphical.target

[Service]
User=pichord
WorkingDirectory=/home/pichord/pichord
Environment=DISPLAY=:0
Environment=XDG_RUNTIME_DIR=/run/user/1000
ExecStart=/home/pichord/pichord/.venv/bin/python -m app
Restart=on-failure
RestartSec=3

[Install]
WantedBy=graphical.target
```

```
sudo systemctl daemon-reload
sudo systemctl enable pichord.service
sudo systemctl start pichord.service
journalctl -u pichord.service -f
```

Adjust the user, path and UID to match the device. To boot straight into PiChord, set the desktop session to log in automatically and disable screen blanking in `raspi-config`.

## Rebuilding a device

The steps above are the whole procedure. The only device-specific state is the PiChord data folder at `~/PiChord`, so a backup of that folder plus the checked-out release tag is enough to restore a working instrument.

## Release checks

Before tagging:

```
python -m pytest
python -m ruff check app tests
```

Then install on a clean image, import a sample, restart, and confirm the pad mapping and volume survived. The release notes record the OS build and Python version used.

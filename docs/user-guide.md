# Using PiChord

## First start

Touch the boot screen to skip the animation when you do not want to wait. The app opens on the home screen with 16 empty pads. Nothing plays until a sample is imported and assigned.

## Importing samples

Open Library and choose Import samples. WAV and MP3 files are accepted up to 100 MB each. The file is copied into the PiChord data folder; the original stays where it was. If a file is rejected, the message names the reason: wrong format, empty file, too large, or already imported.

## Assigning a sound to a pad

1. Select the sample in the library.
2. Choose Assign to pad.
3. Pick a pad from the list.

A sample can sit on one pad by default. Assigning the same sample to a second pad is possible from the pad list if you repeat the step, and the interface warns when this would create a duplicate. Assignments are saved immediately and survive a restart.

## Playing

Touch a pad on the home screen. Sounds can overlap; the label under the pads shows the last one you triggered. Stop all silences everything. The volume slider on the home screen is the master volume and is saved with the other settings.

A computer keyboard plays the pads too: `1` to `8` are the top row, `Q` to `I` are the bottom row, and `Esc` stops every sound. These keys work on any screen, so the instrument keeps playing while you browse the library or change settings. They are ignored while you are typing in a search or rename field, and no sound is triggered by key repeat when a key is held down.

The keys can be changed in Settings. Click a pad, press the key you want, then save. If the key already plays another pad, the two pads swap; Backspace clears a key so the pad has none, and Restore default keys puts the original layout back.

## Managing the library

- Search narrows the list as you type.
- Sort by name, newest, largest or longest.
- Preview plays the selected sample.
- Rename changes the display name and the file name, keeping the extension.
- Details shows format, length, size, sample rate, channels, folder, assigned pad, date added and the full path.
- Delete asks first and refuses to remove a sample that is playing.

Files adds folders. Create one, then import into it or move an existing sample. Renaming or moving a queued sample updates the upload entry for you.

## Sharing uploads

Queue upload in the library adds the sample to the local backlog. It stays there without Wi-Fi and shows on the Sharing screen. Configure the service address in Settings first, then turn on automatic sending; the worker resumes the backlog whenever the service answers.

The queue shows each entry with its state, attempt count, progress and the last error. Retry a failed entry, cancel a waiting one, or clear finished entries. Uploading never deletes your local sample.

## Settings

- Master volume
- Theme: Mocha, Mist blue or Midnight
- Boot animation on or off, and reduced motion for a quicker start
- Computer keyboard key for each pad
- Sharing service address, optional token and automatic sending
- Storage usage and free space
- Reset settings with confirmation

Settings save to `~/PiChord/settings.json`. If that file is damaged, PiChord keeps a copy named `settings.json.corrupt` and starts from defaults.

## Testing on a computer

PiChord runs the same code on Windows, Linux and macOS, so the instrument can be tried without the handheld. Start it with `.\run.bat` on Windows or `python run.py` elsewhere.

Without a touchscreen the pads answer to the pointer and to the keyboard with the keys above. Imports use the normal file picker of the system. The home screen names the audio device it opened and shows the reason when none could be used.

## Troubleshooting

**No sound.** The home screen shows the audio error. Check the output device with `aplay -l` and `speaker-test -c 2`, then restart the app.

**A sample will not import.** Check the format, that the file is not empty, and that it is under 100 MB. Duplicates are rejected unless you import from a copy with different audio.

**Uploads stay queued.** Confirm the service address, the token and that the device has network access. The Sharing screen shows the worker state and the last error.

**The interface is slow on a big library.** The library is read from SQLite per view; keep folders under a few hundred files for a responsive list on a Pi 5.

**Logs and diagnostics.** `~/PiChord/logs/pichord.log` records startup, audio, file and sync activity. A JSON diagnostics report is written there when the app closes.

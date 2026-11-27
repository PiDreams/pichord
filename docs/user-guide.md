# Using PiChord

## First start

Touch the boot screen to skip the animation when you do not want to wait. The app opens on the home screen with a starter sound on each of the 8 pads, so it plays straight away. On the very first launch PiChord copies the bundled sounds into a Starter sounds folder in the library and puts them on the pads.

## Importing samples

Open Library and choose Import samples. WAV and MP3 files are accepted up to 100 MB each. The file is copied into the PiChord data folder; the original stays where it was. If a file is rejected, the message names the reason: wrong format, empty file, too large, or already imported.

## Starter sounds

PiChord ships with 8 plucked tones, one for each pad, in the Starter sounds folder of the library. They install themselves when the pads and the library are still empty. Library has a Starter sounds button that fills in any pad that has no sound without touching the pads you have already assigned, so it is safe to run again after clearing a pad.

They are ordinary samples: preview, rename, move or delete them like anything else you import.

## Looping

Select a pad on the home screen and press Loop on the Loops tab. The pad repeats its sound until you press Loop again or Stop all. A looping pad is marked with `↻`, has a green outline, and keeps its place in the chord readout, so you can hold a bass note or a pad chord under what you play with the buttons.

Loops appear as track rows, two to a page, with the page marker changing shape as you go: `●` for the first page, `■` for the second, `▲` for the third. `◀` and `▶` move between pages. A row reads PLAYING with the pad and its sound while that pad is looping, and `—` with empty when it is not, so the Loops tab doubles as the mixer view. Several pads can loop at once, and each Loop press applies to the pad you have selected.

## Sound engines

Settings has a Sound engine choice. On Sample pads, the default, each pad plays the sample assigned to it. The other choices play the pads from a built-in synth instead, so no sample files are needed: Saw, Sine, Analog pad, FM piano, Tape keys, FM bell, Glass pluck and Strings, generated at each pad's note when you press it.

**FluidSynth SoundFont** plays the pads through the synth patches in a General MIDI bank instead, so the pads are leads, pads and basses rather than acoustic instruments. It needs the FluidSynth library on the machine and an `.sf2` file; the SoundFont row in Settings names the file in use, or says what is missing. Put a bank in `assets/soundfonts/`, type its path in Settings, or install the system one with `apt install fluidsynth fluid-soundfont-gm` on the Pi. The Synth menu then offers saw lead, square lead, fifths lead, chiff lead, warm pad, polysynth pad, metallic pad, halo pad, sweep pad, crystal, atmosphere, sci-fi, synth bass and rubber bass.

Synth voices follow the pad layout, overlap, and loop exactly like samples, and the Sound tab shows which engine is running. Changing back to Sample pads brings your assignments back untouched; nothing is deleted either way.

## Synth controls

Settings has a Synth controls panel that shapes the built-in engine. SoundFont patches ignore it.

- **Attack, Decay, Sustain, Release** — 0–2000 ms, 10–4000 ms, 0–100 % and 20–2000 ms. The note holds at the sustain level until the release, which is where the buffer fades out.
- **Cutoff and Resonance** — a low-pass filter from 80 Hz to 12 kHz, with resonance as Q from 0.5 to 8.
- **Unison and Detune** — 1 to 4 stacked oscillators, spread up to 40 cents either side of the note. Detune is what makes the beating in Strings and Unison Saw.
- **FM ratio and index** — the modulator's frequency as a multiple of the note, and how deep it cuts. Ratio sets the character (2 sounds like a piano, 3.5 like a bell, 7 like glass); index sets the brightness.

Every voice starts from its own values, which is why the sliders move when you change patch. Moving a slider overrides them for the engine and applies to the next note. Reset synth controls clears the overrides and returns to the voice defaults. Presets store these values along with the patch and effects.

## Presets

The Sounds screen holds the preset library. A preset stores the engine, the patch, the master volume and the whole effects chain, so loading one changes the sound completely.

Seventeen factory presets ship with it, grouped as keys, pads, leads, basses, bells and textures: Warm Pad, Dream Pad, Atmosphere, Deep Bass, Sub Bass, Saw Lead, Analog Lead, Square Keys, Retro Keys, Rhodes Stack, FM Piano, Bell, Glass, Crystal, Strings, Hybrid Waves and Random Texture. Factory presets are marked without the edited tag; renaming one turns it into your own copy.

Load applies a preset straight away. Save current captures what is on screen right now under a name you pick. Rename, Duplicate and Delete do what they say, and double-clicking a row loads it too. The search box matches names and categories.

## Changing the synth quickly

The main screen has a patch row above the tabs: ◀ and ▶ step through every synth in one list, the 13 built-in voices first and then the 14 SoundFont patches. Each step applies immediately and plays the selected pad so you can hear the change, and the choice is saved straight away. The same row works from any tab, so you do not have to open Settings to audition sounds.

## Effects

Settings has an Effects panel that runs after the pads and before the speakers, in this order: drive, filter, chorus, tremolo, delay, reverb. Each effect has an amount from 0 to 100%, and the filter also has a type (off, low-pass or high-pass) and a cutoff from 120 Hz to 12 kHz. Moving a slider changes the sound straight away; Save settings keeps it.

The effects run on the whole output, so loops and live pads go through the same chain, and a reverb or delay tail keeps ringing after a sound stops.

## Assigning a sound to a pad

The fastest way is on the home screen: select a pad, open the Sound tab, press Change sound, and pick from the list. Search narrows it, Clear pad leaves the pad silent, and Escape cancels. The choice is saved immediately.

From the library instead:

1. Select the sample in the library.
2. Choose Assign to pad.
3. Pick a pad from the list.

A sample can sit on one pad by default. Assigning the same sample to a second pad is possible from the pad list if you repeat the step, and the interface warns when this would create a duplicate. Assignments are saved immediately and survive a restart.

## Playing

The buttons on the handheld play the pads. The screen is not a keyboard: touching a pad on it only selects that pad, so the display can be used for sound selection and looping while both hands stay on the buttons. Sounds can overlap, and the label in the footer shows the last one played. Stop all silences everything, including loops. The volume slider on the home screen is the master volume and is saved with the other settings.

The home screen follows the HiChord screen layout: a chord readout on top, then three menu tabs, then the pad strip. The readout names what is sounding, such as `C`, `Am`, `C7` or `C/G` for an inversion, and lists the pads underneath. It is an LCD-style display, not a control.

The three tabs are Loops, Key and Sound. They change what the panel under the chord readout shows, the way the menu buttons do on a HiChord, and they never stop the sound. Press Esc or Stop all whenever you want silence.

The pads are a C major run: C3 and D3 on the two long keys, E3, F3 and G3 on the middle row, A3, B3 and C4 on the bottom row. The same layout is used for the key map in Settings.

On a computer, the keyboard stands in for the buttons: `1` and `2` are the long keys, `3` to `5` the middle row, `6` to `8` the bottom row, and `Esc` stops every sound. These keys work on any screen, so the instrument keeps playing while you browse the library or change settings. They are ignored while you are typing in a search or rename field, and no sound is triggered by key repeat when a key is held down.

The keys can be changed on the Key tab of the home screen: select a pad, press Set key, then press the key you want. Settings has the same map for the whole board.

In Settings, click a pad, press the key you want, then save. If the key already plays another pad, the two pads swap; Backspace clears a key so the pad has none, and Restore default keys puts the original layout back.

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

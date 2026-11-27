# SoundFonts

PiChord plays this folder with FluidSynth when Settings -> Sound engine is set to FluidSynth SoundFont.

Drop any General MIDI `.sf2` file here and it is picked up automatically. `~/PiChord/soundfonts/` is searched too, which keeps big banks out of the repository. A smaller bank keeps the Pi's memory and load time down; full General MIDI banks work but are usually around 140 MB and stay resident once loaded.

FluidR3_GM.sf2, which ships with most Linux distributions as `fluid-soundfont-gm`, is a good starting point. The file from `/usr/share/sounds/sf2/` is found without copying anything here.

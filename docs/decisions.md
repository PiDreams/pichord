# Decisions

These are the answers to the open questions in the planning checklist. Each one can be revisited, but the code follows them until it is changed here.

## Application stack

Python 3.11+ with PySide6. The interface, audio and file layers stay in separate packages so the audio and library code can be tested without a display.

## Audio backend

sounddevice (PortAudio) with soundfile (libsndfile) for decoding. It is the one output path, and it is checked at startup. libsndfile 1.2 and newer decodes MP3, so FFmpeg is only a fallback for unusual files. If no device opens, the app still starts and shows the reason instead of crashing.

Sample rate: the engine runs at 44.1 kHz, or 48 kHz if the device refuses 44.1. Samples are resampled in memory with linear interpolation. WAV input of any common sample rate, bit depth and channel count is accepted; mono is played on both channels, extra channels are dropped.

## First release scope

Sample playback only. No synthesis, chords, scales, pitch shifting, effects, looping or recording. Pads map one sample each, with per-pad volume. Overlapping playback is supported.

## The 100 MB limit

Per imported file. The check runs before any copy, applies to WAV and MP3, and is also enforced when a file is queued for upload.

## PiChord Sharing

First release is the client and the offline queue. PiDream Studios hosting is planned, not part of 0.1.0. We do not run our own server here.

No user accounts in the first release. An optional bearer token can be configured in settings; the service can require one.

Sharing sends individual samples, not packs. Downloading other people's samples is deferred until the service and moderation policy exist.

## File transfer

USB storage plus SSH/SFTP to the `~/PiChord` folder. No web file server on the device. `docs/file-transfer.md` covers both.

## Model scope

- Standard: everything in this repository.
- Mini: reduced pad count and a smaller interface; shares audio, library and storage modules.
- Pro: Standard plus extra controls and mappings; the pad layout module is the extension point.
- Studio: flagship combination, considered after Standard is stable.

## Target system

Raspberry Pi OS 64-bit (Bookworm or newer) with the desktop session, Python 3.11. Minimum supported release is Bookworm. Each release records the tested OS build and Python version in its notes.

## Updates

Software is updated by pulling the tagged release and reinstalling the virtual environment on the device. Updates are not pushed automatically. The previous release stays available as a Git tag so a rollback is a checkout and reinstall.

## Settings and metadata

`settings.json` holds user settings in a versioned document, validated on load and saved atomically. SQLite holds sample metadata, pad mappings and the upload queue. Audio files always live in the filesystem, never as blobs in the database.

## Format support

WAV and MP3. Other formats are rejected with a clear message rather than converted silently.

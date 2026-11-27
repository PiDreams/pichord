# Architecture

## Overview

PiChord is a single desktop application. A `QApplication` owns the window and screens, and everything else is plain Python that can be tested without Qt.

```
run.py / python -m app
  app.main            startup, wiring, shutdown
    app.context       shared references to services
    app.ui            screens, widgets, theme, boot animation
    app.audio         decoder and mixing engine
    app.input         pad layout and assignments
    app.library       sample files and metadata
    app.storage       SQLite and settings
    app.sharing       queue, client, sync worker
    app.system        logging and diagnostics
```

## Startup

`build_context()` creates the data folders, opens the database, applies migrations, loads settings, starts the audio engine, builds the library, pad map and queue, and recovers any upload that was interrupted by the last shutdown. Audio failure is recorded and shown in the interface; it does not stop the app.

The window is then created, the boot animation plays unless it is disabled, and the sync worker starts if sharing is configured and enabled.

## Data folder

```
~/PiChord/
  samples/       user audio, subfolders allowed
  imports/       incoming transfer location
  exports/       copies for transfer out
  recordings/    reserved
  cache/         decoded audio cache
  logs/          pichord.log and diagnostics reports
  pichord.db     SQLite
  settings.json  versioned settings document
```

Set `PICHORD_HOME` to move the whole tree.

## Audio

`app/audio/decoder.py` turns a file into a float32 stereo array with soundfile, falling back to FFmpeg for MP3 when libsndfile fails. `app/audio/engine.py` keeps decoded samples in a small cache, resamples to the device rate, and mixes active voices into a preallocated output block from the PortAudio callback.

Each voice starts at position zero and is removed when its last frame is mixed. Volume is per voice and master volume is applied at mix time, so changing the master never restarts a sound. When no device is available the engine reports `last_error` and the interface disables triggering.

## Library

`app/library/library.py` copies an accepted file into `samples/` through a `.part` staging file, so an interrupted import never leaves a half-written sample in place. The database row is written after the copy; if the insert fails the file is removed.

Duplicate detection uses a SHA-256 of the first megabyte plus the file size, stored as a fingerprint. Names are sanitised for the filesystem and kept unique by appending a counter. Renaming and moving a sample update any queued upload that points at the old path.

## Storage

SQLite is opened per operation with foreign keys, WAL and a busy timeout. Schema changes are numbered entries in `MIGRATIONS` applied against `PRAGMA user_version`, so an upgrade runs only the missing steps.

Tables:

- `samples` metadata, fingerprint, relative filename
- `key_mappings` pad to sample, with volume
- `upload_queue` state machine, attempts, idempotency key, next attempt time

Settings live in `settings.json` because they are small, ordered and easy to inspect; the database holds records that grow.

## Upload queue

States are `queued`, `uploading`, `completed`, `failed` and `cancelled`.

- `enqueue` computes an idempotency key from the sample, filename and size, so repeated requests do not duplicate a row.
- A worker claims one entry at a time with a conditional update, uploads, then records the receipt.
- Temporary failures (network, 5xx, 408, 429) return the entry to `queued` with exponential backoff capped at 30 minutes, up to six attempts.
- Permanent failures (other 4xx, missing file) end in `failed` and are retried only when the user asks.
- A startup pass moves any `uploading` rows back to `queued`, which covers crashes and power loss.

The local sample file is never deleted by a successful upload.

## Interface

The window is a navigation rail plus a stacked widget with five screens: home, library, files, sharing and settings. Screens talk to services through `AppContext` and report through Qt signals, so no screen touches the database directly.

Themes are palette dictionaries in `app/ui/theme.py` rendered into one stylesheet. The boot screen is a `QWidget` that paints a pixel cat and the logo, and emits `finished` after about three seconds or on a touch.

## Logging and diagnostics

`app/system/logging_setup.py` writes rotating logs under `logs/`. On exit a JSON diagnostics report records app version, Python and OS version, audio state, storage usage and library size. Credentials and file contents are never logged.

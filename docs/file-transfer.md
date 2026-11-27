# Moving samples on and off the device

Two supported methods. Both use the same folders, so samples imported on a computer appear in the library only after you import them in the app.

## USB storage

1. Copy WAV or MP3 files onto a USB stick. Keep each file under 100 MB.
2. Plug the stick into the Pi. Raspberry Pi OS mounts it under `/media/<user>/<label>`.
3. Copy the files into the import folder:

```
mkdir -p ~/PiChord/imports
cp /media/pichord/USB/*.wav ~/PiChord/imports/
sync
umount /media/pichord/USB
```

4. In PiChord, open Library, choose Import samples and pick files from `~/PiChord/imports`.

To take samples the other way, select them in Library and note their names, or copy them from `~/PiChord/samples` onto the stick:

```
cp ~/PiChord/samples/*.wav /media/pichord/USB/
```

The app never writes into a mounted stick by itself.

## SSH and SFTP

Enable SSH in Raspberry Pi Imager or `raspi-config`. From the computer:

```
sftp pichord@raspberrypi.local
sftp> cd PiChord/imports
sftp> put kick.wav
sftp> get samples/kick.wav
```

Or with `scp`:

```
scp kick.wav pichord@raspberrypi.local:PiChord/imports/
scp pichord@raspberrypi.local:PiChord/samples/kick.wav .
```

A graphical client such as FileZilla or WinSCP works the same way with SFTP on port 22. Never enable an unauthenticated file service.

## What stays out of transfers

Only `samples/`, `imports/` and `exports/` are meant for user files. Do not copy `settings.json` to another device: it can contain a sharing token. Do not share the `logs/` folder, which records device paths and errors. `pichord.db` belongs to this device and should only be copied as part of a full backup.

## Large files

A 100 MB file takes a while over Wi-Fi. Let the transfer finish before importing. PiChord copies to a `.part` file first, so an interrupted import leaves nothing behind, but an interrupted transfer can leave a partial file in `imports/` that you should delete.

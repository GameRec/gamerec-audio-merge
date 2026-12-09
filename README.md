# GameRec Audio Track Merger

A lightweight desktop utility with a custom dark GameRec UI that merges multiple audio tracks inside video files (e.g. OBS Studio multi-track `.mkv` / `.mp4` recordings) into a single stereo track without re-encoding the video stream.

## Features
- **Drag & Drop Queue:** Drop multiple video files at once onto the window.
- **Lossless Video Copy:** Uses `-c:v copy` so video quality stays untouched and processing takes only a few seconds.
- **Automatic Track Detection:** Detects any number of audio tracks (`ffprobe`) and mixes them cleanly (`amix` with `normalize=0` to preserve original volume levels).
- **Safe Output Naming:** Saves to a custom directory or next to the original file with a `_merged` suffix (auto-incrementing `_merged_1`, `_merged_2`, etc. to prevent overwriting).
- **Bilingual UI:** Switch between **English (EN)** and **Polish (PL)** on the fly.

## Requirements & Setup (Standalone `.exe`)
1. Download the latest `gamerec_audio_merger.exe` from the **Releases** page.
2. Download **FFmpeg** (`ffmpeg.exe` and `ffprobe.exe` — e.g. from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or copy them from your OBS Studio installation folder).
3. Place `ffmpeg.exe` and `ffprobe.exe` in the **same folder** as `gamerec_audio_merger.exe` (or add them to your system `PATH`).

## Running from Source
```bash
pip install customtkinter tkinterdnd2 pillow
python gamerec_audio_merger.py
```

## Building .exe (PyInstaller)
```Bash
pyinstaller --noconsole --onefile --icon="icon.ico" --add-data "icon.png;." --add-data "icon.ico;." --collect-all tkinterdnd2 --collect-all customtkinter gamerec_audio_merger.py
```
## Support
Website: gamerec.org

Support the project: Buy me a coffee on Ko-fi [GameRec](https://ko-fi.com/gamerec)

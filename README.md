 <img src="https://raw.githubusercontent.com/shubh-ssj/yt-downloader/main/assets/banner.png" width="100%" alt="Banner"/>

# YT Downloader

A clean, fast YouTube downloader with a dark neon GUI built on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp) and PyQt6.

![YT Downloader](screenshot.png)

---

## Features

- Download videos up to 4k resolution
- Download audio as MP3 with embedded thumbnail
- Download native audio in original format (no re-encoding)
- Download entire playlists (video or MP3) — private/unavailable videos are skipped automatically
- Playlist download archive — already downloaded videos are never re-downloaded
- Download subtitles (English, auto-converted to SRT)
- Download thumbnails as JPG
- Export chapter timestamps — automatically formatted and saved as a readable text file
- Download clips by specifying a time range 
- One-click folder open after every download
- Built-in yt-dlp updater
- Node.js JS challenge solving for better compatibility

---

## Installation

Download the latest installer from the [Releases](../../releases) page and run it. The installer will:

- Automatically download and install Python if not present
- Automatically download and install Node.js if not present
- Bundle yt-dlp, ffmpeg, and ffprobe — no manual setup needed

---

## Building from Source

If you want to build it yourself:

**1. Clone the repo**
```
git clone https://github.com/shubh-ssj/yt-downloader.git
cd yt-downloader
```

**2. Download the required binaries and place them in the project folder**
- [yt-dlp.exe](https://github.com/yt-dlp/yt-dlp/releases/latest)
- [ffmpeg.exe + ffprobe.exe](https://www.gyan.dev/ffmpeg/builds/) — grab the essentials build

**3. Install PyInstaller**
```
pip install pyinstaller
```

**4. Build the exe**
```
pyinstaller --onefile --windowed --icon=yt_downloader.ico --name="YT DL" --version-file=version.txt yt_downloader.py
```

**5. Compile the installer**
Compile the installer with a software of your choice.

---

## Requirements (for running from source)

```
pip install PyQt6
```

Plus `yt-dlp.exe`, `ffmpeg.exe`, `ffprobe.exe`, and `node.js` in the same folder as the script.

---

## Developer

**SSJ**
magnusshadowmend@gmail.com
github.com/shubh-ssj

---

## Acknowledgments

**FFmpeg**
This software uses [FFmpeg](https://ffmpeg.org), a powerful multimedia framework licensed under the [LGPL 2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html). FFmpeg is an incredible open source project — if you find it useful, consider [supporting the FFmpeg project](https://ffmpeg.org/donations.html).

**yt-dlp**
This software uses [yt-dlp](https://github.com/yt-dlp/yt-dlp), a feature-rich command-line audio/video downloader released into the public domain under the Unlicense. An outstanding project that makes tools like this possible.

**Icons**
Icons by Icon8.com (https://icons8.com)


---

## License

Copyright (c) 2026 SSJ. All rights reserved.
See [LICENSE](LICENSE) for details.

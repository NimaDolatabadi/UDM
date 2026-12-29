<p align="center">
  <img src="assets/logo.svg" width="128" alt="UDM logo: a solid blue umbrella whose handle is a download arrow">
</p>

<h1 align="center">UDM - Umbrella Download Manager</h1>

<p align="center">
  One free, open-source app for files, streaming video, and torrents<br>
  on macOS, Windows, and Linux.
</p>

<p align="center">
  <a href="https://github.com/NimaDolatabadi/UDM/releases/latest"><img src="https://img.shields.io/github/v/release/NimaDolatabadi/UDM?label=release&color=2f81f7" alt="Latest release"></a>
  <a href="https://github.com/NimaDolatabadi/UDM/actions/workflows/ci.yml"><img src="https://github.com/NimaDolatabadi/UDM/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
</p>

<p align="center">
  <a href="#install">Install</a> |
  <a href="#features">Features</a> |
  <a href="#browser-extension">Browser extension</a> |
  <a href="#run-from-source">Run from source</a> |
  <a href="#documentation">Documentation</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/udm-dark.png">
  <img src="docs/images/udm-light.png" alt="The UDM window with three downloads in progress and one queued">
</picture>

## Install

Download the package for your system from the
[latest release](https://github.com/NimaDolatabadi/UDM/releases/latest):

| System | Package | How to install |
| ------ | ------- | -------------- |
| macOS 15 or later, Apple silicon | `UDM-<version>-macos-arm64.dmg` | Open it and drag UDM to Applications |
| macOS 15 or later, Intel | `UDM-<version>-macos-x86_64.dmg` | Open it and drag UDM to Applications |
| Windows 10 or later | `UDM-<version>-windows-x64-setup.exe` | Run it, or use the portable `.zip` |
| Debian and Ubuntu | `udm_<version>_amd64.deb` | `sudo apt install ./udm_<version>_amd64.deb` |
| Fedora and RHEL | `udm-<version>-1.x86_64.rpm` | `sudo dnf install ./udm-<version>-1.x86_64.rpm` |
| Arch Linux | `udm-<version>-1-x86_64.pkg.tar.xz` | `sudo pacman -U ./udm-<version>-1-x86_64.pkg.tar.xz` |

The macOS app is not notarized by Apple. If macOS blocks the first launch, open
System Settings > Privacy & Security and choose Open Anyway.

## Features

### Downloads

- **Fast transfers:** splits each file across several connections, 8 by default,
  and falls back to one when the server does not support it.
- **Tidy folders:** sorts files into folders by type, using rules you can edit.
- **You choose first:** each new link asks for its name and folder, then Start
  Now or Download Later. You can turn the prompt off.
- **Queues and schedules:** limits how many downloads run at once, and runs
  queues only on the dates, times, and days you pick.
- **Links from anywhere:** paste, drag and drop, or let UDM offer the links you
  copy.

### Streaming video

- Downloads video from YouTube and the many other sites
  [yt-dlp](https://github.com/yt-dlp/yt-dlp) supports, plus HLS and DASH streams.
- Lets you pick the quality, or audio only. FFmpeg is included.
- Does not support DRM-protected services.

### Torrents

- Opens magnet links and `.torrent` files without a separate torrent app.
- Pauses, resumes, and keeps its progress when you restart UDM.
- Stops seeding when a torrent finishes.

### Finding files on websites

- **Site Grabber** lists the media, documents, and other files on a page, with
  filters.
- **Bulk Recursive** follows a site's own pages and collects the file types you
  choose.

### At home on your desktop

- **Tray or menu bar icon** that follows your system colors and shows when UDM is
  downloading, uploading, or paused.
- **Tray menu** with live progress, Pause All or Resume All, and your last five
  downloads.
- **Notifications** when a download finishes. On macOS and Linux, click one to
  show the file.
- **Opens at login** if you want it to, through your system's own startup
  settings.
- **Light and dark themes** that can follow your system.
- **Five languages:** English, French, Italian, Persian, and Russian.

### Network

- HTTP and SOCKS5 proxies, with a username and password if needed. Torrents do
  not use the proxy yet.
- Custom DNS servers for file downloads.

## Browser extension

UDM Capture sends downloads from your browser to UDM, along with the cookies they
need. It also adds a Download button to videos, with a list of qualities.

It works with Chrome, Edge, Brave, Vivaldi, Opera, Arc, Chromium, Firefox, and
Safari (macOS). It is not in the browser stores yet, so you load it by hand:

1. Start UDM and open Options > Browser.
2. Choose your browser, then Developers > Install from Source. In Safari, choose
   Install for Safari.
3. Finish in the browser:
   - **Chrome, Edge, and other Chromium browsers:** on the extensions page, turn
     on Developer mode, click Load unpacked, and choose the folder UDM shows.
   - **Firefox:** open `about:debugging#/runtime/this-firefox`, click Load
     Temporary Add-on, and choose `manifest.json` in that folder. Firefox removes
     it when it quits.
   - **Safari:** turn on Settings > Advanced > Show features for web developers,
     then Developer > Allow unsigned extensions, and enable UDM Capture under
     Extensions. Safari turns unsigned extensions off when it quits.

The Status row in Options > Browser shows when the extension is connected. After
updating UDM, install the extension again and reload it in the browser.

The connection has been used mostly on macOS so far. Please
[report problems](https://github.com/NimaDolatabadi/UDM/issues) on Windows or
Linux. See [Browser Integration](docs/browser-integration.md) for the details and
limits.

## Run from source

You need Git and Python 3.12, the version UDM is tested with.

```bash
git clone https://github.com/NimaDolatabadi/UDM.git
cd UDM
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python MACDM.py
```

On Windows, create the environment with `py -3.12 -m venv .venv` and activate it
with `.venv\Scripts\activate`.

Run the tests with:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -v
```

Set `UDM_DEV=1` when you start UDM to reload the theme whenever you edit a file in
`udm/ui/theme/`.

## Documentation

| Guide | What it covers |
| ----- | -------------- |
| [Browser Integration](docs/browser-integration.md) | The extension, its limits, and how it talks to UDM |
| [Torrents](docs/torrents.md) | Adding and controlling torrents, and saved progress |
| [Packaging and Releases](docs/packaging.md) | Building the installers and publishing a release |
| [Architecture](docs/architecture.md) | How the code is organized |
| [Design System](docs/design-system.md) | Themes, icons, and interface rules |
| [Project Log](PROJECT_LOG.md) | What changed in each version |

## Planned

- Browser extensions in the official stores, including a signed Safari version.
- Speed limits, overall and per download.
- Queue ordering.
- Seeding, port, and per-file options for torrents, and proxy support.

## Contributing

Bug reports and pull requests are welcome. Read [AGENTS.md](AGENTS.md) first for
the project's rules on code, documentation, and versioning.

Download only content you have the right to use.

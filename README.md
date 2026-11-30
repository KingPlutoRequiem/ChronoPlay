<p align="center">
  <img src="chronoplay.png" alt="ChronoPlay PC Logo" width="112" />
</p>

<h1 align="center">ChronoPlay PC</h1>

<p align="center">
  <strong>Version 2.7.0</strong> &middot; Lightweight, portable PC game launcher, automatic playtime tracker, metadata manager, and config vault for Windows.<br/>
  Built with Python, Edge WebView2 (PyWebView), and native Win32 APIs.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.7.0-5e6ad2" alt="Version 2.7.0" />
  <img src="https://img.shields.io/badge/platform-Windows%2010%20%2F%2011%20(x64)-0078d4" alt="Windows 10 / 11" />
  <img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/license-MIT-16a34a" alt="MIT License" />
</p>

---

**ChronoPlay PC** unifies Steam, Epic Games, GOG, Xbox, Ubisoft, and standalone DRM-free PC games into a single fast, local-first desktop launcher—with no account logins, cloud lock-in, or background DRM bloat. Library data, artwork caches, custom fonts, and save backups live portably beside the executable in readable JSON and local folders.

## Table of Contents

- [Screenshots](#screenshots)
- [Feature Overview](#feature-overview)
- [Download & Installation](#download--installation)
- [System Requirements](#system-requirements)
- [Usage & Keyboard Shortcuts](#usage--keyboard-shortcuts)
- [Configuration & Optional APIs](#configuration--optional-apis)
- [Troubleshooting & FAQ](#troubleshooting--faq)
- [Running & Building from Source](#running--building-from-source)
- [Privacy & Security](#privacy--security)
- [Contributing, Attribution & License](#contributing-attribution--license)

---

## Screenshots

> Screenshot captures for **v2.7.0** are staged in [`docs/screenshots/`](docs/screenshots/). Follow [docs/screenshots/README.md](docs/screenshots/README.md) to populate these views cleanly before tagging the public release:

| Home Dashboard | Game Library |
|---|---|
| ![Home Dashboard](docs/screenshots/home.png) | ![Game Library](docs/screenshots/library.png) |
| *Featured hero, Quick Launch strip, Continue Playing, Play Next queue, and weekly activity.* | *Adaptive cover grid with custom artwork, genres, update badges, and quick filters.* |

| Game Details | Statistics & Heatmap |
|---|---|
| ![Game Details](docs/screenshots/game-details.png) | ![Statistics](docs/screenshots/statistics.png) |
| *Overview, screenshots, 4-tab notes, achievements, mod shortcuts, and Config Vault.* | *Date-filtered analytics, streaks calendar heatmap, Level/XP, Mastery tiers, and Wrapped.* |

| Gaming Profile & Card Export | Settings & Smart Collections |
|---|---|
| ![Profile Card Studio](docs/screenshots/profile-export.png) | ![Settings](docs/screenshots/settings.png) |
| *Live `<canvas>` Gamer Identity Card designer with high-res PNG and HTML export.* | *10-tab dark-themed settings with density, theme, notification, and API key controls.* |

---

## Feature Overview

### Library Management
- **Multi-Source Game Importing:** Run **Auto-Scan PC** (Steam `libraryfolders.vdf`, Epic Games `.item` manifests, GOG, Xbox, Ubisoft, plus custom folders), **Drag & Drop** `.exe` files onto the window, or add executables and launcher URIs manually (`+ Add Game`).
- **IGDB Metadata *(Optional API Keys)*:** Official `api.igdb.com/v4` integration via Twitch OAuth2 retrieves summaries, release dates, genres, developers, publishers, categories, platforms, ratings, franchises, official links, covers, and screenshots—with a manual **Match Game (IGDB)** picker when titles are ambiguous.
- **SteamGridDB Artwork *(Optional API Keys)*:** Browse and filter grids, vertical covers, heroes, logos, and icons (`Choose Artwork`), with `customArt` locks so manual picks are never overwritten and SHA-1 deduplication in `game_assets/`. *(Falls back to public Steam / PCGamingWiki data when IGDB/SGDB keys are unconfigured unless Offline Mode is enabled.)*
- **Collections, Smart Collections & Duplicate Merger:** Custom categories, Favorites, **Play Next** queue, rule-based `AND`/`OR` **Smart Collections** with live match preview, multi-select bulk actions (`Ctrl+A`), and **Find Duplicates** merger.
- **Search, Filter & Sort:** Instant command-palette **Advanced Search** (`Ctrl+K` / `Ctrl+Shift+F`), toolbar filtering (Installed, Favorites, Unplayed, Updates Available, Broken Shortcuts), sorting, and a filtered random game picker.

### Game Tracking & Analytics
- **Automatic Playtime & Process Detection:** Low-overhead tracker monitors game processes by PID once active, supports **Alt-Tab Auto-Pause**, caps sleep/hibernation spikes, and saves 30-second crash-recovery checkpoints (`activeSession`) plus clean flushing on window close and tray exit.
- **Comprehensive Statistics Page:** Filter across **This Week**, **This Month**, **Last 30 Days**, **This Year**, **All Time**, or **Custom Range** across **Overview**, **Streaks**, **Level & XP**, **Mastery Tiers**, **Milestones**, **Sessions**, and **My Wrapped**—100% derived from locally recorded sessions.
- **Personal Achievements & Game History:** Per-game checklist tracking, automatic chronological event timeline (`Timeline & History`), CSV/JSON session export, and shareable standalone **HTML Stats** & **My Wrapped** reports.

### Personalization & Presentation
- **Dedicated Home vs. Library Views:** Landing **Home** dashboard with customizable/reorderable sections, featured hero selection, and **Explainable Recommendations** (offline rule-based suggestions with Dismiss/Exclude controls) kept separate from the full **Library**.
- **Dual UI Style & 8 Themes:** Switch live between **Desktop (Clean)** and **Frosted Glass (Original)** across 8 themes (**Light Bright**, **Light Dimmed**, **Graphite Dark**, **Slate**, **Rose & Cyan**, **Emerald**, **Amber**, and Windows DWM Acrylic **Translucent Glass**).
- **Typography, Layout & Compact Mode:** Built-in font stacks plus `.ttf`/`.otf`/`.woff`/`.woff2` custom font importing, **UI Density**, **Border Intensity**, **Animation Level**, card badge visibility toggles, persistent monitor-safe window bounds, and `450x740` **Compact Mode**.
- **Gaming Profile & Identity Card Studio:** Local player profile with avatar, bio, showcase games, and interactive PNG (`1x`/`2x` across Discord, Social, Square, Showcase, and Wallpaper presets) + standalone HTML card export.

### Utility Features
- **Save & Config Backup Vault:** Link save folders or `.ini`/`.cfg` presets per game to create labeled snapshots and restore or prune backups inside `config_vault/`.
- **Storage Management & Update Tracking:** Inspect per-game install folder sizes, drive usage bars, shared/missing paths (`Storage`), and Steam build/`ISteamNews` patch status + Windows PE file versions without fabricated version claims.
- **Notifications, Shortcuts & Undo:** Deduplicated notification inbox with per-category toggles (`Updates`, `Achievements`, `Backups`, `Library`) and optional Windows tray balloons, **Mod Shortcuts**, 4-tab personal notes, `Alt+1`–`Alt+9` Quick Launch, and a 15-step **Undo (`Ctrl+Z`)** stack.
- **Gamepad Navigation & Optional Hardware Telemetry:** W3C Gamepad API controller navigation (auto-paused during active games) and opt-in CPU/RAM/NVIDIA GPU (`psutil` + `nvml.dll`) + **RTSS** live FPS monitoring (`perfStats` saved per game).

---

## Download & Installation

1. Open the GitHub **Releases** page for **`v2.7.0`** and download **`ChronoPlay-v2.7.0-win64.zip`**.
2. Extract the archive into a **writable folder** such as `C:\Games\ChronoPlay\` or `D:\Apps\ChronoPlay\` *(avoid `C:\Program Files\` so portable JSON files and `config_vault/` can write without admin rights)*.
3. Run **`ChronoPlay.exe`**.

For detailed first-time setup, SmartScreen guidance, API key configuration, and upgrading from `v2.5.x` / `v2.6.x`, see **[docs/INSTALLATION.md](docs/INSTALLATION.md)** and **[docs/releases/2.7.0.md](docs/releases/2.7.0.md)**.

---

## System Requirements

| Requirement | Details |
|---|---|
| **Operating System** | Windows 10 (64-bit) or Windows 11 (64-bit) |
| **Desktop Runtime** | Microsoft Edge WebView2 Runtime *(pre-installed on Windows 11)* |
| **Permissions** | Standard user account with write permission to ChronoPlay's extract directory |
| **Internet Access** | Optional — works fully offline; internet needed only for IGDB, SteamGridDB, Steam Store/News updates, or PCGamingWiki lookups |
| **Source Execution** | Python 3.10+ with dependencies in [`requirements.txt`](requirements.txt) |
| **Optional Telemetry** | NVIDIA GPU utilization uses system `nvml.dll`; live FPS readout requires RivaTuner Statistics Server (`RTSS`) running locally |

---

## Usage & Keyboard Shortcuts

| Input | Action |
|---|---|
| `Ctrl + K` or `Ctrl + Shift + F` | Open Advanced Search command palette |
| `Ctrl + F` | Focus Library search bar |
| `Ctrl + A` | Select all visible games in Library (outside text fields) |
| `Ctrl + Z` | Undo last removal, edit, bulk change, merge, reorder, or clear |
| `Alt + 1` .. `Alt + 9` | Launch Quick Launch pinned games |
| `Double-click` game | Launch game (or locate missing `.exe`) |
| `Right-click` game | Context menu (`Play`, `Open folder`, `Edit`, `Quick Launch`, `History`, `Remove`) |
| `Drag & drop .exe` | Add executable directly to Library |
| `Esc` | Close active modal/menu, clear selection, or navigate back |

---

## Configuration & Optional APIs

- **Portable Data Files** *(created beside `ChronoPlay.exe`)*: `chronoplay_pc_data.json`, `chronoplay_executables.json`, `chronoplay_meta_cache.json`, `config_vault/`, `game_assets/`, and `custom_fonts/`.
- **API Credentials** *(stored separately for security)*: `%LOCALAPPDATA%\ChronoPlay\api_credentials.json` (or `IGDB_CLIENT_ID`, `IGDB_CLIENT_SECRET`, `STEAMGRIDDB_API_KEY` environment variables), configurable in **Settings -> Library -> API Keys**.
- **Offline-First Toggle:** Enable **Settings -> Library -> Offline Mode** to prevent all outbound metadata, artwork, and update requests.

---

## Troubleshooting & FAQ

- **Why does Windows Defender SmartScreen warn on first launch?**  
  Open-source builds without a commercial Authenticode certificate can trigger SmartScreen. Verify the download came from official GitHub Releases, click **More info**, and select **Run anyway**.
- **Why isn't playtime tracking for a game?**  
  Confirm **Settings -> Tracking & Perf -> Playtime Tracking** is `ON`, check that the game's `Exe Name` matches the actual game binary (some launchers spawn a child `.exe`), and note **Alt-Tab Auto-Pause** pauses timers when minimized or unfocused.
- **Why do some standalone games show `Unverified` in Update Tracking?**  
  ChronoPlay reads authoritative Steam `appmanifest_*.acf` manifests, Steam News announcements, and local Windows PE `FileVersion` headers without guessing patch versions for DRM-free binaries.
- **What happens if port `8765` is occupied?**  
  In `v2.7.0`, ChronoPlay automatically binds to an available ephemeral localhost port.
- **Does Translucent Glass affect gaming FPS?**  
  Desktop DWM acrylic compositing uses GPU compositor overhead and triggers a confirmation warning before enabling. Leave **Gaming Power-Saver Mode** (`performanceMode`) enabled or use **Slate** / **Graphite Dark** / **Light** for zero-overhead opaque rendering.

---

## Running & Building from Source

```powershell
# Clone repository, then install dependencies:
pip install -r requirements.txt

# Run from source (or double-click start.bat):
python game_tracker_daemon.py

# Syntax check:
python -W default -m py_compile game_tracker_daemon.py

# Build portable Windows executable:
python -m PyInstaller ChronoPlay.spec --noconfirm
```

The portable bundle outputs to `dist\ChronoPlay\ChronoPlay.exe`. Pushing a `v*` tag triggers [`.github/workflows/build.yml`](.github/workflows/build.yml) to build and attach `ChronoPlay-<tag>-win64.zip` automatically.

---

## Privacy & Security

ChronoPlay binds strictly to `127.0.0.1`, validates `Host`/`Origin`/`Referer` hostnames on `POST` endpoints, restricts launch URIs to recognized game-launcher schemes, isolates optional API credentials in `%LOCALAPPDATA%`, and sends zero telemetry. Full details and vulnerability reporting instructions are in **[SECURITY.md](SECURITY.md)**.

---

## Contributing, Attribution & License

- **Releases & Changelog:** [CHANGELOG.md](CHANGELOG.md) &middot; [v2.7.0 Release Notes](docs/releases/2.7.0.md)
- **Bug Reports & Feature Requests:** Use the templates in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/bug_report.yml)
- **Contributing:** Read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md)
- **Third-Party Libraries (`requirements.txt`):** `pywebview` (BSD-3-Clause), `requests` (Apache-2.0), `psutil` (BSD-3-Clause), `pywin32` (PSF), `pyinstaller` (GPL-2.0 with bootloader exception)
- **Optional Data Providers:** IGDB API v4, SteamGridDB API v2, Steam Web API, PCGamingWiki
- **Author & License:** Created by [KingPlutoRequiem](https://github.com/KingPlutoRequiem) &middot; Released under the [MIT License](LICENSE).

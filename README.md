<p align="center">
  <img src="chronoplay.png" alt="ChronoPlay Icon" width="120" />
</p>

<h1 align="center">ChronoPlay PC</h1>

<p align="center">
  A lightweight, portable, frosted-glass PC game launcher, automatic scanner, playtime tracker, and config vault for Windows.<br/>
  Built with Python, PyWebView (Edge WebView2), and native Win32 APIs.<br/>
  <strong>Made by <a href="https://github.com/KingPlutoRequiem">KingPlutoRequiem</a></strong>
</p>

---

## Overview

**ChronoPlay PC (v2.6.0)** brings your entire PC game library—Steam, Epic Games, GOG, Xbox, and standalone DRM-free folders—into a single sleek desktop launcher without bloat, logins, or background DRM overhead. Everything is stored portably alongside the app in JSON and local folders.

## Key Features

### Frosted-Glass Multi-Theme UI
- **7 Built-in Glass Themes:**
  - **Dimmed White Glass** (`iphone`)
  - **Dark Mode Glass** (`dark`)
  - **Midnight Glass** (`indigo`)
  - **Cyberpunk Neon** (`cyberpunk`)
  - **Emerald Forest** (`emerald`)
  - **Solar Amber** (`amber`)
  - **Transparent Frosted Glass** (`transparent`) — uses Windows 11 DWM Acrylic (`DWMWA_SYSTEMBACKDROP_TYPE`) / Win10 Composition blur + alpha-transparent WebView2 so your desktop blurs behind the app (includes a performance warning prompt before enabling).
- **Custom Backgrounds & Accent Colors:** Override accent color globally, pick any wallpaper or game hero art as your app backdrop, and tune background blur & dimming sliders live.
- **Adaptive Library Grid & List View:** Automatically adapts card sizing based on library size (`1` featured card, `2–3` large cards, `4–10` medium cards, `11+` compact grid), or lock to `Compact`, `Medium`, `Large`, or compact `List View`.
- **Intentional Empty State:** Centered Welcome view (`+ Add Your First Game`, `Auto-Scan PC`, and drag-and-drop `.exe` hint) when the library is empty.

### Game Library, Scanner & Online Metadata
- **Auto-Scan PC:** Scans Steam (`libraryfolders.vdf` + standard paths), Epic Games manifests, GOG, Xbox, and custom user-added folders, automatically matching main `.exe` binaries and listing ambiguous folders for quick selection.
- **HD Artwork Fetching (Steam CDN):** Automatically fetches slot-appropriate art instead of cropping small headers:
  - `capsule_616x353.jpg` for library grid cards
  - `library_hero.jpg` (or screenshot/background fallback) for wide Game Details hero banners
  - `library_600x900_2x.jpg` portrait posters for Game Details
- **Online Game Notes Scanner (Steam Store + PCGamingWiki):** Automatically or on-demand (`🌐 Scan Online`) fetches game overview, developer/publisher, release date, controller/DirectX info, config file paths, and save game locations into each game's **Game Notes**.
- **Search, Filter, Sort & Custom Categories:** Live search (`Ctrl+F`), **Random Game** picker (`🎲`), broken shortcut detection badge, duplicate game merger, status/genre filters, sorting (`Recently Played`, `Name A→Z`, `Genre`, `Most Played`, `Most Sessions`), custom categories, Favorites, inline **+ Quick Add**, and **Multi-Select** bulk move/edit/pin/remove (`Ctrl+A` / toolbar toggle).

### Dedicated Game Details, Mod Shortcuts & Save Backup Manager
- **Game Details Page:** Single-click any game to open its hero header, total playtime, session count, last played, executable path + **Open Folder**, per-game **Launch Arguments**, tabbed **Personal Game Notes** (**General / Overview**, **Builds**, **Tips & Reminders**, **Story Notes** + `Save Notes` & `Scan Online`), **Mod Shortcuts & Folders** (link mod managers `.exe`, mod folders, or Nexus/URL links), **Personal Achievements** checklist, and **Game Session History**.
- **Save & Config Backup Manager:** Link save-game folders or `.ini`/`.cfg` presets per game, create labeled timestamped snapshots, view **Backup History**, and restore or delete any snapshot cleanly inside `config_vault/`.

### Launching, Tracking, Gaming Timeline & Undo
- **Dedicated Quick Launch:** Right-click any game → **Add to Quick Launch** (independent of Favorites), reorder via drag-and-drop or `↑`/`↓` hover arrows, hover `▶` play button, and `Alt+1`–`Alt+9` global shortcuts inside the app.
- **Gaming Timeline:** Dedicated sidebar tab showing playtime totals per game and chronological session logs across **Past 7 Days**, **Past 30 Days**, **Past Months**, and **All Time**.
- **Undo Actions (`Ctrl+Z`):** Undo accidental removals, edits, Quick Launch rearrangements, merges, or clears right from the toast notification or sidebar.
- **Live Playtime Tracker & Performance Dashboard:** Monitors running game processes automatically with optional **Alt-Tab Auto-Pause**, configurable minimum session duration (`5s`–`60s`), and an optional **Live Hardware Monitor** (**CPU**, **GPU**, **RAM**) in the right panel.
- **Right-Click Context Menu & Bulk Selection:** Right-click any card/row for `Play`, `Open game folder`, `Edit game`, `Add/Remove Quick Launch`, `View play history`, or `Remove from library`. Press `Ctrl+A` (or toggle Multi-Select) to move categories, bulk-edit genre/args, pin, or remove games.
- **Drag & Drop `.exe`:** Drop any `.exe` onto the ChronoPlay window to add it directly.
- **Always-Visible Right Activity Panel:** Shows **Currently Playing** (with live `HH:MM:SS` timer & pause state), **Statistics** (`Total`, `Owned`, `Today`, plus **Share HTML**), optional **Live Hardware** (`CPU`/`GPU`/`RAM`), **Most Played**, **Weekly Activity** bar chart, and **Recent Activity** logs.

### Full 7-Tab Settings Page
- **Appearance:** Theme selector, custom accent swatches/color picker, custom background & blur/dim sliders, card size & card style (`Rounded Glass`, `Sharp Minimal`, `Neon Border`), discovery shelves toggle.
- **Library:** Default view & sort, **Offline Mode (Offline-First)** toggle, duplicate & broken shortcut checks, metadata/notes auto-fetch toggle & **Fetch Missing** batch updater, scan folder manager.
- **Tracking:** Playtime tracking toggle, Alt-Tab auto-pause toggle, minimum session threshold, **Live Performance Dashboard (CPU / GPU / RAM)** toggle, clear session history.
- **Launching:** Global default launch arguments, `Alt+1..9` shortcut toggle, executable manager.
- **General:** Launch on Windows startup (`HKCU\...\Run`), minimize to Windows system tray, **Auto-Optimize While Gaming (Low GPU)**, **Auto-Hide Window When Game Launches**, confirm before removing games/data.
- **Data:** Shareable single-file **HTML stats card** for friends, JSON library backup, CSV session export, JSON restore (`Merge` / `Replace`), reset all data.
- **About:** Version info (`v2.6.0`) and attribution link. See [CHANGELOG.md](CHANGELOG.md) for release history.

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + F` | Focus search bar |
| `Ctrl + A` | Select all visible games (when not typing in a field) |
| `Ctrl + Z` | Undo last library/note/edit/remove action |
| `Double-click` game | Launch game (or locate missing `.exe`) |
| `Right-click` game | Open game context menu |
| `Alt + 1` .. `Alt + 9` | Launch pinned Quick Launch games |
| `Esc` | Close modals/menus, clear selection, or return to library |

---

## Running from Source

Requires **Windows 10 / 11**, **Python 3.10+**, and Microsoft Edge WebView2 Runtime (pre-installed on Windows 11).

```powershell
pip install -r requirements.txt
python game_tracker_daemon.py
```

Or double-click [start.bat](start.bat).

## Building `ChronoPlay.exe`

```powershell
pip install pyinstaller
python -m PyInstaller ChronoPlay.spec --noconfirm
```

The portable build will be output to `dist\ChronoPlay\ChronoPlay.exe`.

---

## Privacy & Local Storage

- ChronoPlay runs completely locally (`127.0.0.1:8765`, with same-origin checks on POST API endpoints) and stores all library, session, and config data beside the executable in `chronoplay_pc_data.json`, `chronoplay_executables.json`, `config_vault/`, and `game_assets/`.
- Outbound HTTPS requests are made only to Steam Store / Steam CDN and the PCGamingWiki MediaWiki API when fetching game metadata, covers, or online notes.
- See [SECURITY.md](SECURITY.md) for vulnerability reporting details.

## Contributing & License

Contributions, bug reports, and feature requests are welcome!
- Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.
- Please follow our [Code of Conduct](CODE_OF_CONDUCT.md).
- Released under the [MIT License](LICENSE).

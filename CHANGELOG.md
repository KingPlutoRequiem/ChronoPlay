# Changelog

All notable changes to **ChronoPlay PC** are documented in this file.

## [v2.6.0] — 2026-11-30 (Feature Pack & Shareable Stats Update)

### New Features
- **Random Game Picker (`🎲`):** Pick a random playable game from your current view or selected collection.
- **Gaming Timeline View:** New dedicated **Gaming Timeline** page showing per-game total playtime and chronological session logs across **Past 7 Days**, **Past 30 Days**, **Past Months**, and **All Time**.
- **Duplicate Detection & Merger:** Improved normalized title/path matching plus a **Find Duplicates** merger (`Settings → Library`) that combines playtime, sessions, mods, and notes cleanly.
- **Broken Shortcut Alert:** Highlights missing executables directly in the library header and Settings with one-click filtering.
- **Enhanced Multi-Select (`☑`):** Added toolbar Multi-Select toggle plus **Move Category** and **Edit Genre/Args** bulk actions alongside `+ Category`, `+ Quick Launch`, and `Remove Selected`.
- **Offline-First Mode:** Explicit **Offline Mode** toggle in `Settings → Library` to guarantee zero outbound requests when desired.
- **Undo Actions (`Ctrl+Z`):** Reversible 15-step undo stack with inline toast **Undo** buttons for removals, edits, bulk actions, merges, reordering, and clears.
- **Save & Config Backup Manager:** Enhanced Config Vault with labeled snapshots, timestamped **Backup History**, per-snapshot restore/delete, and save folder linking.
- **Optional Live Performance Dashboard:** Right-panel **CPU**, **GPU** (via direct `nvml.dll`), and **RAM** telemetry toggle in `Settings → Tracking`.
- **Mod Shortcuts & Folders:** Link mod managers (`.exe` + arguments), mod folders, or Nexus/web links directly inside each game's Details view.
- **4-Tab Personal Notes:** Organize each game's notes into **General / Overview**, **Builds**, **Tips & Reminders**, and **Story Notes**.
- **System Tray & Windows Startup Settings:** Dedicated `Settings → General` options to minimize/close cleanly to the Windows system tray and auto-launch ChronoPlay with Windows (`HKCU\...\Run`).
- **Shareable HTML Stats Card:** Export a standalone, privacy-safe frosted-glass HTML stats report (`Settings → Data → Export HTML` or `Statistics → Share HTML`) featuring your KPI totals, #1 Most Played hero card, 7-day activity chart, top genres breakdown, library showcase, and recent sessions—ready to send to friends without leaking local drive paths.

---

## [v2.5.1] — 2026-11-30 (Performance & FPS Update)

### Performance & FPS Improvements
- **Eliminated Heavy GPU Blur Animations:** Replaced the continuously animated `filter: blur(100px)` background orbs with static radial gradients and stopped the infinite `softShine` sidebar animation to prevent background GPU frame drops.
- **Reduced Compositor Overdraw:** Removed redundant `backdrop-filter` passes from opaque center panels and game card badges/bookmark pills, and lowered sidebar/right-panel blur radius to `14px`.
- **Opaque Swap Chain by Default:** WebView2 now runs with `transparent=False` on standard themes so Windows DWM avoids continuous alpha-compositing overhead; switching into or out of **Transparent Frosted Glass** uses a brief `/api/relaunch` toggle.
- **Smart Differential UI Refresh:** `refresh()` skips polling when the window is hidden (`document.hidden`), tracks backend revision state (`_state_rev`), and avoids rebuilding the game grid/sidebar when only the live session timer ticks (`3000ms` interval).
- **Gaming Power-Saver Mode (`perf-saver`):** Automatically disables animations, transitions, and `backdrop-filter` effects while a game is actively playing, alongside new toggles in **Settings → General**:
  - **Auto-Optimize While Gaming (Low GPU)** (`performanceMode`, enabled by default)
  - **Auto-Hide Window When Game Launches** (`autoMinimizeOnLaunch`)
- **Lower Backend CPU & Disk Overhead:**
  - `find_running_game()` tracks the active game `PID` directly (`0` full process scans while playing) and queries `psutil.process_iter(["pid", "name"])` without opening handles to unrelated processes when idle.
  - Added in-memory caching for `load_data()` (`_cached_data` / `_data_mtime`) and a 15-second `_exe_exists_cache` TTL in `build_state_payload()`.

---

## [v2.5.0] — 2026-11-29 (Open Source Launch & Major Feature Release)

### Added & Improved
- **New App Icon & Open-Source Release:** Updated `.exe`, window/taskbar, system tray, favicon, sidebar, and welcome screen branding under the MIT License with `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, GitHub templates, and Windows release workflow.
- **7 Frosted-Glass Themes:** Dimmed White Glass, Dark Mode Glass, Midnight Glass, Cyberpunk Neon, Emerald Forest, Solar Amber, and **Transparent Frosted Glass** (Windows Acrylic + performance warning).
- **HD Artwork & Online Game Notes Scanner:** Fetches Steam `capsule_616x353.jpg`, `library_hero.jpg` wide hero banners, and `library_600x900_2x.jpg` posters plus Steam + PCGamingWiki game overviews, DirectX/controller info, config paths, and save-game locations (`🌐 Scan Online` / `Fetch Missing`).
- **Adaptive Library Grid & Welcome State:** Centered empty-library prompt and automatic card scaling (`1`, `2–3`, `4–10`, `11+`) alongside Grid/List toggle, `+ Quick Add`, `Ctrl+F` search, `Ctrl+A` multi-select bulk actions, double-click launch, and `.exe` drag-and-drop.
- **Dedicated Quick Launch & Right-Click Context Menu:** Pin and reorder games independently of Favorites (`Alt+1`–`Alt+9`) and access `Play`, `Open game folder`, `Edit game`, `Quick Launch`, `Play history`, and `Remove` via right-click.
- **Full 7-Tab Settings & Local Security:** Dedicated Settings view (`Appearance`, `Library`, `Tracking`, `Launching`, `General`, `Data`, `About`) and same-origin `Host` / `Origin` / `Referer` validation on localhost POST API endpoints.
- **UI Bug Fix:** Fixed Filter (`#btnFilterPop`) and Sort (`#btnSortPop`) popovers colliding with WebView2's native `HTMLElement.prototype.togglePopover()` API.

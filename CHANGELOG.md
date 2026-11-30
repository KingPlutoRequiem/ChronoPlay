# Changelog

All notable changes to **ChronoPlay PC** are documented in this file.

---

## [v2.7.0] — 2026-11-30 (Concurrency, Security, Settings & Packaging Hardening)

### Added
- **Shared Frontend API Request Wrapper (`apiPost`):** Standardized `POST` error checking with non-OK status/network toast notifications across key actions (`fetchMissingMetadata`, `toggleCompactMode`, `markNotificationRead`, `markAllNotificationsRead`, `clearAllNotifications`), plus a backend disconnect toast after repeated `/api/state` polling failures.
- **Documentation & Release Materials:** Added `docs/INSTALLATION.md`, `docs/screenshots/` capture guide, `docs/releases/2.7.0.md`, and `docs/releases/2.7.0-checklist.md`; updated `README.md`, `SECURITY.md`, `CONTRIBUTING.md`, and GitHub issue templates for v2.7.0.

### Improved
- **Threaded HTTP Server & Startup Port Fallback:** Switched the embedded local server from single-threaded `HTTPServer` to `ThreadingHTTPServer`, bound during startup before opening WebView2, with automatic fallback to an ephemeral localhost port if `8765` is busy.
- **Non-Blocking Metadata, Update & Storage Scans:** Moved slow network I/O and recursive folder walks outside `state_lock` across `scan_pc_for_games()`, `check_game_updates()`, `scan_library_storage()`, `/api/fetch-missing-metadata`, `/api/metadata-refresh`, `/api/scan-game-online`, `/api/add-game`, `on_dom_drop()`, `_on_shown`, and auto-creation inside `tracker_loop()` (`defer_online=True`).
- **Focused Input Protection in Settings:** `renderSettingsUI()` now preserves cursor/text state via `_setInputIfIdle()` and avoids rebuilding `#settingsProfileContainer` while editing profile fields during background 30s session checkpoints.
- **Bulk Category Move Behavior:** `/api/bulk-action` `move-category` preserves existing `Favorites` membership and records `collection_moved` events in Game History.
- **Asset Deletion Protection:** `_remove_game_by_id()` checks `profile.avatarUrl`, `profile.exportPrefs.customBgUrl`, `metadata.artLogoUrl`, and `metadata.screenshots` before removing files from `game_assets/`.
- **PyInstaller Bundling (`ChronoPlay.spec`):** Included `chronoplay.ico` and `chronoplay.png` in `datas` and set `icon='chronoplay.ico'` on the executable target.
- **Gamepad Right-Stick Scrolling:** Added `.settings-page.open`, `.storage-page.open`, and `.profile-page.open` to `pollGamepad()` scroll containers.

### Fixed
- **Notification Category Settings Mismatch:** Fixed Settings UI category toggles (`updates`, `achievements`, `backups`, `library`) and JS fallbacks to match backend `push_notification()` keys instead of mismatched `"backup"` / `"session"` keys, with automatic migration in `load_data()`.
- **System Tray Exit Data Loss:** Selecting **Exit ChronoPlay** from the tray menu now calls `capture_window_bounds()` and `flush_active_session()` before closing so unsaved session seconds since the last 30s checkpoint are preserved.
- **HTTP Request Resilience:** Added `Content-Length` bounds (`10 MB`), JSON object validation (`400`/`413`), safe integer parsing on reorder/vault indices, and a `404` fallback response for unknown `POST` routes.

### Security
- **Strict Local Origin Validation:** Updated `_is_local_origin_ok()` to parse exact hostnames (`127.0.0.1`, `localhost`, `::1`, `[::1]`) instead of prefix matching.
- **Launch & URL Protections:** Added `_ALLOWED_LAUNCH_URI_SCHEMES` allowlist in `launch_game_target()` (blocking unsafe non-drive URIs like `javascript:` and `file://`), blocked `::1` in `/api/open-url`, ignored raw HTTP `savePath` overrides when windowed `SAVE_DIALOG` is active, and sanitized CSV export cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r`.

### Removed
- Removed unused dead code (`fetch_game_logo`, `toggleShowcaseGame`, duplicate profile normalization block in `load_data()`, redundant `_state_rev += 1` increments after `save_data()`, and a redundant ternary in `scan_library_storage()`).

---

## [v2.6.5]

> **Historical Note:** Standalone changelog details and Git commit history for **v2.6.5** are not available in this local repository (`CHANGELOG.md` previously jumped from `v2.6.0` directly to development leading into `v2.7.0`, and no `.git` history is stored locally).

---

## [v2.6.0] — 2026-11-30 (Feature Pack & Shareable Stats Update)

### Added
- **12-Feature Desktop & Experience Expansion:**
  - **Game Update Tracking:** Inspects local Steam `appmanifest_*.acf` build IDs / flags (`StateFlags`), official Steam News patch notes (`ISteamNews/GetNewsForApp/v2`), and Windows PE `FileVersion` without fabricating versions, with per-game exclusion, manual/periodic checks, library filter (`Updates Available`), and deduplicated alerts.
  - **Smart Collections:** Dynamic rule-based collections (`AND` / `OR`) across genre, tags, playtime, last played, date added, installed state, favorites, Play Next/backlog, completion status, launcher, title, IGDB rating, and achievement completion with live match preview.
  - **Storage Management (`Storage` page):** Per-game install folder disk usage, drive space distribution, missing folders, and shared/duplicate directories with custom install folder assignment.
  - **Chronological Game History (`Timeline & History`):** Automatic event stream across adds, removals, launches, sessions, favorites, status changes, achievements, metadata refreshes, and updates with filters, clearing, and CSV/JSON export.
  - **Advanced Search (`Ctrl+K` / `Ctrl+Shift+F`):** Command-palette overlay searching titles, genres, developers, publishers, tags, collections, notes, platforms, install paths, and status with multi-faceted filters and `Alt+Enter` launch.
  - **Full Gamepad / Controller Navigation:** W3C Gamepad API navigation (`navigator.getGamepads()`) across views, grids, details, context menus, and dialogs with configurable button mappings, hold debounce, controller selector, and auto-pause while a tracked game runs.
  - **Notification System:** Persistent unread notification inbox with deduplication, mark-read/clear actions, per-category toggles, and optional Windows tray balloon alerts (`NIF_INFO`).
  - **Window State Persistence & Compact Mode:** Saves window bounds/maximized state validated against Win32 monitor work areas (`Settings -> General -> Reset Window Bounds`), plus a `450x740` **Compact Mini-Launcher Mode**.
  - **Personalized Recommendations:** Offline rule-based library recommendations from genre affinity, favorite/developer/tag similarity, and Play Next/unplayed history with explicit reasons, **Dismiss**, and **Exclude**.
  - **Performance Integrations (Optional):** Opt-in lightweight hardware telemetry (`psutil` + NVIDIA `nvml.dll`) plus optional RivaTuner Statistics Server (`RTSSSharedMemoryV2`) live FPS readout and per-game session averages.
  - **Gaming Profile & Identity Card Studio (`Profile` & `#profExportBackdrop`):** Customizable local profile with View vs **Edit Profile** modes and an interactive **Export Profile Card** studio with live `<canvas>` preview, Discord/Social/Square/Showcase/Wallpaper presets (`1x`/`2x`), Showcase/Compact/Detailed layouts, transparent background option, and high-res PNG + standalone HTML export.
- **Personalized Home Landing Page (`Home` & separate `Library`):** Featured Game hero, Quick Launch strip, launcher summary, **What Should I Play?** reroll picker, **Continue Playing**, **Play Next** queue, **This Week** summary, and **Personalize Home** modal.
- **Comprehensive Statistics Page (`Overview`, `Streaks`, `Level & XP`, `Mastery`, `Milestones`, `Sessions`, `My Wrapped`):** Date-range filtering, GitHub-style activity heatmap, configurable XP (`round(baseXp * L^1.25)`), Bronze–Diamond Mastery tiers, milestones, paginated session explorer, and annual **My Wrapped** HTML export.
- **IGDB Metadata & SteamGridDB Artwork Integration:** Twitch OAuth2 + IGDB v4 metadata lookup, local `%LOCALAPPDATA%\ChronoPlay\api_credentials.json` storage, **Match Game (IGDB)** search modal, **Choose Artwork** SteamGridDB browser (`customArt` locks, SHA-1 deduplication in `game_assets/`), and `chronoplay_meta_cache.json`.
- **Dual UI Style & Customization:** Switchable **Desktop (Clean)** and **Frosted Glass (Original)** styles, **Light (Bright)** and **Light (Dimmed)** themes alongside dark/accent themes, custom `.ttf`/`.otf`/`.woff`/`.woff2` font importing, **UI Density**, **Border Intensity**, **Animation Level**, **Default Library Filter**, and card element visibility checkboxes.
- **Additional Utilities:** **Gaming Timeline**, **Find Duplicates** merger, **Broken Shortcut** badge, enhanced **Multi-Select** (`Move Category`, `Edit Genre/Args`), **Offline Mode**, 15-step **Undo (`Ctrl+Z`)**, **Save & Config Backup Manager** (`config_vault/`), 4-tab personal notes, mod shortcuts, Windows startup toggle, and shareable HTML stats card export.

### Improved
- **Frontend & Backend Performance Optimization:** Delta polling (`/api/state?rev=<rev>`), batched Library rendering (`96` items/batch via `IntersectionObserver`), lazy image decoding, 140ms debounced search, right-panel dirty checking, idle-stopped Gamepad RAF loop, 1.8s telemetry throttling, bounded metadata caches (400 entries/bucket), `Cache-Control` headers on `/assets/` and `/fonts/`, atomic JSON writes, and 30s crash-recovery `activeSession` checkpointing.

---

## [v2.5.1] — 2026-11-30 (Performance & FPS Update)

### Improved
- Replaced animated `filter: blur(100px)` background orbs with static radial gradients and removed infinite sidebar shine animation to cut idle GPU usage.
- Reduced compositor overdraw (`backdrop-filter` removed from opaque center cards/badges), defaulted WebView2 to opaque rendering (`transparent=False`) on non-transparent themes, added differential UI refresh, added **Gaming Power-Saver Mode (`perf-saver`)** + `autoMinimizeOnLaunch`, added PID fast-path in `find_running_game()`, and cached `load_data()` / executable existence checks.

---

## [v2.5.0] — 2026-11-29 (Open Source Launch & Major Feature Release)

### Added & Improved
- Initial open-source release under the MIT License (`README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, GitHub templates, Windows release workflow, and custom `.ico`/`.png` branding).
- 7 Frosted-Glass themes including Windows Acrylic **Translucent Glass**.
- Steam + PCGamingWiki online artwork/notes scanner (`Scan Online` / `Fetch Missing`).
- Adaptive Library Grid/List view, `+ Quick Add`, `Ctrl+F` search, `Ctrl+A` bulk selection, drag-and-drop `.exe`, dedicated Quick Launch (`Alt+1`–`Alt+9`), right-click context menu, and 7-tab Settings with loopback origin validation.

### Fixed
- Fixed Filter (`#btnFilterPop`) and Sort (`#btnSortPop`) popovers colliding with WebView2's native `HTMLElement.prototype.togglePopover()` API.

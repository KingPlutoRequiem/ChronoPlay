# ChronoPlay-GameLauncher

ChronoPlay PC (v2.5.0) is a lightweight, portable Windows PC game launcher, automatic game scanner, live playtime tracker, and config backup utility built in Python using PyWebView (Edge WebView2) and native Win32 APIs—made by KingPlutoRequiem.

Core Capabilities

Unified Game Library & Adaptive Layout:

Automatically scales the grid layout to your library size (Auto mode displays a centered featured card for 1 game, large cards for 2–3 games, medium cards for 4–10 games, and a compact grid for 11+), or switches manually between Compact, Medium, Large, and List View.
Includes a centered Welcome / Empty State when empty, custom categories (My Games) with hover animations, Favorites bookmarking, live search (Ctrl+F), status/genre filter popovers, 5 sort modes (Recently Played, Name A→Z, Genre, Most Played, Most Sessions), inline + Quick Add, drag-and-drop .exe importing, and multi-select (Ctrl+A / Ctrl+Click) bulk actions.

Automatic PC Scanner & Online Metadata / Notes Fetching:

Scans Steam (libraryfolders.vdf + common paths), Epic Games manifests, GOG, Xbox, and custom user folders to detect game executables and flag ambiguous folders for quick one-click selection.
Queries the Steam Store API, Steam CDN, and PCGamingWiki MediaWiki API (🌐 Scan Online / Fetch Missing) to fetch slot-fitted HD artwork (capsule_616x353.jpg cards, library_hero.jpg wide Details hero banners, library_600x900_2x.jpg posters) alongside structured Game Notes (overview, developer/publisher, release date, DirectX/controller info, config paths, and save-file locations).

Game Details View & Portable Config Vault:

Clicking any game opens a dedicated details page featuring its hero banner, total playtime, session count, last played timestamp, executable path + Open Folder / Locate Missing .EXE, global + per-game custom launch arguments, editable Game Notes, per-game Personal Achievements checklists, and Game Session History.
Config Vault lets you link .ini, .cfg, keybind files, or controller/save folders per game and back up or restore snapshots inside config_vault/.

Quick Launch, Context Menu & Live Playtime Tracking:

Dedicated Quick Launch sidebar list supports pinning/unpinning independently of Favorites, drag-and-drop or ↑/↓ reordering, hover play buttons, and Alt+1–Alt+9 keyboard launch shortcuts.
Right-clicking any game opens a frosted-glass context menu (Play, Open game folder, Edit game, Add/Remove from Quick Launch, View play history, Remove from library), and double-clicking launches immediately.
Background process polling tracks active playtime in real time on the right-hand Currently Playing widget—with optional Alt-Tab Auto-Pause and minimum session threshold filtering—alongside Statistics (Total, Owned, Today), Most Played, a Weekly Activity bar chart, and Recent Activity logs.

7 Frosted-Glass Themes & Full Settings Suite:

Includes Dimmed White Glass, Dark Mode Glass, Midnight Glass, Cyberpunk Neon, Emerald Forest, Solar Amber, and Transparent Frosted Glass (Windows 11 DWM Acrylic / WebView2 transparency with a performance warning confirmation), plus custom accent colors and blurred/dimmed custom wallpapers.
Dedicated 7-tab Settings page (Appearance, Library, Tracking, Launching, General, Data, About) covering Windows startup registration (HKCU\...\Run), minimize-to-system-tray (Shell_NotifyIcon), confirmation toggles, JSON backup/merge/replace, CSV session export, and data reset. 

![image alt](https://github.com/KingPlutoRequiem/ChronoPlay/blob/f733e30d76169547b6a4f204bd81f654abc0d41b/ChronoPlay_P2erH2cFSA.png)


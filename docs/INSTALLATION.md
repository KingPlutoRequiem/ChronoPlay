# ChronoPlay PC — Installation & Setup Guide

This guide walks through downloading, installing, upgrading, and configuring **ChronoPlay PC v2.7.0** on Windows.

---

## Which File Should I Download?

From the GitHub **Releases** page for **v2.7.0**, download:

- **`ChronoPlay-v2.7.0-win64.zip`** — Standalone portable Windows 64-bit package containing `ChronoPlay.exe` and its runtime folder.

> ChronoPlay does **not** currently ship a `.msi` or `Setup.exe` installer; it runs cleanly as a portable folder application.

---

## Requirements

- **OS:** Windows 10 (64-bit) or Windows 11 (64-bit)
- **Runtime:** Microsoft Edge WebView2 Runtime *(pre-installed on Windows 11; on Windows 10, install from Microsoft if prompted)*
- **Storage:** Write access to the folder where ChronoPlay is extracted *(stores library JSON, artwork cache, and Config Vault backups beside the executable)*
- **Internet:** Optional — required only for IGDB metadata, SteamGridDB artwork, Steam News update checks, or PCGamingWiki notes

---

## First-Time Installation (Portable ZIP)

1. Download **`ChronoPlay-v2.7.0-win64.zip`** from GitHub Releases.
2. Right-click the `.zip` file and choose **Extract All...**.
3. Extract into a writable personal folder such as `C:\Games\ChronoPlay\` or `D:\Apps\ChronoPlay\`.
   - **Important:** Do **not** extract directly into `C:\Program Files\` because Windows restricts writing `chronoplay_pc_data.json` and `config_vault/` inside protected system folders.
4. Open the extracted folder and double-click **`ChronoPlay.exe`**.

### Windows SmartScreen Note

Because open-source indie executables may not carry a paid commercial code-signing certificate, Windows Defender SmartScreen might display *"Windows protected your PC"* on first launch:
1. Click **More info**.
2. Click **Run anyway** (only if downloaded directly from the official GitHub Releases page).

---

## Running from Python Source (Optional / Developers)

If you prefer running from Python source:

1. Install **Python 3.10+** (64-bit).
2. Clone or download the repository source archive.
3. Open PowerShell in the project folder and install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Launch ChronoPlay:
   ```powershell
   python game_tracker_daemon.py
   ```
   *(Or double-click `start.bat`.)*

---

## First-Time Setup Inside ChronoPlay

1. **Add Your Games:**
   - Click **Auto-Scan PC** to detect Steam, Epic Games, GOG, Xbox, and custom folders, **or**
   - Drag and drop any game `.exe` directly onto the ChronoPlay window, **or**
   - Click **+ Add Game** to add an executable or launcher URI manually.
2. **Optional — Enable Rich Metadata & Artwork (IGDB + SteamGridDB):**
   - Go to **Settings -> Library -> API Keys**.
   - Enter your own Twitch/IGDB Client ID + Client Secret and/or SteamGridDB API Key, click **Save Keys**, and click **Test Connection**.
   - Credentials are saved locally in `%LOCALAPPDATA%\ChronoPlay\api_credentials.json` (never inside your portable folder or library backups).
   - Without keys, ChronoPlay still works fully offline and can fall back to public Steam/PCGamingWiki data unless **Offline Mode** is enabled.
3. **Optional — Hardware FPS Overlay (RTSS):**
   - Enable **Settings -> Tracking & Perf -> Hardware Perf Integration** to display live CPU, RAM, and NVIDIA GPU stats; if **RivaTuner Statistics Server (RTSS)** is running, FPS is also displayed automatically.

---

## Upgrading from v2.5.x / v2.6.x to v2.7.0

Your library, sessions, artwork cache, custom fonts, and Config Vault snapshots are stored locally beside the app:

1. **Close ChronoPlay completely** (right-click the system tray icon -> **Exit ChronoPlay** if minimized to tray).
2. **(Recommended)** Make a quick copy of `chronoplay_pc_data.json`, `chronoplay_executables.json`, `config_vault/`, `game_assets/`, and `custom_fonts/`.
3. Extract the new **`ChronoPlay-v2.7.0-win64.zip`** contents over your existing ChronoPlay folder (replacing `ChronoPlay.exe` and internal runtime files), **without deleting** your `chronoplay_pc_data.json`, `config_vault/`, or `game_assets/` folders.
4. Launch the new `ChronoPlay.exe` — ChronoPlay v2.7.0 automatically migrates older settings structures (such as `notifCategories`).

---

## Troubleshooting

- **Nothing happens or library fails to save:** Move ChronoPlay out of `C:\Program Files\` into a user-writable folder like `D:\ChronoPlay\`.
- **Blank window on Windows 10:** Install the **Microsoft Edge WebView2 Evergreen Bootstrapper** from Microsoft and relaunch.
- **Game playtime is not counting:** Check **Settings -> Tracking & Perf -> Playtime Tracking** is `ON`, verify the game's `.exe` filename matches the running process (`Edit -> Exe Name`), and note **Alt-Tab Auto-Pause** pauses counting while the game window loses focus.
- **Port 8765 already in use:** Starting with **v2.7.0**, ChronoPlay automatically binds to an available local port if `8765` is occupied.

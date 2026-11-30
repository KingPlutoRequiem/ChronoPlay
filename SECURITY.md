# Security & Privacy Policy

## Local-First Architecture

ChronoPlay PC is designed as a **local-first desktop application** for Windows:

- **Loopback-Only UI Server:** The built-in web server binds strictly to `127.0.0.1` (default port `8765`, with automatic fallback to an ephemeral localhost port if `8765` is busy) and serves the interface inside an embedded Microsoft Edge WebView2 window (`pywebview`).
- **Strict Same-Origin Validation:** State-changing `POST /api/*` routes validate parsed `Host`, `Origin`, and `Referer` hostnames strictly (`127.0.0.1`, `localhost`, `::1`, `[::1]`) and enforce payload size limits and JSON schema checks.
- **Launch & URL Protections:** Game URI launches allow only recognized launcher schemes (`steam://`, `com.epicgames.launcher://`, `uplay://`, `upc://`, `goggalaxy://`, `battlenet://`, `origin://`, `origin2://`, `ea://`, `xbox://`, `ms-gamebar://`, `ms-xbl-*`, `riotclient://`, `itch://`, `rockstar://`) while blocking unsafe schemes such as `javascript:` and `file://`. External browser links (`/api/open-url`) allow only `http://` and `https://` to non-loopback hosts.
- **CSV Export Sanitization:** CSV session exports escape leading formula characters (`=`, `+`, `-`, `@`, tab, carriage return) to mitigate spreadsheet formula injection.

## Local Data Storage & Credentials

- **Application Data (Portable alongside executable):**
  - `chronoplay_pc_data.json` — games, sessions, collections, smart collections, notifications, history, profile, and settings
  - `chronoplay_executables.json` — known executable-to-title mappings
  - `chronoplay_meta_cache.json` — cached metadata responses
  - `game_assets/` — locally cached artwork and avatars
  - `config_vault/` — save and configuration backup snapshots
  - `custom_fonts/` — user-imported font files
- **API Credentials (`%LOCALAPPDATA%\ChronoPlay\api_credentials.json`):**
  - Optional Twitch/IGDB (`IGDB_CLIENT_ID`, `IGDB_CLIENT_SECRET`) and SteamGridDB (`STEAMGRIDDB_API_KEY`) credentials are stored outside the portable app folder so library exports and backups never leak API secrets.

## Network Requests & Optional Integrations

ChronoPlay includes **no analytics, crash telemetry, or user tracking**. Outbound HTTPS requests occur only when triggered by metadata, artwork, or update features (and are disabled completely when **Settings -> Library -> Offline Mode** is enabled):

| Service | Purpose | When Contacted |
|---|---|---|
| Twitch OAuth & IGDB (`id.twitch.tv`, `api.igdb.com`, `images.igdb.com`) | Game metadata, covers, screenshots | Only if IGDB credentials are configured and metadata scan/search/refresh runs |
| SteamGridDB (`www.steamgriddb.com/api/v2`) | Grids, heroes, logos, icons | Only if a SteamGridDB API key is configured and artwork search/fetch runs |
| Steam Store & Steam News (`store.steampowered.com`, `api.steampowered.com`, `shared.fastly.steamstatic.com`) | Fallback game info & patch notes | When scanning games online or running **Check Updates** |
| PCGamingWiki (`www.pcgamingwiki.com/w/api.php`) | Fallback game notes & config paths | When running **Scan Online** / legacy metadata fallback |

Hardware telemetry (**CPU / RAM / GPU / FPS**) reads exclusively from local Windows APIs (`psutil`, local NVIDIA `nvml.dll`, and optional RivaTuner Statistics Server shared memory `RTSSSharedMemoryV2`).

## Reporting a Vulnerability

If you discover a security vulnerability (such as origin-check bypass, arbitrary file write, unsafe launch path handling, or credential exposure):

1. **Do not** open a public GitHub issue with exploit details or reproduction payloads.
2. Contact the maintainer (**[KingPlutoRequiem](https://github.com/KingPlutoRequiem)**) privately or submit a **GitHub Private Security Advisory** if enabled on the repository.
3. Include your ChronoPlay version, Windows version, and clear reproduction steps so the issue can be investigated and patched before disclosure.

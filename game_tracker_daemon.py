import sys
import time
import json
import csv
import os
import re
import html
import uuid
import copy
import base64
import shutil
import shlex
import mimetypes
import urllib.parse
import webbrowser
import subprocess
import threading
import winreg
import ctypes
from ctypes import wintypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timezone
import requests
import psutil
import win32gui
import win32con
import win32api
import win32process
import webview
from webview.dom import DOMEventHandler

APP_VERSION = "2.6.0"

# ==========================================
# 1. PORTABLE FOLDER PATHS (Works for .py and .exe)
# ==========================================
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(APP_DIR, "chronoplay_pc_data.json")
CONFIG_FILE = os.path.join(APP_DIR, "chronoplay_executables.json")
VAULT_DIR = os.path.join(APP_DIR, "config_vault")
ASSETS_DIR = os.path.join(APP_DIR, "game_assets")
os.makedirs(VAULT_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

def _resource_path(filename):
    base = getattr(sys, "_MEIPASS", APP_DIR)
    p = os.path.join(base, filename)
    return p if os.path.isfile(p) else os.path.join(APP_DIR, filename)

APP_ICON_ICO = _resource_path("chronoplay.ico")
APP_ICON_PNG = _resource_path("chronoplay.png")

PORT = 8765
POLL_INTERVAL = 2.5
PAUSE_WHEN_ALT_TABBED = True

_state_rev = 1
_cached_data = None
_data_mtime = -1.0
_exe_exists_cache = {}
_undo_stack = []

_nvml_lib = None
_nvml_dev = None
_nvml_name = ""
_nvml_checked = False

def get_system_perf():
    global _nvml_lib, _nvml_dev, _nvml_name, _nvml_checked
    cpu = round(psutil.cpu_percent(interval=None), 1)
    vm = psutil.virtual_memory()
    ram_pct = round(vm.percent, 1)
    ram_used_gb = round(vm.used / (1024 ** 3), 1)
    ram_total_gb = round(vm.total / (1024 ** 3), 1)

    gpu_util = None
    vram_used = None
    vram_total = None
    gpu_name = _nvml_name

    if not _nvml_checked:
        _nvml_checked = True
        try:
            lib = ctypes.WinDLL("nvml.dll")
            if lib.nvmlInit_v2() == 0:
                dev = ctypes.c_void_p()
                if lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(dev)) == 0:
                    buf = ctypes.create_string_buffer(96)
                    lib.nvmlDeviceGetName(dev, buf, 96)
                    _nvml_name = buf.value.decode("utf-8", errors="ignore").strip()
                    _nvml_lib = lib
                    _nvml_dev = dev
                    gpu_name = _nvml_name
        except Exception:
            _nvml_lib = None

    if _nvml_lib and _nvml_dev:
        try:
            class _Util(ctypes.Structure):
                _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]
            class _Mem(ctypes.Structure):
                _fields_ = [("total", ctypes.c_uint64), ("free", ctypes.c_uint64), ("used", ctypes.c_uint64)]
            u = _Util()
            m = _Mem()
            if _nvml_lib.nvmlDeviceGetUtilizationRates(_nvml_dev, ctypes.byref(u)) == 0:
                gpu_util = int(u.gpu)
            if _nvml_lib.nvmlDeviceGetMemoryInfo(_nvml_dev, ctypes.byref(m)) == 0:
                vram_used = int(m.used // (1024 * 1024))
                vram_total = int(m.total // (1024 * 1024))
        except Exception:
            pass

    return {
        "cpu": cpu,
        "ramPct": ram_pct,
        "ramUsedGb": ram_used_gb,
        "ramTotalGb": ram_total_gb,
        "gpuName": gpu_name,
        "gpuUtil": gpu_util,
        "vramUsedMb": vram_used,
        "vramTotalMb": vram_total,
    }

def push_undo(label, data_snapshot=None):
    snap_data = copy.deepcopy(data_snapshot if data_snapshot is not None else load_data())
    snap_exes = copy.deepcopy(GAME_EXECUTABLES)
    _undo_stack.append({"label": label, "data": snap_data, "exes": snap_exes})
    if len(_undo_stack) > 15:
        _undo_stack.pop(0)

DEFAULT_EXECUTABLES = {
    "eldenring.exe": {"title": "Elden Ring", "launchPath": ""},
    "cyberpunk2077.exe": {"title": "Cyberpunk 2077", "launchPath": ""},
    "cs2.exe": {"title": "Counter-Strike 2", "launchPath": ""},
    "valorant-win64-shipping.exe": {"title": "VALORANT", "launchPath": ""},
    "bg3.exe": {"title": "Baldur's Gate 3", "launchPath": ""},
    "bg3_dx11.exe": {"title": "Baldur's Gate 3", "launchPath": ""},
    "minecraft.exe": {"title": "Minecraft", "launchPath": ""},
    "javaw.exe": {"title": "Minecraft (Java)", "launchPath": ""},
    "helldivers2.exe": {"title": "Helldivers 2", "launchPath": ""},
    "witcher3.exe": {"title": "The Witcher 3", "launchPath": ""},
    "gtav.exe": {"title": "Grand Theft Auto V", "launchPath": ""},
    "rdr2.exe": {"title": "Red Dead Redemption 2", "launchPath": ""},
    "hades2.exe": {"title": "Hades II", "launchPath": ""},
    "balatro.exe": {"title": "Balatro", "launchPath": ""},
    "stardew valley.exe": {"title": "Stardew Valley", "launchPath": ""},
}

IGNORE_EXE_KEYWORDS = (
    "unins", "setup", "redist", "vcredist", "directx", "dxsetup",
    "crash", "report", "launcher_helper", "updater", "patcher",
    "eac", "easyanticheat", "battleye", "vc_redist", "dotnet", "physx"
)

state_lock = threading.Lock()
main_window = None
live_status = {
    "activeGame": None,
    "activeExe": None,
    "isPaused": False,
    "currentSessionSeconds": 0,
    "pauseOnBlur": PAUSE_WHEN_ALT_TABBED,
}

# ==========================================
# 2. PERSISTENCE & STEAM LOGO FETCHER
# ==========================================
def load_executables():
    merged = {k: dict(v) for k, v in DEFAULT_EXECUTABLES.items()}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                for exe, val in saved.items():
                    if isinstance(val, str):
                        merged[exe.lower()] = {"title": val, "launchPath": ""}
                    elif isinstance(val, dict):
                        merged[exe.lower()] = {
                            "title": val.get("title", exe),
                            "launchPath": val.get("launchPath", ""),
                        }
        except Exception:
            pass
    save_executables(merged)
    return merged

def save_executables(exe_map):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(exe_map, f, indent=2)

GAME_EXECUTABLES = load_executables()

def load_data():
    global _cached_data, _data_mtime
    if os.path.exists(DATA_FILE):
        try:
            mtime = os.path.getmtime(DATA_FILE)
            if _cached_data is not None and mtime == _data_mtime:
                return _cached_data
        except Exception:
            pass
    default_settings = {
        "accentColor": "",
        "customBg": "",
        "bgBlur": 18,
        "bgDim": 0.45,
        "cardStyle": "rounded",
        "cardSize": "auto",
        "showShelves": True,
        "quickShortcuts": True,
        "confirmRemove": True,
        "viewMode": "grid",
        "autoFetchMeta": True,
        "defaultSort": "recent",
        "trackingEnabled": True,
        "minSessionSeconds": 5,
        "defaultLaunchArgs": "",
        "runOnStartup": False,
        "minimizeToTray": False,
        "performanceMode": True,
        "autoMinimizeOnLaunch": False,
        "offlineMode": False,
        "showPerfMonitor": False,
    }
    default_struct = {
        "games": [],
        "sessions": [],
        "collections": ["Favorites", "RPG", "Multiplayer", "Backlog"],
        "quickLaunch": [],
        "scanFolders": [],
        "theme": "indigo",
        "settings": dict(default_settings),
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                for k, v in default_struct.items():
                    loaded.setdefault(k, v)
                if not isinstance(loaded.get("settings"), dict):
                    loaded["settings"] = dict(default_settings)
                else:
                    for sk, sv in default_settings.items():
                        loaded["settings"].setdefault(sk, sv)
                for g in loaded["games"]:
                    g.setdefault("collections", [])
                    g.setdefault("configPaths", [])
                    g.setdefault("lastBackup", "")
                    g.setdefault("launchArgs", "")
                    g.setdefault("genre", "")
                    g.setdefault("iconUrl", "")
                    g.setdefault("logoUrl", "")
                    g.setdefault("bannerUrl", "")
                    g.setdefault("lastPlayed", "")
                    g.setdefault("notes", "")
                    if not isinstance(g.get("noteTabs"), dict):
                        g["noteTabs"] = {"general": g["notes"], "builds": "", "tips": "", "story": ""}
                    else:
                        g["noteTabs"].setdefault("general", g["notes"])
                        g["noteTabs"].setdefault("builds", "")
                        g["noteTabs"].setdefault("tips", "")
                        g["noteTabs"].setdefault("story", "")
                    g.setdefault("achievements", [])
                    g.setdefault("backupHistory", [])
                    g.setdefault("modLinks", [])
                    g.setdefault("addedAt", "")
                _cached_data = loaded
                try:
                    _data_mtime = os.path.getmtime(DATA_FILE)
                except Exception:
                    pass
                return loaded
        except Exception:
            pass
    _cached_data = default_struct
    return default_struct

def save_data(data):
    global _cached_data, _data_mtime, _state_rev
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _cached_data = data
    _state_rev += 1
    _exe_exists_cache.clear()
    try:
        _data_mtime = os.path.getmtime(DATA_FILE)
    except Exception:
        pass

def _url_exists(url, timeout=2.5):
    if not url:
        return False
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        return r.status_code == 200
    except Exception:
        return False

def _clean_wiki_path(raw_val):
    s = (raw_val or "").strip()
    if not s:
        return ""
    repls = {
        "game": "<Game Folder>",
        "steam": "<Steam>",
        "uid": "<UserID>",
        "userprofile": "%USERPROFILE%",
        "appdata": "%APPDATA%",
        "localappdata": "%LOCALAPPDATA%",
        "programdata": "%PROGRAMDATA%",
        "documents": r"%USERPROFILE%\Documents",
        "savedgames": r"%USERPROFILE%\Saved Games",
        "public": r"C:\Users\Public",
        "hkcu": "HKCU",
        "hklm": "HKLM",
    }
    def _sub_p(m):
        key = m.group(1).strip().lower()
        return repls.get(key, f"<{m.group(1).strip()}>")
    s = re.sub(r"\{\{[pP]\|([^}|]+)(?:\|[^}]*)?\}\}", _sub_p, s)
    s = re.sub(r"\{\{(?:file|folder|path)\|([^}|]+)(?:\|[^}]*)?\}\}", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\{\{[^}]+\}\}", "", s)
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip(" \t\r\n,|")

def _fetch_pcgw_info(titles):
    saves, configs, direct3d, wiki_url = ([], [], "", "")
    seen = []
    for t in titles:
        t = (t or "").strip()
        if t and t.lower() not in [x.lower() for x in seen]:
            seen.append(t)
    if not seen:
        return saves, configs, direct3d, wiki_url

    headers = {"User-Agent": "ChronoPlay/2.5"}
    for title in seen:
        try:
            r = requests.get(
                "https://www.pcgamingwiki.com/w/api.php",
                params={
                    "action": "query",
                    "titles": title,
                    "redirects": 1,
                    "prop": "revisions",
                    "rvprop": "content",
                    "rvslots": "main",
                    "format": "json",
                },
                headers=headers,
                timeout=4,
            )
            if r.status_code != 200:
                continue
            pages = (r.json().get("query") or {}).get("pages") or {}
            page = next(iter(pages.values()), {})
            if "revisions" not in page:
                continue
            page_title = page.get("title") or title
            wiki_url = "https://www.pcgamingwiki.com/wiki/" + requests.utils.quote(page_title.replace(" ", "_"))
            txt = page["revisions"][0]["slots"]["main"]["*"]
            for line in txt.splitlines():
                low = line.lower()
                if "{{game data/saves" in low:
                    parts = [p.strip() for p in line.strip().strip("{}").split("|")]
                    if len(parts) >= 3:
                        plat = parts[1]
                        path_str = _clean_wiki_path("|".join(parts[2:]))
                        if path_str and plat.lower() in ("windows", "steam", "epic", "gog", "microsoft store", "ubisoft connect", "ea app", "registry"):
                            entry = f"[{plat}] {path_str}"
                            if entry not in saves:
                                saves.append(entry)
                elif "{{game data/config" in low:
                    parts = [p.strip() for p in line.strip().strip("{}").split("|")]
                    if len(parts) >= 3:
                        plat = parts[1]
                        path_str = _clean_wiki_path("|".join(parts[2:]))
                        if path_str and plat.lower() in ("windows", "steam", "epic", "gog", "microsoft store", "registry"):
                            entry = f"[{plat}] {path_str}"
                            if entry not in configs:
                                configs.append(entry)
                elif "|direct3d versions" in low and "=" in line:
                    val = _clean_wiki_path(line.split("=", 1)[1])
                    if val:
                        direct3d = val
            if wiki_url:
                break
        except Exception:
            continue
    return saves[:4], configs[:4], direct3d, wiki_url

def fetch_online_game_info(game_name, include_notes=True, force_online=False):
    info = {
        "logoUrl": "",
        "bannerUrl": "",
        "iconUrl": "",
        "genre": "",
        "notes": "",
        "canonicalTitle": game_name,
    }
    if not force_online and (load_data().get("settings") or {}).get("offlineMode"):
        return info
    try:
        url = f"https://store.steampowered.com/api/storesearch/?term={requests.utils.quote(game_name)}&l=english&cc=US"
        resp = requests.get(url, timeout=4).json()
        d = {}
        appid = None
        if resp.get("total", 0) > 0:
            item = resp["items"][0]
            info["canonicalTitle"] = item.get("name") or game_name
            info["logoUrl"] = item.get("tiny_image", "").replace("capsule_sm_120", "header")
            appid = item.get("id")
            if appid:
                try:
                    det = requests.get(
                        f"https://store.steampowered.com/api/appdetails?appids={appid}&l=english",
                        timeout=3.5,
                    ).json()
                    app_entry = det.get(str(appid), {})
                    if app_entry.get("success") and isinstance(app_entry.get("data"), dict):
                        d = app_entry["data"]
                        if d.get("header_image"):
                            info["logoUrl"] = d["header_image"]
                        genres = [x.get("description", "") for x in d.get("genres", []) if x.get("description")]
                        if genres:
                            info["genre"] = ", ".join(genres[:2])
                except Exception:
                    pass

                # Prefer crisp un-cropped Steam library artwork assets
                cdn = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}"
                cap_616 = f"{cdn}/capsule_616x353.jpg"
                hero_img = f"{cdn}/library_hero.jpg"
                poster_2x = f"{cdn}/library_600x900_2x.jpg"
                poster_1x = f"{cdn}/library_600x900.jpg"

                if _url_exists(cap_616):
                    info["logoUrl"] = cap_616

                if _url_exists(hero_img):
                    info["bannerUrl"] = hero_img
                elif d.get("screenshots") and isinstance(d["screenshots"], list) and d["screenshots"][0].get("path_full"):
                    info["bannerUrl"] = d["screenshots"][0]["path_full"]
                elif d.get("background_raw"):
                    info["bannerUrl"] = d["background_raw"]
                elif d.get("background"):
                    info["bannerUrl"] = d["background"]

                if _url_exists(poster_2x):
                    info["iconUrl"] = poster_2x
                elif _url_exists(poster_1x):
                    info["iconUrl"] = poster_1x

        if include_notes:
            note_lines = []
            short_desc = html.unescape(re.sub(r"<[^>]+>", " ", d.get("short_description") or "")).strip()
            short_desc = re.sub(r"\s+", " ", short_desc)
            if short_desc:
                note_lines.append(f"Overview: {short_desc}")

            meta_bits = []
            devs = [x for x in (d.get("developers") or []) if x]
            pubs = [x for x in (d.get("publishers") or []) if x]
            rel = ((d.get("release_date") or {}).get("date") or "").strip()
            ctrl = (d.get("controller_support") or "").strip()
            if devs:
                meta_bits.append(f"Developer: {', '.join(devs[:2])}")
            if pubs and pubs != devs:
                meta_bits.append(f"Publisher: {', '.join(pubs[:2])}")
            if rel:
                meta_bits.append(f"Released: {rel}")
            if ctrl:
                meta_bits.append(f"Controller: {ctrl.title()}")

            saves, configs, d3d, wiki_url = _fetch_pcgw_info([info["canonicalTitle"], game_name])
            if d3d:
                meta_bits.append(f"DirectX: {d3d}")
            if meta_bits:
                note_lines.append(" | ".join(meta_bits))

            if configs:
                note_lines.append("")
                note_lines.append("Config File(s):")
                for c in configs:
                    note_lines.append(f"- {c}")
            if saves:
                note_lines.append("")
                note_lines.append("Save Location(s):")
                for sv in saves:
                    note_lines.append(f"- {sv}")
            if wiki_url:
                note_lines.append("")
                note_lines.append(f"PCGamingWiki: {wiki_url}")

            info["notes"] = "\n".join(note_lines).strip()
    except Exception:
        pass
    return info

def fetch_game_metadata(game_name):
    info = fetch_online_game_info(game_name, include_notes=False)
    return info.get("logoUrl", ""), info.get("genre", "")

def fetch_game_logo(game_name):
    logo_url, _ = fetch_game_metadata(game_name)
    return logo_url

def _norm_title(title):
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())

def _norm_path(p):
    if not p or "://" in p:
        return (p or "").strip().lower()
    try:
        return os.path.normcase(os.path.abspath(p.strip()))
    except Exception:
        return p.strip().lower()

def get_or_create_game(
    data,
    game_name,
    exe_name="",
    launch_path="",
    collections=None,
    launch_args=None,
    genre=None,
    logo_url=None,
    icon_url=None,
    banner_url=None,
    notes=None,
    game_id=None,
):
    target = None
    if game_id:
        target = next((g for g in data["games"] if g["id"] == game_id), None)
    if not target:
        norm_lp = _norm_path(launch_path)
        norm_t = _norm_title(game_name)
        for g in data["games"]:
            g_lp = _norm_path(g.get("launchPath", ""))
            if norm_lp and g_lp and norm_lp == g_lp:
                target = g
                break
            if norm_t and _norm_title(g.get("title", "")) == norm_t:
                target = g
                break
            if exe_name and g.get("exeName", "").lower() == exe_name.lower() and not (norm_lp and g_lp and norm_lp != g_lp):
                target = g
                break

    if target is not None:
        changed = False
        if game_id and game_name and target.get("title") != game_name:
            target["title"] = game_name
            changed = True
        if logo_url is not None:
            if target.get("logoUrl") != logo_url:
                target["logoUrl"] = logo_url
                changed = True
        elif not target.get("logoUrl") or not target.get("bannerUrl") or not target.get("notes"):
            info = fetch_online_game_info(game_name, include_notes=not target.get("notes"))
            if info["logoUrl"] and not target.get("logoUrl"):
                target["logoUrl"] = info["logoUrl"]
                changed = True
            if info["bannerUrl"] and not target.get("bannerUrl"):
                target["bannerUrl"] = info["bannerUrl"]
                changed = True
            if info["iconUrl"] and not target.get("iconUrl"):
                target["iconUrl"] = info["iconUrl"]
                changed = True
            if not target.get("genre") and info["genre"]:
                target["genre"] = info["genre"]
                changed = True
            if not target.get("notes") and info["notes"]:
                target["notes"] = info["notes"]
                changed = True
        if icon_url is not None and target.get("iconUrl") != icon_url:
            target["iconUrl"] = icon_url
            changed = True
        if banner_url is not None and target.get("bannerUrl") != banner_url:
            target["bannerUrl"] = banner_url
            changed = True
        if notes is not None and target.get("notes") != notes:
            target["notes"] = notes
            changed = True
        if exe_name and (game_id or not target.get("exeName")):
            if target.get("exeName") != exe_name:
                target["exeName"] = exe_name
                changed = True
        if launch_path is not None and (game_id or (launch_path and target.get("launchPath") != launch_path)):
            if target.get("launchPath") != launch_path:
                target["launchPath"] = launch_path
                changed = True
        if launch_args is not None and target.get("launchArgs") != launch_args:
            target["launchArgs"] = launch_args
            changed = True
        if genre is not None and target.get("genre") != genre:
            target["genre"] = genre
            changed = True
        if collections is not None:
            target["collections"] = collections
            changed = True
        if changed:
            save_data(data)
        return target

    auto_fetch = (data.get("settings") or {}).get("autoFetchMeta", True)
    fetched = {"logoUrl": "", "bannerUrl": "", "iconUrl": "", "genre": "", "notes": ""}
    if auto_fetch and (not logo_url or not banner_url or not icon_url or genre is None or notes is None):
        fetched = fetch_online_game_info(game_name, include_notes=True)
    init_notes = notes if notes is not None else fetched["notes"]
    new_game = {
        "id": f"game_{uuid.uuid4().hex[:8]}",
        "title": game_name,
        "exeName": exe_name,
        "launchPath": launch_path or "",
        "launchArgs": launch_args or "",
        "genre": genre if genre else fetched["genre"],
        "collections": collections or [],
        "configPaths": [],
        "lastBackup": "",
        "backupHistory": [],
        "modLinks": [],
        "lastPlayed": "",
        "addedAt": datetime.now().strftime("%Y-%m-%d"),
        "logoUrl": logo_url if logo_url else fetched["logoUrl"],
        "bannerUrl": banner_url if banner_url else fetched["bannerUrl"],
        "iconUrl": icon_url if icon_url else fetched["iconUrl"],
        "notes": init_notes,
        "noteTabs": {"general": init_notes, "builds": "", "tips": "", "story": ""},
        "achievements": [],
        "totalSeconds": 0,
    }
    data["games"].append(new_game)
    save_data(data)
    return new_game

# ==========================================
# 3. AUTOMATIC GAME FOLDER SCANNER
# ==========================================
def find_steam_library_folders(extra_folders=None):
    roots = []
    candidate_bases = [
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        r"D:\Steam",
        r"D:\SteamLibrary",
        r"E:\Steam",
        r"E:\SteamLibrary",
        r"F:\Steam",
        r"F:\SteamLibrary",
    ]
    vdf_path = r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf"
    if os.path.exists(vdf_path):
        try:
            with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
                for m in re.findall(r'"path"\s+"([^"]+)"', txt):
                    clean = m.replace("\\\\", "\\")
                    if clean not in candidate_bases:
                        candidate_bases.append(clean)
        except Exception:
            pass

    for base in candidate_bases:
        common = os.path.join(base, "steamapps", "common")
        if os.path.isdir(common) and common not in roots:
            roots.append(common)

    default_extras = [
        r"C:\Games", r"D:\Games", r"E:\Games", r"F:\Games",
        r"C:\XboxGames", r"D:\XboxGames", r"E:\XboxGames", r"F:\XboxGames",
        r"C:\Program Files\Epic Games", r"D:\Epic Games", r"E:\Epic Games", r"F:\Epic Games",
        r"C:\GOG Games", r"D:\GOG Games", r"E:\GOG Games", r"F:\GOG Games",
        r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games",
        r"D:\Ubisoft\Ubisoft Game Launcher\games",
    ]
    for extra in default_extras + list(extra_folders or []):
        if extra and os.path.isdir(extra) and extra not in roots:
            roots.append(extra)
    return roots

def scan_pc_for_games(data):
    roots = find_steam_library_folders(data.get("scanFolders", []))
    existing_paths = {_norm_path(g.get("launchPath", "")) for g in data["games"] if g.get("launchPath")}
    existing_titles = {g.get("title", "").lower() for g in data["games"]}

    added = []
    manual_needed = []

    # Check Epic Games launcher manifests if available
    epic_manifests = r"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests"
    if os.path.isdir(epic_manifests):
        try:
            for fn in os.listdir(epic_manifests):
                if not fn.lower().endswith(".item"):
                    continue
                try:
                    with open(os.path.join(epic_manifests, fn), "r", encoding="utf-8", errors="ignore") as mf:
                        mdata = json.load(mf)
                    title = (mdata.get("DisplayName") or "").strip()
                    inst = (mdata.get("InstallLocation") or "").strip()
                    rel_exe = (mdata.get("LaunchExecutable") or "").strip()
                    if title and inst and rel_exe:
                        full_p = os.path.join(inst, rel_exe)
                        low = os.path.basename(full_p).lower()
                        norm_p = _norm_path(full_p)
                        if os.path.isfile(full_p) and low.endswith(".exe") and norm_p not in existing_paths and title.lower() not in existing_titles:
                            GAME_EXECUTABLES[low] = {"title": title, "launchPath": full_p}
                            get_or_create_game(data, title, low, full_p)
                            existing_paths.add(norm_p)
                            existing_titles.add(title.lower())
                            added.append({"title": title, "exe": low, "path": full_p})
                except Exception:
                    continue
        except Exception:
            pass

    for root in roots:
        try:
            entries = os.listdir(root)
        except Exception:
            continue

        for folder in entries:
            if folder.lower() in ("steamworks shared", "steam controller configs", "redist", "directx"):
                continue
            folder_path = os.path.join(root, folder)
            if not os.path.isdir(folder_path):
                continue
            if folder.lower() in existing_titles:
                continue

            # Collect candidate .exe files up to 2 levels deep
            candidates = []
            for dirpath, dirnames, filenames in os.walk(folder_path):
                depth = dirpath[len(folder_path):].count(os.sep)
                if depth > 2:
                    dirnames[:] = []
                    continue
                for fn in filenames:
                    if not fn.lower().endswith(".exe"):
                        continue
                    low = fn.lower()
                    if any(bad in low for bad in IGNORE_EXE_KEYWORDS):
                        continue
                    full_p = os.path.join(dirpath, fn)
                    try:
                        size_mb = os.path.getsize(full_p) / (1024 * 1024)
                    except Exception:
                        size_mb = 0
                    if size_mb >= 2.0:  # Ignore tiny helper binaries
                        candidates.append((full_p, low, size_mb))

            if not candidates:
                manual_needed.append({"folderName": folder, "folderPath": folder_path, "candidates": []})
                continue

            # Score candidates: exact match to folder name or single binary wins
            clean_folder = re.sub(r"[^a-z0-9]", "", folder.lower())
            best = None
            for full_p, low, size_mb in candidates:
                clean_exe = re.sub(r"[^a-z0-9]", "", low[:-4])
                if clean_exe == clean_folder or (len(clean_folder) >= 4 and clean_folder in clean_exe):
                    best = (full_p, low)
                    break

            if not best and len(candidates) == 1:
                best = (candidates[0][0], candidates[0][1])

            if best:
                full_p, low = best
                norm_p = _norm_path(full_p)
                if norm_p not in existing_paths:
                    GAME_EXECUTABLES[low] = {"title": folder, "launchPath": full_p}
                    get_or_create_game(data, folder, low, full_p)
                    existing_paths.add(norm_p)
                    existing_titles.add(folder.lower())
                    added.append({"title": folder, "exe": low, "path": full_p})
            else:
                # Multiple ambiguous .exes -> queue for manual user selection
                candidates.sort(key=lambda x: x[2], reverse=True)
                manual_needed.append({
                    "folderName": folder,
                    "folderPath": folder_path,
                    "candidates": [{"path": c[0], "exe": c[1], "sizeMb": round(c[2], 1)} for c in candidates[:6]],
                })

    save_executables(GAME_EXECUTABLES)
    save_data(data)
    return {"added": added, "manual": manual_needed, "scannedRoots": roots}

# ==========================================
# 4. SETTINGS SYNC (CONFIG / KEYBIND VAULT)
# ==========================================
def _dir_size(path):
    total = 0
    if os.path.isfile(path):
        return os.path.getsize(path)
    for root_d, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root_d, fn))
            except Exception:
                pass
    return total

def backup_game_configs(game, label=""):
    paths = game.get("configPaths") or []
    if not paths:
        return False, "No save or config files/folders linked for this game."

    game_vault = os.path.join(VAULT_DIR, game["id"])
    backups_root = os.path.join(game_vault, "backups")
    bid = f"b_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"
    snap_dir = os.path.join(backups_root, bid)
    os.makedirs(snap_dir, exist_ok=True)

    manifest = []
    copied = 0
    total_bytes = 0
    for idx, src in enumerate(paths):
        if not os.path.exists(src):
            continue
        base_name = os.path.basename(src.rstrip("\\/")) or f"item_{idx}"
        dst = os.path.join(snap_dir, f"{idx}_{base_name}")
        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
            total_bytes += _dir_size(dst)
            manifest.append({"index": idx, "name": base_name, "originalPath": src, "isDir": os.path.isdir(src)})
            copied += 1
        except Exception:
            continue

    if copied == 0:
        shutil.rmtree(snap_dir, ignore_errors=True)
        return False, "Could not copy any linked files (verify paths exist)."

    with open(os.path.join(snap_dir, "_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    game["lastBackup"] = stamp[:16]
    hist = game.setdefault("backupHistory", [])
    hist.insert(0, {
        "id": bid,
        "timestamp": stamp,
        "label": (label or "").strip() or f"Snapshot #{len(hist) + 1}",
        "fileCount": copied,
        "sizeBytes": total_bytes,
    })
    # Retain up to 12 backups per game to keep vault tidy
    while len(hist) > 12:
        old = hist.pop()
        old_dir = os.path.join(backups_root, old.get("id", ""))
        if os.path.isdir(old_dir):
            shutil.rmtree(old_dir, ignore_errors=True)

    return True, f"Saved backup '{hist[0]['label']}' ({copied} item(s)) at {stamp[:16]}"

def restore_game_configs(game, backup_id=""):
    game_vault = os.path.join(VAULT_DIR, game["id"])
    backups_root = os.path.join(game_vault, "backups")
    target_dir = ""
    if backup_id:
        cand = os.path.join(backups_root, os.path.basename(backup_id))
        if os.path.isfile(os.path.join(cand, "_manifest.json")):
            target_dir = cand
    elif game.get("backupHistory"):
        latest_id = game["backupHistory"][0].get("id", "")
        cand = os.path.join(backups_root, os.path.basename(latest_id))
        if os.path.isfile(os.path.join(cand, "_manifest.json")):
            target_dir = cand

    if not target_dir and os.path.isfile(os.path.join(game_vault, "_manifest.json")):
        target_dir = game_vault

    if not target_dir:
        return False, "No backup snapshot found in Save & Config Vault."

    with open(os.path.join(target_dir, "_manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    restored = 0
    for item in manifest:
        src = os.path.join(target_dir, f"{item['index']}_{item['name']}")
        dst = item["originalPath"]
        if not os.path.exists(src):
            continue
        try:
            if item["isDir"]:
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            restored += 1
        except Exception:
            continue

    if restored == 0:
        return False, "Failed to restore files (check folder permissions)."
    return True, f"Restored {restored} item(s) to original locations!"

def delete_game_backup(game, backup_id):
    hist = game.get("backupHistory") or []
    bid = os.path.basename((backup_id or "").strip())
    new_hist = [h for h in hist if h.get("id") != bid]
    if len(new_hist) == len(hist):
        return False, "Backup entry not found."
    game["backupHistory"] = new_hist
    bdir = os.path.join(VAULT_DIR, game["id"], "backups", bid)
    if os.path.isdir(bdir):
        shutil.rmtree(bdir, ignore_errors=True)
    game["lastBackup"] = new_hist[0]["timestamp"][:16] if new_hist else ""
    return True, "Deleted backup snapshot."

# ==========================================
# 5. WINDOWS PROCESS DETECTION & LAUNCHER
# ==========================================
def get_foreground_exe():
    try:
        hwnd = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid > 0:
            return psutil.Process(pid).name().lower()
    except Exception:
        pass
    return None

def find_running_game(data=None, cached_pid=None, cached_exe=None):
    # Ultra-fast path: if we already know the active game PID, check only that PID
    if cached_pid and cached_exe:
        try:
            p = psutil.Process(cached_pid)
            if p.is_running() and (p.name() or "").lower() == cached_exe:
                matched_id = None
                matched_title = None
                matched_lp = ""
                if data:
                    for g in data.get("games", []):
                        if (g.get("exeName") or "").lower() == cached_exe:
                            matched_id = g["id"]
                            matched_title = g["title"]
                            matched_lp = g.get("launchPath", "")
                            break
                if matched_title:
                    return cached_exe, matched_title, matched_lp, matched_id, cached_pid
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    path_lookup = {}
    known_exes = set(GAME_EXECUTABLES.keys())
    if data:
        for g in data.get("games", []):
            ex = (g.get("exeName") or "").strip().lower()
            if ex:
                known_exes.add(ex)
            lp = g.get("launchPath", "")
            if lp and "://" not in lp:
                path_lookup[_norm_path(lp)] = g

    if not known_exes:
        return None, None, "", None, None

    fallback = None
    # Iterate only pid + name first (no OpenProcess on unrelated processes)
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            exe = (proc.info["name"] or "").lower()
            if exe not in known_exes:
                continue
            pid = proc.info["pid"]
            try:
                full_path = proc.exe() or ""
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                full_path = ""
            if full_path and _norm_path(full_path) in path_lookup:
                g = path_lookup[_norm_path(full_path)]
                return exe, g["title"], g["launchPath"], g["id"], pid
            if fallback is None and exe in GAME_EXECUTABLES:
                entry = GAME_EXECUTABLES[exe]
                if full_path and os.path.exists(full_path) and not entry.get("launchPath"):
                    entry["launchPath"] = full_path
                    save_executables(GAME_EXECUTABLES)
                fallback = (exe, entry["title"], entry.get("launchPath", full_path), None, pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return fallback if fallback else (None, None, "", None, None)

def parse_launch_args(args_str):
    if not args_str or not args_str.strip():
        return []
    try:
        tokens = shlex.split(args_str, posix=False)
        cleaned = []
        for t in tokens:
            if len(t) >= 2 and ((t[0] == '"' and t[-1] == '"') or (t[0] == "'" and t[-1] == "'")):
                cleaned.append(t[1:-1])
            else:
                cleaned.append(t)
        return cleaned
    except Exception:
        return args_str.split()

def launch_game_target(target_path, launch_args=""):
    if not target_path:
        return False, "No executable path or launch URI configured."
    try:
        if "://" in target_path:
            os.startfile(target_path)
            return True, "Launched via URI"
        if not os.path.exists(target_path):
            return False, f"File not found: {target_path}"
        work_dir = os.path.dirname(target_path)
        extra_args = parse_launch_args(launch_args)
        subprocess.Popen([target_path, *extra_args], cwd=work_dir, close_fds=True)
        return True, "Launched"
    except Exception as e:
        return False, str(e)

def _cached_path_exists(lp):
    if not lp or "://" in lp:
        return True
    now = time.time()
    cached = _exe_exists_cache.get(lp)
    if cached and (now - cached[1]) < 15.0:
        return cached[0]
    ok = os.path.exists(lp)
    _exe_exists_cache[lp] = (ok, now)
    return ok

def build_state_payload(data):
    out_data = dict(data)
    enriched_games = []
    for g in data.get("games", []):
        gc = dict(g)
        lp = gc.get("launchPath", "")
        gc["exeMissing"] = bool(lp and "://" not in lp and not _cached_path_exists(lp))
        enriched_games.append(gc)
    out_data["games"] = enriched_games
    perf = get_system_perf() if (data.get("settings") or {}).get("showPerfMonitor") else None
    return {
        "data": out_data,
        "live": live_status,
        "rev": _state_rev,
        "perf": perf,
        "undoAvailable": len(_undo_stack) > 0,
        "undoLabel": _undo_stack[-1]["label"] if _undo_stack else "",
    }

def tracker_loop():
    global _state_rev
    active_exe = None
    active_pid = None
    active_game = None
    session_start_iso = None
    accumulated_seconds = 0.0
    last_tick = time.time()
    is_paused = False

    while True:
        now = time.time()
        dt = now - last_tick
        last_tick = now

        with state_lock:
            data = load_data()
            settings = data.get("settings") or {}
            tracking_on = settings.get("trackingEnabled", True)
            min_secs = max(1, int(settings.get("minSessionSeconds", 5)))
            running_exe, running_name, detected_path, matched_id, running_pid = (
                find_running_game(data, cached_pid=active_pid, cached_exe=active_exe)
                if tracking_on else (None, None, "", None, None)
            )
            fg_exe = get_foreground_exe() if running_exe else ""
            pause_setting = live_status["pauseOnBlur"]

            if active_game and not any(g["id"] == active_game["id"] for g in data["games"]):
                active_exe = None
                active_pid = None
                active_game = None
                session_start_iso = None
                accumulated_seconds = 0.0
                is_paused = False
                _state_rev += 1

            if running_exe and not active_exe:
                active_exe = running_exe
                active_pid = running_pid
                active_game = get_or_create_game(data, running_name, running_exe, detected_path, game_id=matched_id)
                session_start_iso = datetime.now(timezone.utc).isoformat()
                accumulated_seconds = 0.0
                is_paused = False
                _state_rev += 1
                if settings.get("autoMinimizeOnLaunch") and main_window:
                    try:
                        if settings.get("minimizeToTray"):
                            ensure_tray_icon()
                            main_window.hide()
                        else:
                            main_window.minimize()
                    except Exception:
                        pass

            elif running_exe and (
                (matched_id and active_game and active_game["id"] == matched_id)
                or (not matched_id and active_exe == running_exe)
            ):
                active_pid = running_pid
                if active_game is None or (matched_id and active_game.get("id") != matched_id):
                    active_game = get_or_create_game(data, running_name, running_exe, detected_path, game_id=matched_id or (active_game["id"] if active_game else None))
                should_pause = pause_setting and (fg_exe != running_exe)
                if should_pause != is_paused:
                    _state_rev += 1
                if should_pause:
                    is_paused = True
                else:
                    is_paused = False
                    accumulated_seconds += dt

            elif active_exe and (
                not running_exe
                or (matched_id and active_game and matched_id != active_game["id"])
                or (not matched_id and running_exe != active_exe)
            ):
                final_secs = round(accumulated_seconds)
                if final_secs >= min_secs and active_game:
                    end_iso = datetime.now(timezone.utc).isoformat()
                    active_game = get_or_create_game(data, active_game["title"], game_id=active_game["id"])
                    active_game["totalSeconds"] += final_secs
                    active_game["lastPlayed"] = end_iso
                    data["sessions"].insert(0, {
                        "id": f"sess_{uuid.uuid4().hex[:8]}",
                        "gameId": active_game["id"],
                        "startTime": session_start_iso,
                        "endTime": end_iso,
                        "durationSeconds": final_secs,
                        "autoPaused": pause_setting,
                    })
                    save_data(data)

                active_exe = None
                active_pid = None
                active_game = None
                accumulated_seconds = 0.0
                is_paused = False
                _state_rev += 1

            live_status["activeGame"] = active_game
            live_status["activeExe"] = active_exe
            live_status["isPaused"] = is_paused
            live_status["currentSessionSeconds"] = int(accumulated_seconds)

        time.sleep(POLL_INTERVAL)

# ==========================================
# 6. MULTI-THEME FROSTED GLASS DESKTOP UI
# ==========================================
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link rel="icon" type="image/png" href="/app-icon.png" />
<title>ChronoPlay PC — Launcher, Scanner &amp; Tracker</title>
<style>
  :root {
    --bg-base: #0d0c16;
    --bg-radial: #1b1830;
    --orb-1: #5b4df5;
    --orb-2: #0ea5e9;
    --orb-3: #8b5cf6;
    --glass-sidebar: rgba(20, 19, 32, 0.72);
    --glass-panel: rgba(26, 25, 42, 0.56);
    --glass-card: rgba(255, 255, 255, 0.05);
    --glass-card-hover: rgba(255, 255, 255, 0.095);
    --border-glass: rgba(255, 255, 255, 0.09);
    --border-highlight: rgba(255, 255, 255, 0.2);
    --surface-shadow: 0 18px 42px rgba(0, 0, 0, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.1);
    --text: #f1f5f9;
    --text-strong: #ffffff;
    --muted: #a1a1b5;
    --dim: #71718a;
    --accent: #7c6cf6;
    --accent-2: #a855f7;
    --green: #34d399;
    --amber: #fbbf24;
    --red: #f87171;
    --input-bg: rgba(255, 255, 255, 0.06);
    --select-opt-bg: #171626;
    --modal-bg: rgba(22, 21, 36, 0.86);
    --modal-backdrop: rgba(6, 5, 14, 0.65);
    --toast-bg: rgba(22, 21, 36, 0.92);
    --pill-bg: rgba(255, 255, 255, 0.08);
    --nav-hover: rgba(255, 255, 255, 0.06);
    --nav-active: rgba(255, 255, 255, 0.09);
    --scroll-thumb: rgba(255, 255, 255, 0.16);
  }

  /* THEME: DIMMED IPHONE WHITE FROSTED GLASS */
  body[data-theme="iphone"] {
    --bg-base: #c6cedc;
    --bg-radial: #dde3ef;
    --orb-1: #8da2e4;
    --orb-2: #76b6d8;
    --orb-3: #c398c2;
    --glass-sidebar: rgba(220, 226, 238, 0.72);
    --glass-panel: rgba(212, 219, 233, 0.62);
    --glass-card: rgba(230, 236, 246, 0.66);
    --glass-card-hover: rgba(239, 243, 250, 0.84);
    --border-glass: rgba(15, 23, 42, 0.1);
    --border-highlight: rgba(15, 23, 42, 0.2);
    --surface-shadow: 0 14px 34px rgba(15, 23, 42, 0.09), inset 0 1px 0 rgba(255, 255, 255, 0.72);
    --text: #1e293b;
    --text-strong: #0f172a;
    --muted: #475569;
    --dim: #5b6b82;
    --accent: #007aff;
    --accent-2: #5856d6;
    --green: #059669;
    --amber: #d97706;
    --red: #dc2626;
    --input-bg: rgba(232, 237, 246, 0.74);
    --select-opt-bg: #e2e8f0;
    --modal-bg: rgba(222, 228, 240, 0.9);
    --modal-backdrop: rgba(15, 23, 42, 0.34);
    --toast-bg: rgba(222, 228, 240, 0.95);
    --pill-bg: rgba(15, 23, 42, 0.07);
    --nav-hover: rgba(15, 23, 42, 0.06);
    --nav-active: rgba(0, 122, 255, 0.12);
    --scroll-thumb: rgba(15, 23, 42, 0.18);
  }
  body[data-theme="iphone"] .orb { opacity: 0.34; }

  /* THEME: DARK MODE FROSTED GLASS */
  body[data-theme="dark"] {
    --bg-base: #06070a;
    --bg-radial: #11131a;
    --orb-1: #272a36;
    --orb-2: #1b2130;
    --orb-3: #292436;
    --glass-sidebar: rgba(14, 15, 20, 0.8);
    --glass-panel: rgba(18, 20, 26, 0.68);
    --glass-card: rgba(255, 255, 255, 0.04);
    --glass-card-hover: rgba(255, 255, 255, 0.085);
    --border-glass: rgba(255, 255, 255, 0.08);
    --border-highlight: rgba(255, 255, 255, 0.18);
    --accent: #3b82f6;
    --accent-2: #60a5fa;
    --input-bg: rgba(255, 255, 255, 0.055);
    --select-opt-bg: #11131a;
    --modal-bg: rgba(16, 18, 24, 0.9);
    --toast-bg: rgba(16, 18, 24, 0.94);
  }
  body[data-theme="dark"] .orb { opacity: 0.4; }

  /* THEME: CYBERPUNK NEON */
  body[data-theme="cyberpunk"] {
    --bg-base: #090512; --bg-radial: #230c33;
    --orb-1: #ec4899; --orb-2: #06b6d4; --orb-3: #8b5cf6;
    --accent: #f472b6; --accent-2: #22d3ee;
  }
  /* THEME: EMERALD FOREST */
  body[data-theme="emerald"] {
    --bg-base: #040d0a; --bg-radial: #0b2920;
    --orb-1: #10b981; --orb-2: #0d9488; --orb-3: #3b82f6;
    --accent: #34d399; --accent-2: #2dd4bf;
  }
  /* THEME: SOLAR AMBER */
  body[data-theme="amber"] {
    --bg-base: #0e0804; --bg-radial: #291608;
    --orb-1: #f59e0b; --orb-2: #ea580c; --orb-3: #e11d48;
    --accent: #fbbf24; --accent-2: #fb7185;
  }
  /* THEME: TRANSPARENT FROSTED GLASS (OS ACRYLIC + MULTI-LAYER BLUR) */
  body[data-theme="transparent"] {
    --bg-base: transparent;
    --bg-radial: transparent;
    --orb-1: rgba(56, 189, 248, 0.25);
    --orb-2: rgba(129, 140, 248, 0.22);
    --orb-3: rgba(244, 114, 182, 0.16);
    --glass-sidebar: rgba(14, 18, 30, 0.28);
    --glass-panel: rgba(12, 16, 28, 0.16);
    --glass-card: rgba(255, 255, 255, 0.08);
    --glass-card-hover: rgba(255, 255, 255, 0.17);
    --border-glass: rgba(255, 255, 255, 0.22);
    --border-highlight: rgba(255, 255, 255, 0.42);
    --surface-shadow: 0 12px 34px rgba(0, 0, 0, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.28);
    --text: #f1f5f9;
    --text-strong: #ffffff;
    --muted: #cbd5e1;
    --dim: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #818cf8;
    --input-bg: rgba(255, 255, 255, 0.1);
    --select-opt-bg: #111827;
    --modal-bg: rgba(16, 20, 34, 0.64);
    --modal-backdrop: rgba(6, 8, 16, 0.44);
    --toast-bg: rgba(16, 20, 34, 0.74);
    --pill-bg: rgba(255, 255, 255, 0.11);
    --nav-hover: rgba(255, 255, 255, 0.11);
    --nav-active: rgba(56, 189, 248, 0.22);
    --scroll-thumb: rgba(255, 255, 255, 0.24);
  }
  body[data-theme="transparent"], html:has(body[data-theme="transparent"]) {
    background: transparent !important;
  }
  body[data-theme="transparent"] .ambient-canvas {
    background: rgba(10, 14, 24, 0.08) !important;
  }
  body[data-theme="transparent"] .orb { opacity: 0.14; }
  body[data-theme="transparent"] .sidebar,
  body[data-theme="transparent"] .center-pane,
  body[data-theme="transparent"] .right-panel {
    backdrop-filter: blur(26px) saturate(165%);
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.42);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; }
  html, body {
    height: 100vh; width: 100vw; overflow: hidden;
    font-family: "SF Pro Display", "SF Pro Text", "Segoe UI Variable Text", "Segoe UI Variable", "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, sans-serif;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
    background: var(--bg-base); color: var(--text);
    transition: background 0.3s ease, color 0.3s ease;
  }

  .ambient-canvas {
    position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden;
    background: radial-gradient(circle at 18% 12%, var(--bg-radial) 0%, var(--bg-base) 74%);
    transition: background 0.4s;
  }
  .custom-bg-layer {
    position: absolute; inset: -30px; background-size: cover; background-position: center;
    opacity: 0; transition: opacity 0.35s ease, filter 0.25s ease;
    filter: blur(18px); transform: scale(1.06);
  }
  .custom-bg-dim {
    position: absolute; inset: 0; background: var(--bg-base);
    opacity: 0; transition: opacity 0.25s ease;
  }
  .orb {
    position: absolute; border-radius: 50%; opacity: 0.28;
    transition: background 0.4s, opacity 0.4s; pointer-events: none;
  }
  .orb-1 { width: 640px; height: 640px; background: radial-gradient(circle, var(--orb-1) 0%, transparent 68%); top: -220px; left: -160px; }
  .orb-2 { width: 580px; height: 580px; background: radial-gradient(circle, var(--orb-2) 0%, transparent 68%); bottom: -210px; right: 12%; }
  .orb-3 { width: 500px; height: 500px; background: radial-gradient(circle, var(--orb-3) 0%, transparent 68%); top: 24%; right: -150px; }
  body.perf-saver * { animation: none !important; transition: none !important; }
  body.perf-saver .sidebar,
  body.perf-saver .center-pane,
  body.perf-saver .right-panel,
  body.perf-saver .tool-popover,
  body.perf-saver .modal,
  body.perf-saver .ctx-menu,
  body.perf-saver .bulk-bar {
    backdrop-filter: none !important;
  }
  body.perf-saver .orb { display: none; }

  ::-webkit-scrollbar { width: 5px; height: 5px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--scroll-thumb); border-radius: 99px; }

  /* 3-COLUMN GLASS SHELL */
  .app-shell {
    position: relative; z-index: 1;
    display: grid; grid-template-columns: 214px 1fr 280px; height: 100vh;
  }

  /* LEFT SIDEBAR */
  .sidebar {
    background: var(--glass-sidebar);
    backdrop-filter: blur(14px) saturate(145%);
    border-right: 1px solid var(--border-glass);
    padding: 20px 14px 16px;
    display: flex; flex-direction: column; justify-content: space-between;
    overflow-y: auto; overflow-x: hidden;
  }
  .brand { display: flex; align-items: center; gap: 10px; padding: 2px 8px 18px; }
  .brand-symbols {
    display: inline-flex; align-items: center; gap: 3px;
    padding: 6px 8px; border-radius: 10px;
    background: var(--pill-bg); border: 1px solid var(--border-glass);
  }
  .brand-title { font-size: 14.5px; font-weight: 700; letter-spacing: -0.02em; color: var(--text-strong); }

  .nav-group { margin-top: 8px; display: flex; flex-direction: column; gap: 3px; }
  .nav-label {
    font-size: 11px; font-weight: 600; letter-spacing: 0.02em;
    color: var(--dim); padding: 6px 10px 4px; display: flex; justify-content: space-between; align-items: center;
  }
  .nav-btn {
    position: relative;
    display: flex; align-items: center; justify-content: space-between; width: 100%; text-align: left;
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 8px 11px; border-radius: 10px; font-size: 13px; font-weight: 500; cursor: pointer;
    transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1), background 0.16s, color 0.16s, border-color 0.16s, box-shadow 0.16s;
    gap: 6px;
  }
  .nav-btn:hover {
    background: var(--nav-hover); color: var(--text-strong); border-color: var(--border-glass);
    transform: translateX(6px); box-shadow: 0 6px 16px rgba(0, 0, 0, 0.14);
  }
  .nav-btn.active { background: var(--nav-active); color: var(--text-strong); font-weight: 600; }
  .nav-btn.active::before {
    content: ""; position: absolute; left: -14px; top: 8px; bottom: 8px; width: 3px;
    border-radius: 0 4px 4px 0; background: var(--accent);
    transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .nav-btn.active:hover::before { transform: translateX(-6px); }
  .nav-left-inner { display: flex; align-items: center; gap: 9px; min-width: 0; }
  .nav-right { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
  .nav-del {
    opacity: 0; font-size: 11px; color: var(--dim); padding: 0 4px; border-radius: 4px; transition: 0.14s;
  }
  .nav-btn:hover .nav-del { opacity: 1; }
  .nav-del:hover { color: var(--red); background: rgba(248,113,113,0.18); }
  .badge-count {
    font-size: 10.5px; padding: 1px 6px; border-radius: 99px;
    background: var(--pill-bg); color: var(--dim); font-weight: 600;
  }

  .theme-dots { display: flex; gap: 7px; padding: 6px 10px; align-items: center; flex-wrap: wrap; }
  .theme-dot {
    width: 19px; height: 19px; border-radius: 50%; cursor: pointer;
    border: 2px solid var(--border-highlight); transition: 0.15s;
  }
  .theme-dot.active { transform: scale(1.18); border-color: var(--accent); box-shadow: 0 0 10px var(--accent); }

  .sidebar-footer { display: flex; flex-direction: column; gap: 7px; padding-top: 12px; border-top: 1px solid var(--border-glass); }
  .credit-link {
    background: none; border: none; padding: 4px 2px 0; cursor: pointer;
    font-family: inherit; font-size: 10.5px; font-weight: 500; letter-spacing: 0.02em;
    text-align: center; width: 100%;
    color: rgba(255, 255, 255, 0.56);
    text-shadow: 0 0 6px rgba(255, 255, 255, 0.14);
    transition: color 0.18s, text-shadow 0.18s;
  }
  body[data-theme="iphone"] .credit-link {
    color: rgba(51, 65, 85, 0.78);
    text-shadow: 0 0 4px rgba(255, 255, 255, 0.35);
  }
  .credit-link:hover {
    color: rgba(255, 255, 255, 0.92);
    text-shadow: 0 0 10px rgba(255, 255, 255, 0.36);
  }
  body[data-theme="iphone"] .credit-link:hover {
    color: #0f172a;
    text-shadow: 0 0 8px rgba(255, 255, 255, 0.7);
  }
  .btn {
    background: var(--pill-bg); color: var(--text);
    border: 1px solid var(--border-glass);
    padding: 7px 11px; border-radius: 10px; font-size: 12.5px; font-weight: 500; cursor: pointer; transition: 0.16s;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    font-family: inherit;
  }
  .btn:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); }
  .btn.primary {
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    border: 1px solid rgba(255,255,255,0.25); font-weight: 600; color: #fff;
  }
  .btn.play {
    background: linear-gradient(135deg, rgba(16,185,129,0.94), rgba(5,150,105,0.94));
    border: 1px solid rgba(255,255,255,0.3); font-weight: 600; color: #fff;
    padding: 6px 13px; font-size: 12px;
  }
  .btn.play.running {
    background: rgba(52,211,153,0.18); border: 1px solid rgba(52,211,153,0.45);
    color: var(--green); cursor: default;
  }
  .btn.ghost-sm { padding: 5px 9px; font-size: 11.5px; color: var(--muted); background: var(--pill-bg); }
  .btn.warn-btn {
    background: rgba(251,191,36,0.22); border: 1px solid rgba(251,191,36,0.5);
    color: var(--amber); font-weight: 600; padding: 6px 11px; font-size: 12px;
  }
  .btn.warn-btn:hover { background: rgba(251,191,36,0.36); color: var(--text-strong); }
  .btn.danger {
    background: rgba(248,113,113,0.16); border: 1px solid rgba(248,113,113,0.38);
    color: var(--red); font-weight: 600;
  }
  .btn.danger:hover { background: rgba(248,113,113,0.3); border-color: rgba(248,113,113,0.6); color: #fff; }

  /* CENTER LIBRARY WORKSPACE */
  .center-pane {
    position: relative; padding: 18px 22px 18px;
    display: flex; flex-direction: column; gap: 14px;
    height: 100vh; overflow: hidden;
    background: var(--glass-panel);
  }
  .center-scroll {
    flex: 1; overflow-y: auto; padding-right: 4px; padding-bottom: 66px;
    display: flex; flex-direction: column; gap: 22px; min-height: 0;
  }

  /* IMAGE 4 STYLE TOOLBAR */
  .top-toolbar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-shrink: 0; position: relative;
  }
  .toolbar-left { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
  .search-pill-wrap {
    display: flex; align-items: center; gap: 8px; flex: 1; max-width: 320px;
    background: var(--input-bg); border: 1px solid var(--border-glass);
    border-radius: 12px; padding: 7px 12px; transition: border-color 0.16s, max-width 0.2s;
  }
  .search-pill-wrap:focus-within { border-color: var(--accent); max-width: 380px; }
  .search-input {
    border: none; background: transparent; color: var(--text-strong);
    font-size: 13px; width: 100%; user-select: text; font-family: inherit;
  }
  .search-input::placeholder { color: var(--dim); }
  .search-input:focus { outline: none; }

  .toolbar-icon-group {
    display: flex; align-items: center; gap: 7px; flex-shrink: 0;
  }
  .tool-square-btn {
    position: relative;
    width: 36px; height: 36px; border-radius: 11px;
    background: var(--input-bg); border: 1px solid var(--border-glass);
    color: var(--muted); display: grid; place-items: center; cursor: pointer;
    transition: background 0.16s, border-color 0.16s, color 0.16s, transform 0.14s;
  }
  .tool-square-btn:hover, .tool-square-btn.active {
    background: var(--glass-card-hover); color: var(--text-strong); border-color: var(--accent);
    transform: translateY(-1px);
  }
  .tool-dot {
    position: absolute; top: 6px; right: 6px; width: 6px; height: 6px;
    border-radius: 50%; background: var(--accent); display: none;
  }
  .tool-square-btn.has-filter .tool-dot { display: block; }

  .tool-popover {
    position: absolute; top: 44px; right: 0; z-index: 45;
    width: 260px; padding: 13px; border-radius: 14px;
    background: var(--modal-bg); backdrop-filter: blur(30px) saturate(185%);
    border: 1px solid var(--border-highlight); box-shadow: var(--surface-shadow);
    display: none; flex-direction: column; gap: 9px;
  }
  .tool-popover.open { display: flex; }
  .pop-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--dim); }
  .pop-option {
    display: flex; align-items: center; justify-content: space-between;
    padding: 7px 10px; border-radius: 9px; font-size: 12.5px; cursor: pointer;
    background: transparent; border: 1px solid transparent; color: var(--text); width: 100%; text-align: left; font-family: inherit;
  }
  .pop-option:hover { background: var(--nav-hover); }
  .pop-option.active { background: var(--nav-active); border-color: var(--accent); font-weight: 600; color: var(--text-strong); }
  .select-input {
    width: 100%; background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: 9px;
    padding: 7px 10px; font-size: 12.5px; font-family: inherit; cursor: pointer;
  }
  .select-input option { background: var(--select-opt-bg); color: var(--text-strong); }

  /* QUICK ADD INLINE DRAWER */
  .quick-add-drawer {
    display: none; align-items: center; gap: 8px; flex-wrap: wrap;
    padding: 10px 12px; border-radius: 13px;
    background: var(--glass-card); border: 1px solid var(--border-highlight);
    box-shadow: var(--surface-shadow); flex-shrink: 0;
  }
  .quick-add-drawer.open { display: flex; }
  .quick-add-drawer input {
    background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: 9px;
    padding: 6px 10px; font-size: 12.5px; font-family: inherit; user-select: text;
  }
  .quick-add-drawer input:focus { outline: none; border-color: var(--accent); }

  .lib-subheader {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-shrink: 0;
  }
  .lib-subheader h2 { font-size: 16px; font-weight: 650; letter-spacing: -0.015em; color: var(--text-strong); }
  .active-filters-strip { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .filter-chip {
    font-size: 11px; padding: 2px 8px; border-radius: 999px;
    background: var(--nav-active); border: 1px solid var(--accent); color: var(--text-strong);
    display: inline-flex; align-items: center; gap: 5px; cursor: pointer;
  }

  /* GAME COVER-ART GRID (ADAPTIVE + MANUAL OVERRIDES) */
  .game-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(255px, 1fr));
    gap: 16px; align-content: start;
  }
  .game-grid.size-1 { grid-template-columns: minmax(320px, 580px); justify-content: center; }
  .game-grid.size-1 .game-card { aspect-ratio: 16 / 9; }
  .game-grid.size-few { grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 18px; }
  .game-grid.size-med { grid-template-columns: repeat(auto-fill, minmax(245px, 1fr)); gap: 15px; }
  .game-grid.size-dense { grid-template-columns: repeat(auto-fill, minmax(195px, 1fr)); gap: 12px; }
  body[data-card-size="compact"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(195px, 1fr)); gap: 12px; }
  body[data-card-size="balanced"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 15px; }
  body[data-card-size="large"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(310px, 1fr)); gap: 18px; }

  .game-card {
    position: relative;
    aspect-ratio: 16 / 9.4;
    border-radius: 16px; overflow: hidden;
    background: linear-gradient(135deg, #1e1b38, #0f172a);
    border: 1px solid var(--border-glass);
    box-shadow: var(--surface-shadow);
    transition: transform 0.2s cubic-bezier(0.22,1,0.36,1), border-color 0.2s ease, box-shadow 0.2s ease;
    cursor: pointer;
  }
  body[data-card-style="sharp"] .game-card { border-radius: 7px; }
  body[data-card-style="neon"] .game-card { border-color: rgba(124,108,246,0.35); }
  .game-card:hover {
    transform: translateY(-5px) scale(1.015);
    border-color: var(--accent);
    box-shadow: 0 20px 42px rgba(0, 0, 0, 0.44), 0 0 0 1px var(--accent);
  }
  .game-card.selected, .game-list-row.selected {
    border-color: var(--accent);
    box-shadow: 0 0 0 2px var(--accent), 0 14px 32px rgba(0, 0, 0, 0.36);
  }
  .select-check {
    position: absolute; top: 10px; right: 10px; z-index: 4;
    width: 22px; height: 22px; border-radius: 50%;
    background: var(--accent); color: #fff; font-size: 12px; font-weight: 700;
    display: none; place-items: center; box-shadow: 0 4px 10px rgba(0,0,0,0.4);
  }
  .game-card.selected .select-check { display: grid; }
  .game-card.selected .fav-btn { display: none; }

  /* EMPTY / WELCOME STATE */
  .empty-welcome {
    display: none; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 42px 26px; margin: auto; max-width: 500px;
    border-radius: 22px; background: var(--glass-card); border: 1px solid var(--border-glass);
    box-shadow: var(--surface-shadow); gap: 12px;
  }
  .empty-welcome.show { display: flex; }
  .empty-icon {
    width: 62px; height: 62px; border-radius: 18px;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    display: grid; place-items: center; color: #fff; font-size: 26px;
    box-shadow: 0 12px 28px rgba(0,0,0,0.28);
  }

  /* QUICK LAUNCH COMPACT HOVER CONTROLS */
  .ql-item {
    position: relative; display: flex; align-items: center; justify-content: space-between;
    padding: 6px 8px; border-radius: 9px; gap: 6px;
    color: var(--muted); transition: 0.16s; cursor: pointer;
    border: 1px solid transparent;
  }
  .ql-item:hover {
    background: var(--nav-hover); color: var(--text-strong); border-color: var(--border-glass);
    transform: translateX(4px);
  }
  .ql-item.dragging { opacity: 0.45; }
  .ql-actions { display: none; align-items: center; gap: 2px; flex-shrink: 0; }
  .ql-item:hover .ql-actions { display: flex; }
  .ql-item:hover .ql-kbd { display: none; }
  .ql-btn {
    width: 20px; height: 20px; border-radius: 6px; border: none;
    background: var(--pill-bg); color: var(--text); font-size: 10px;
    display: grid; place-items: center; cursor: pointer;
  }
  .ql-btn:hover { background: var(--accent); color: #fff; }
  .ql-btn.del:hover { background: var(--red); color: #fff; }

  /* RIGHT-CLICK CONTEXT MENU */
  .ctx-menu {
    position: fixed; z-index: 95; min-width: 210px; padding: 6px;
    border-radius: 13px; background: var(--modal-bg);
    backdrop-filter: blur(30px) saturate(185%);
    border: 1px solid var(--border-highlight); box-shadow: var(--surface-shadow);
    display: none; flex-direction: column; gap: 2px;
  }
  .ctx-menu.open { display: flex; }
  .ctx-item {
    display: flex; align-items: center; gap: 9px; width: 100%; text-align: left;
    padding: 7px 10px; border-radius: 8px; border: none; background: transparent;
    color: var(--text); font-size: 12.5px; font-weight: 500; cursor: pointer; font-family: inherit;
  }
  .ctx-item:hover { background: var(--nav-active); color: var(--text-strong); }
  .ctx-item.danger { color: var(--red); }
  .ctx-item.danger:hover { background: rgba(248,113,113,0.18); color: var(--red); }
  .ctx-sep { height: 1px; background: var(--border-glass); margin: 4px 6px; }

  /* BULK SELECTION BAR & DRAG-DROP OVERLAY */
  .bulk-bar {
    position: absolute; left: 22px; right: 78px; bottom: 20px; z-index: 25;
    display: none; align-items: center; justify-content: space-between; gap: 10px;
    padding: 9px 14px; border-radius: 14px;
    background: var(--modal-bg); backdrop-filter: blur(28px) saturate(180%);
    border: 1px solid var(--accent); box-shadow: var(--surface-shadow);
  }
  .bulk-bar.open { display: flex; }
  .drop-overlay {
    position: fixed; inset: 0; z-index: 99; display: none; place-items: center;
    background: var(--modal-backdrop); backdrop-filter: blur(10px); pointer-events: none;
  }
  .drop-overlay.open { display: grid; }
  .drop-box {
    padding: 36px 52px; border-radius: 22px; text-align: center;
    background: var(--modal-bg); border: 2px dashed var(--accent);
    box-shadow: var(--surface-shadow); color: var(--text-strong);
  }

  /* DEDICATED FULL SETTINGS PAGE */
  .settings-page {
    flex: 1; display: none; flex-direction: column; gap: 14px; min-height: 0; overflow: hidden;
  }
  .settings-page.open { display: flex; }
  .settings-shell {
    flex: 1; display: grid; grid-template-columns: 185px 1fr; gap: 14px; min-height: 0; overflow: hidden;
  }
  .settings-nav {
    display: flex; flex-direction: column; gap: 4px; padding: 10px;
    border-radius: 15px; background: var(--glass-card); border: 1px solid var(--border-glass);
    overflow-y: auto;
  }
  .settings-nav-btn {
    width: 100%; text-align: left; padding: 8px 11px; border-radius: 9px;
    border: 1px solid transparent; background: transparent; color: var(--muted);
    font-size: 12.5px; font-weight: 500; cursor: pointer; font-family: inherit; transition: 0.15s;
  }
  .settings-nav-btn:hover { background: var(--nav-hover); color: var(--text-strong); transform: translateX(4px); }
  .settings-nav-btn.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); font-weight: 600; }
  .settings-body {
    padding: 14px 16px; border-radius: 15px; background: var(--glass-card); border: 1px solid var(--border-glass);
    overflow-y: auto; display: flex; flex-direction: column; gap: 12px;
  }
  .game-cover-img {
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block;
    transition: transform 0.34s ease, filter 0.24s ease;
  }
  .game-card:hover .game-cover-img { transform: scale(1.06); filter: brightness(0.86); }
  .game-cover-fallback {
    position: absolute; inset: 0; display: grid; place-items: center;
    font-size: 32px; font-weight: 800; letter-spacing: 1px; color: rgba(255,255,255,0.88);
    background: radial-gradient(circle at 25% 25%, var(--accent), #0f172a 82%);
  }
  .game-cover-shade {
    position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(180deg, rgba(6,8,18,0.28) 0%, rgba(6,8,18,0.12) 40%, rgba(6,8,18,0.92) 100%);
  }
  .card-top-row {
    position: absolute; top: 10px; left: 10px; right: 10px; z-index: 3;
    display: flex; justify-content: space-between; align-items: center; gap: 6px;
  }
  /* CONSISTENT STATUS BADGE */
  .status-badge {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 9px; border-radius: 999px;
    background: rgba(12, 16, 30, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.2);
    color: #e2e8f0; font-size: 10px; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase;
  }
  .status-badge .s-dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
  .status-badge.running { background: rgba(16, 185, 129, 0.34); border-color: rgba(52, 211, 153, 0.72); color: #6ee7b7; }
  .status-badge.paused { background: rgba(245, 158, 11, 0.34); border-color: rgba(251, 191, 36, 0.72); color: #fde68a; }
  .status-badge.missing { background: rgba(239, 68, 68, 0.38); border-color: rgba(248, 113, 113, 0.75); color: #fecaca; }
  .status-badge.unplayed { background: rgba(100, 116, 139, 0.42); border-color: rgba(148, 163, 184, 0.45); color: #cbd5e1; }
  .status-badge.ready { background: rgba(15, 23, 42, 0.72); border-color: rgba(255, 255, 255, 0.22); color: #f8fafc; }

  .fav-btn {
    height: 28px; padding: 0 8px; border-radius: 999px;
    background: rgba(12, 16, 30, 0.76);
    border: 1px solid rgba(255, 255, 255, 0.2); color: rgba(255, 255, 255, 0.88);
    display: inline-flex; align-items: center; gap: 4px; cursor: pointer; transition: 0.16s;
    font-size: 10.5px; font-weight: 600; font-family: inherit;
  }
  .fav-btn .fav-label { display: none; }
  .game-card:hover .fav-btn .fav-label, .fav-btn.active .fav-label { display: inline; }
  .fav-btn:hover { background: rgba(15, 23, 42, 0.88); color: #fff; border-color: rgba(255,255,255,0.45); }
  .fav-btn.active { background: var(--accent); border-color: rgba(255,255,255,0.45); color: #fff; }

  .card-bottom {
    position: absolute; left: 13px; right: 13px; bottom: 11px; z-index: 3;
    display: flex; align-items: flex-end; justify-content: space-between; gap: 10px;
  }
  .card-title-block { min-width: 0; flex: 1; }
  .game-title {
    font-weight: 650; font-size: 14.5px; letter-spacing: -0.015em; color: #ffffff;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.85);
  }
  .card-meta {
    font-size: 11px; color: rgba(226, 232, 240, 0.86); margin-top: 2px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.75);
  }
  .card-hover-play {
    opacity: 0; transform: translateY(6px) scale(0.95);
    transition: opacity 0.18s ease, transform 0.18s ease; flex-shrink: 0;
  }
  .game-card:hover .card-hover-play,
  .game-card.force-actions .card-hover-play {
    opacity: 1; transform: translateY(0) scale(1);
  }

  /* COMPACT LIST VIEW */
  .game-list-view { display: flex; flex-direction: column; gap: 8px; }
  .game-list-row {
    display: flex; align-items: center; gap: 12px; padding: 9px 12px;
    border-radius: 13px; background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: 0.16s;
  }
  .game-list-row:hover {
    background: var(--glass-card-hover); border-color: var(--accent); transform: translateX(3px);
  }
  .list-thumb {
    width: 76px; height: 42px; border-radius: 8px; object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); border: 1px solid var(--border-glass);
    display: grid; place-items: center; font-weight: 700; color: var(--accent);
  }
  .list-info { flex: 1; min-width: 0; }
  .list-title { font-weight: 600; font-size: 13.5px; color: var(--text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .list-sub { font-size: 11.5px; color: var(--dim); margin-top: 2px; }

  /* SHELVES BELOW LIBRARY */
  .shelf-section { display: flex; flex-direction: column; gap: 10px; }
  .shelf-head { display: flex; justify-content: space-between; align-items: center; }
  .shelf-head h3 { font-size: 13.5px; font-weight: 600; color: var(--text-strong); }
  .shelf-sub { font-size: 11.5px; color: var(--dim); }
  .shelf-row {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: 12px;
  }
  .shelf-mini-card {
    display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 12px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: 0.16s;
  }
  .shelf-mini-card:hover { background: var(--glass-card-hover); border-color: var(--accent); transform: translateY(-2px); }
  .shelf-mini-img {
    width: 56px; height: 34px; border-radius: 7px; object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); display: grid; place-items: center; font-weight: 700; font-size: 11px; color: var(--accent);
  }

  /* DEDICATED GAME DETAILS VIEW (INSPIRED BY IMAGES 1-3) */
  .details-view {
    flex: 1; overflow-y: auto; padding-right: 4px; padding-bottom: 24px;
    display: none; flex-direction: column; gap: 16px; min-height: 0;
  }
  .details-view.open { display: flex; }
  .details-topbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .details-hero {
    position: relative; border-radius: 18px; overflow: hidden; min-height: 270px;
    border: 1px solid var(--border-glass); box-shadow: var(--surface-shadow);
    display: flex; flex-direction: column; justify-content: flex-end; padding: 22px;
    background: linear-gradient(135deg, #1b1934, #0d111f);
  }
  .details-hero-img {
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; object-position: center 22%; opacity: 0.86;
  }
  .details-hero-grad {
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(8,10,20,0.06) 0%, rgba(8,10,20,0.34) 48%, rgba(8,10,20,0.92) 100%);
  }
  .details-hero-body { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 12px; }
  .details-title-row { display: flex; align-items: flex-end; gap: 15px; }
  .details-icon {
    width: 56px; height: 56px; border-radius: 12px; object-fit: cover; flex-shrink: 0;
    border: 1px solid rgba(255,255,255,0.28); background: rgba(15,23,42,0.75);
    display: grid; place-items: center; font-size: 20px; font-weight: 800; color: #fff;
    box-shadow: 0 10px 26px rgba(0,0,0,0.48);
  }
  .details-icon.poster { width: 68px; height: 100px; border-radius: 10px; }
  .details-icon.wide-thumb { width: 96px; height: 54px; border-radius: 10px; }
  .details-title { font-size: 24px; font-weight: 700; letter-spacing: -0.025em; color: #fff; }
  .details-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; align-items: center; }
  .tag-pill {
    font-size: 11px; padding: 3px 9px; border-radius: 999px;
    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.18); color: #f1f5f9;
  }
  .details-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .details-actions .btn.play-lg {
    padding: 9px 22px; font-size: 13.5px; border-radius: 11px;
  }
  .details-actions .btn-glass-dark {
    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.2); color: #fff;
  }
  .details-actions .btn-glass-dark:hover { background: rgba(255,255,255,0.22); }

  .details-stats-bar {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
  }
  .d-stat-box {
    border-radius: 13px; padding: 12px 14px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
  }
  .d-stat-val { font-size: 17px; font-weight: 700; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; }
  .d-stat-lbl { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--dim); font-weight: 600; }

  .details-columns { display: grid; grid-template-columns: 1.25fr 1fr; gap: 14px; }
  .details-panel {
    border-radius: 15px; padding: 15px; display: flex; flex-direction: column; gap: 10px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
  }
  .details-panel h4 { font-size: 13px; font-weight: 650; color: var(--text-strong); display: flex; justify-content: space-between; align-items: center; }
  .kv-row {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 6px 0; border-bottom: 1px solid var(--border-glass); font-size: 12.5px;
  }
  .kv-row:last-child { border-bottom: none; }
  .kv-k { color: var(--dim); }
  .kv-v { color: var(--text-strong); font-weight: 600; text-align: right; word-break: break-all; }
  .notes-box {
    width: 100%; min-height: 92px; resize: vertical;
    background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: 10px;
    padding: 9px 11px; font-size: 12.5px; font-family: inherit; user-select: text;
  }
  .notes-box:focus { outline: none; border-color: var(--accent); }
  .ach-row {
    display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: 10px;
    background: var(--pill-bg); border: 1px solid var(--border-glass);
  }
  .ach-check {
    width: 18px; height: 18px; border-radius: 6px; border: 1.5px solid var(--border-highlight);
    background: transparent; cursor: pointer; display: grid; place-items: center; flex-shrink: 0; color: #fff; font-size: 11px;
  }
  .ach-check.done { background: var(--green); border-color: var(--green); }

  /* FLOATING + ADD BUTTON */
  .fab-add {
    position: absolute; right: 22px; bottom: 20px; z-index: 20;
    width: 44px; height: 44px; border-radius: 50%;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    border: 1px solid rgba(255, 255, 255, 0.35);
    color: #fff; font-size: 22px; font-weight: 500; line-height: 1;
    display: grid; place-items: center; cursor: pointer;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.32);
    transition: transform 0.16s ease, box-shadow 0.16s ease;
  }
  .fab-add:hover { transform: scale(1.08); box-shadow: 0 14px 32px rgba(0, 0, 0, 0.42); }

  /* RIGHT ACTIVITY & TRACKER PANEL (PERMANENTLY VISIBLE) */
  .right-panel {
    background: var(--glass-sidebar);
    backdrop-filter: blur(14px) saturate(145%);
    border-left: 1px solid var(--border-glass);
    padding: 16px 14px; display: flex; flex-direction: column; gap: 11px;
    height: 100vh; overflow: hidden;
  }
  .now-card {
    position: relative; border-radius: 15px; padding: 14px; overflow: hidden;
    background: var(--glass-card); border: 1px solid var(--border-glass);
    box-shadow: var(--surface-shadow); flex-shrink: 0; transition: border-color 0.25s, box-shadow 0.25s;
  }
  .now-card.is-live {
    border-color: rgba(52, 211, 153, 0.55);
    box-shadow: 0 14px 32px rgba(16, 185, 129, 0.18), inset 0 1px 0 rgba(255,255,255,0.2);
  }
  .now-card.is-paused {
    border-color: rgba(251, 191, 36, 0.55);
    box-shadow: 0 14px 32px rgba(245, 158, 11, 0.15);
  }
  .now-bg {
    position: absolute; inset: 0; background-size: cover; background-position: center;
    opacity: 0.22; filter: blur(18px); transform: scale(1.2); pointer-events: none;
  }
  .now-content { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 9px; }
  .status-pill {
    display: inline-flex; align-items: center; gap: 6px; font-size: 10px; font-weight: 700;
    padding: 3px 9px; border-radius: 999px; width: fit-content;
    background: var(--pill-bg); border: 1px solid var(--border-glass); color: var(--muted);
    letter-spacing: 0.04em;
  }
  .status-pill.active { background: rgba(52,211,153,0.2); border-color: rgba(52,211,153,0.45); color: var(--green); }
  .status-pill.paused { background: rgba(251,191,36,0.2); border-color: rgba(251,191,36,0.45); color: var(--amber); }
  .dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; box-shadow: 0 0 8px currentColor; }
  .now-row { display: flex; align-items: center; gap: 10px; }
  .now-cover {
    width: 60px; height: 42px; border-radius: 9px; object-fit: cover; flex-shrink: 0;
    border: 1px solid var(--border-glass); background: var(--pill-bg);
    display: grid; place-items: center; font-weight: 700; font-size: 12px; color: var(--accent);
  }
  .now-title { font-size: 14px; font-weight: 700; color: var(--text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .now-sub { font-size: 11px; color: var(--dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .timer-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding-top: 6px; border-top: 1px solid var(--border-glass); }
  .timer {
    font-family: "JetBrains Mono", "Cascadia Mono", ui-monospace, monospace;
    font-variant-numeric: tabular-nums; font-size: 22px; font-weight: 700; color: var(--text-strong);
  }

  .stats-trio { display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px; flex-shrink: 0; }
  .kpi-mini {
    border-radius: 11px; padding: 8px 9px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
  }
  .kpi-label { font-size: 10px; color: var(--dim); font-weight: 500; }
  .kpi-val { font-size: 13.5px; font-weight: 700; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .most-played-card {
    display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 12px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: 0.16s; flex-shrink: 0;
  }
  .most-played-card:hover { background: var(--glass-card-hover); border-color: var(--accent); }
  .mp-cover {
    width: 46px; height: 30px; border-radius: 7px; object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); display: grid; place-items: center; font-weight: 700; font-size: 11px; color: var(--accent);
  }

  .panel-section-head {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 11px; font-weight: 650; text-transform: uppercase; letter-spacing: 0.04em; color: var(--dim); flex-shrink: 0;
  }
  .chart-box {
    display: flex; align-items: flex-end; justify-content: space-between; gap: 6px;
    height: 62px; padding: 4px 2px; border-bottom: 1px solid var(--border-glass); flex-shrink: 0;
  }
  .chart-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 4px; height: 100%; justify-content: flex-end; }
  .chart-bar {
    width: 100%; max-width: 18px;
    background: linear-gradient(180deg, var(--accent), var(--accent-2));
    border-radius: 5px 5px 2px 2px; min-height: 4px; opacity: 0.85;
  }
  .chart-day { font-size: 9.5px; color: var(--dim); }

  .scroll-area { flex: 1; overflow-y: auto; padding-right: 2px; display: flex; flex-direction: column; gap: 6px; min-height: 0; }
  .session-row {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    padding: 7px 9px; border-radius: 10px; cursor: pointer;
    background: var(--glass-card); border: 1px solid var(--border-glass); font-size: 12px; transition: 0.14s;
  }
  .session-row:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); }
  .session-badge {
    font-family: ui-monospace, monospace; font-weight: 600; font-size: 11px; color: var(--green);
    background: rgba(52,211,153,0.14); border: 1px solid rgba(52,211,153,0.28);
    padding: 2px 7px; border-radius: 6px; flex-shrink: 0;
  }

  /* TOAST & MODALS & SETTINGS & TIMELINE & PERF WIDGET */
  .toast {
    position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%);
    background: var(--toast-bg); backdrop-filter: blur(22px);
    border: 1px solid var(--border-highlight);
    color: var(--text-strong); padding: 9px 16px; border-radius: 999px; font-size: 12.5px; font-weight: 500;
    box-shadow: var(--surface-shadow); opacity: 0; pointer-events: none; transition: 0.2s; z-index: 90;
    display: inline-flex; align-items: center; gap: 10px;
  }
  .toast.show { opacity: 1; }
  .toast.has-undo.show { pointer-events: auto; }
  .toast-undo {
    padding: 2px 9px; border-radius: 999px; border: 1px solid var(--accent);
    background: var(--nav-active); color: var(--text-strong); font-size: 11px; font-weight: 650;
    cursor: pointer; font-family: inherit;
  }
  .toast-undo:hover { background: var(--accent); color: #fff; }

  .timeline-page {
    flex: 1; display: none; flex-direction: column; gap: 14px; min-height: 0; overflow-y: auto; padding-right: 4px;
  }
  .timeline-page.open { display: flex; }
  .timeline-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
  .tl-cols { display: grid; grid-template-columns: 1fr 1.15fr; gap: 14px; }
  @media (max-width: 980px) { .tl-cols { grid-template-columns: 1fr; } }
  .tl-game-row {
    display: flex; flex-direction: column; gap: 5px; padding: 9px 11px; border-radius: 11px;
    background: var(--glass-card); border: 1px solid var(--border-glass); cursor: pointer; transition: 0.14s;
  }
  .tl-game-row:hover { background: var(--glass-card-hover); border-color: var(--accent); }
  .tl-track { height: 6px; border-radius: 999px; background: var(--pill-bg); overflow: hidden; }
  .tl-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }

  .perf-widget {
    border-radius: 12px; padding: 10px; background: var(--glass-card);
    border: 1px solid var(--border-glass); display: none; flex-direction: column; gap: 7px; flex-shrink: 0;
  }
  .perf-widget.open { display: flex; }
  .perf-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
  .perf-cell {
    background: var(--pill-bg); border-radius: 8px; padding: 6px 7px; text-align: center;
  }
  .perf-k { font-size: 9.5px; color: var(--dim); text-transform: uppercase; font-weight: 600; }
  .perf-v { font-size: 12px; font-weight: 700; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; }

  .note-tabs { display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 6px; }
  .note-tab-btn {
    padding: 4px 10px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer;
    background: var(--pill-bg); border: 1px solid transparent; color: var(--muted); font-family: inherit;
  }
  .note-tab-btn.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); }
  .mod-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 7px 10px; border-radius: 9px; background: var(--pill-bg); border: 1px solid var(--border-glass);
  }
  .warn-chip {
    font-size: 11px; padding: 2px 9px; border-radius: 999px; cursor: pointer; font-weight: 600;
    background: rgba(239,68,68,0.18); border: 1px solid rgba(248,113,113,0.45); color: var(--red);
  }

  .modal-backdrop {
    position: fixed; inset: 0; background: var(--modal-backdrop); backdrop-filter: blur(12px);
    display: none; place-items: center; z-index: 60; padding: 20px;
  }
  .modal {
    background: var(--modal-bg);
    backdrop-filter: blur(34px) saturate(190%);
    border: 1px solid var(--border-highlight);
    box-shadow: var(--surface-shadow);
    border-radius: 18px;
    padding: 22px; width: 100%; max-width: 480px; max-height: 86vh; overflow-y: auto;
    display: flex; flex-direction: column; gap: 11px; color: var(--text);
  }
  .modal h3 { color: var(--text-strong); letter-spacing: -0.015em; }
  .field-label { font-size: 11px; color: var(--muted); font-weight: 600; margin-bottom: -5px; }
  .input-row { display: flex; gap: 8px; }
  .modal input {
    width: 100%; background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass);
    padding: 9px 12px; border-radius: 10px; font-size: 13px; user-select: text; font-family: inherit;
  }
  .modal input:focus { outline: none; border-color: var(--accent); }
  .chip-grid { display: flex; flex-wrap: wrap; gap: 6px; }
  .col-chip {
    padding: 5px 10px; border-radius: 8px; font-size: 12px; cursor: pointer;
    background: var(--pill-bg); border: 1px solid var(--border-glass); color: var(--muted);
  }
  .col-chip.selected { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
  .scan-item {
    background: var(--glass-card); border: 1px solid var(--border-glass);
    border-radius: 10px; padding: 10px 12px; display: flex; flex-direction: column; gap: 6px;
  }
  .media-preview {
    width: 48px; height: 32px; border-radius: 7px; object-fit: cover;
    border: 1px solid var(--border-glass); background: var(--input-bg); flex-shrink: 0;
  }
  .media-preview.icon-prev { width: 32px; height: 32px; }
  .modal-two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }

  .settings-tabs { display: flex; gap: 6px; flex-wrap: wrap; border-bottom: 1px solid var(--border-glass); padding-bottom: 10px; }
  .settings-tab {
    padding: 6px 11px; border-radius: 9px; font-size: 12px; font-weight: 600; cursor: pointer;
    background: transparent; border: 1px solid transparent; color: var(--muted); font-family: inherit;
  }
  .settings-tab.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); }
  .settings-pane { display: none; flex-direction: column; gap: 12px; }
  .settings-pane.active { display: flex; }
  .setting-row {
    display: flex; justify-content: space-between; align-items: center; gap: 12px;
    padding: 10px 12px; border-radius: 12px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
  }
  .setting-info strong { font-size: 13px; color: var(--text-strong); display: block; }
  .setting-info span { font-size: 11.5px; color: var(--dim); }
  .swatch-row { display: flex; gap: 7px; align-items: center; flex-wrap: wrap; }
  .swatch-btn {
    width: 22px; height: 22px; border-radius: 50%; border: 2px solid var(--border-highlight); cursor: pointer;
  }
</style>
</head>
<body data-theme="indigo">
<div class="ambient-canvas">
  <div id="customBgLayer" class="custom-bg-layer"></div>
  <div id="customBgDim" class="custom-bg-dim"></div>
  <div class="orb orb-1"></div>
  <div class="orb orb-2"></div>
  <div class="orb orb-3"></div>
</div>

<div class="app-shell">
  <!-- LEFT NAVIGATION SIDEBAR -->
  <aside class="sidebar">
    <div>
      <div class="brand">
        <img src="/app-icon.png" alt="ChronoPlay" title="ChronoPlay" style="width:28px; height:28px; border-radius:8px; object-fit:cover; box-shadow:0 4px 12px rgba(0,0,0,0.34); flex-shrink:0;" />
        <span class="brand-title">ChronoPlay</span>
      </div>

      <div class="nav-group" style="margin-bottom:8px;">
        <button class="nav-btn" id="btnNavTimeline" onclick="openTimeline()"><span class="nav-left-inner">&#128337; Gaming Timeline</span></button>
      </div>

      <div class="nav-group">
        <div class="nav-label">
          <span>My Games</span>
          <span style="cursor:pointer; color:var(--accent); font-size:13px;" title="New Category" onclick="promptNewCollection()">+</span>
        </div>
        <div id="collectionNav"></div>
      </div>

      <div class="nav-group" style="margin-top:14px;">
        <div class="nav-label">Quick Launch</div>
        <div id="quickLaunchNav" style="display:flex; flex-direction:column; gap:3px;"></div>
      </div>

      <div class="nav-group" style="margin-top:14px;">
        <div class="nav-label">Theme</div>
        <div class="theme-dots">
          <div class="theme-dot" data-t="iphone" style="background:linear-gradient(135deg,#cbd5e1,#e2e8f0);" title="Dimmed White Glass" onclick="setTheme('iphone')"></div>
          <div class="theme-dot" data-t="dark" style="background:linear-gradient(135deg,#18181b,#3f3f46);" title="Dark Mode Glass" onclick="setTheme('dark')"></div>
          <div class="theme-dot active" data-t="indigo" style="background:linear-gradient(135deg,#6366f1,#a855f7);" title="Midnight Glass" onclick="setTheme('indigo')"></div>
          <div class="theme-dot" data-t="cyberpunk" style="background:linear-gradient(135deg,#ec4899,#06b6d4);" title="Cyberpunk Neon" onclick="setTheme('cyberpunk')"></div>
          <div class="theme-dot" data-t="emerald" style="background:linear-gradient(135deg,#10b981,#0d9488);" title="Emerald Forest" onclick="setTheme('emerald')"></div>
          <div class="theme-dot" data-t="amber" style="background:linear-gradient(135deg,#f59e0b,#e11d48);" title="Solar Amber" onclick="setTheme('amber')"></div>
          <div class="theme-dot" data-t="transparent" style="background:linear-gradient(135deg,rgba(255,255,255,0.58) 0%,rgba(148,163,184,0.14) 52%,rgba(56,189,248,0.48) 100%); box-shadow:inset 0 1px 2px rgba(255,255,255,0.75);" title="Transparent Frosted Glass (May affect performance)" onclick="setTheme('transparent')"></div>
        </div>
      </div>
    </div>

    <div class="sidebar-footer">
      <button class="btn primary" onclick="runAutoScan()">&#128269; Auto-Scan PC</button>
      <div style="display:flex; gap:6px;">
        <button class="btn" style="flex:1;" onclick="openSettings('appearance')">&#9881; Settings</button>
        <button id="btnUndoSide" class="btn ghost-sm" onclick="undoLastAction()" title="Undo last action (Ctrl+Z)" disabled style="opacity:0.45;">&#8630;</button>
      </div>
      <button class="credit-link" title="Open GitHub profile" onclick="askOpenGithub()">Made by KingPlutoRequiem</button>
    </div>
  </aside>

  <!-- CENTER WORKSPACE (LIBRARY OR GAME DETAILS) -->
  <main class="center-pane">
    <div id="libraryView" style="display:flex; flex-direction:column; gap:13px; flex:1; min-height:0;">
      <!-- IMAGE 4 STYLE TOOLBAR -->
      <div class="top-toolbar">
        <div class="toolbar-left">
          <div class="search-pill-wrap">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input id="searchBox" class="search-input" placeholder="Search games, genre, or .exe (Ctrl+F)..." oninput="renderFromCache()" />
          </div>
          <button class="btn ghost-sm" onclick="toggleQuickAdd()" title="Add game inline without opening a separate modal">+ Quick Add</button>
        </div>

        <div class="toolbar-icon-group">
          <button id="btnRandomGame" class="tool-square-btn" title="Pick a Random Game" onclick="pickRandomGame()">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="8.5" cy="15.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.2" fill="currentColor"/></svg>
          </button>
          <button id="btnSelectMode" class="tool-square-btn" title="Multi-Select Mode (Ctrl+A / Ctrl+Click)" onclick="toggleSelectMode()">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
          </button>
          <button id="btnSearchFocus" class="tool-square-btn" title="Search (Ctrl+F)" onclick="document.getElementById('searchBox').focus()">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </button>
          <button id="btnFilterPop" class="tool-square-btn" title="Filter Games" onclick="toggleToolPopover('filterPopover', event)">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>
            <span class="tool-dot"></span>
          </button>
          <button id="btnSortPop" class="tool-square-btn" title="Sort Library" onclick="toggleToolPopover('sortPopover', event)">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h13"/><path d="M3 12h9"/><path d="M3 18h5"/><path d="M18 6v12"/><path d="m15 15 3 3 3-3"/></svg>
          </button>
          <button id="btnViewToggle" class="tool-square-btn" title="Toggle Grid / List View" onclick="toggleViewMode()">
            <svg id="viewToggleIcon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
          </button>
          <button id="btnSettingsTop" class="tool-square-btn" title="Settings" onclick="openSettings('appearance')">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.84 1 1.51 1H21a2 2 0 1 1 0 4h-.09c-.67 0-1.25.4-1.51 1z"/></svg>
          </button>
        </div>

        <!-- FILTER POPOVER -->
        <div id="filterPopover" class="tool-popover" onclick="event.stopPropagation()">
          <div class="pop-title">Status Filter</div>
          <select id="statusFilter" class="select-input" onchange="renderFromCache()">
            <option value="all">All Games</option>
            <option value="installed">Installed (Ready)</option>
            <option value="running">Currently Running</option>
            <option value="favorites">Favorites Only</option>
            <option value="missing">Missing Files</option>
            <option value="unplayed">Unplayed (0m)</option>
          </select>
          <div class="pop-title">Genre Filter</div>
          <select id="genreFilter" class="select-input" onchange="renderFromCache()">
            <option value="all">All Genres</option>
          </select>
          <button class="btn ghost-sm" onclick="clearFilters()">Reset Filters</button>
        </div>

        <!-- SORT POPOVER -->
        <div id="sortPopover" class="tool-popover" style="width:220px;" onclick="event.stopPropagation()">
          <div class="pop-title">Sort Library By</div>
          <button class="pop-option" data-sort="recent" onclick="setSort('recent')">Recently Played</button>
          <button class="pop-option" data-sort="alpha" onclick="setSort('alpha')">Name (A &rarr; Z)</button>
          <button class="pop-option" data-sort="genre" onclick="setSort('genre')">Genre</button>
          <button class="pop-option" data-sort="playtime" onclick="setSort('playtime')">Most Played</button>
          <button class="pop-option" data-sort="sessions" onclick="setSort('sessions')">Most Sessions</button>
        </div>
      </div>

      <!-- INLINE QUICK ADD DRAWER -->
      <div id="quickAddDrawer" class="quick-add-drawer">
        <input id="qaTitle" placeholder="Game Title..." style="flex:1.2; min-width:130px;" />
        <input id="qaPath" placeholder="Executable path (.exe)..." style="flex:1.6; min-width:160px;" />
        <button class="btn ghost-sm" onclick="quickAddBrowse()">Browse...</button>
        <input id="qaArgs" placeholder="Launch args (optional)" style="flex:1; min-width:120px;" />
        <button class="btn primary" style="padding:6px 12px;" onclick="submitQuickAdd()">Add</button>
        <button class="btn ghost-sm" onclick="openModal()" title="Full Add/Edit Form">Full Form</button>
        <button class="btn ghost-sm" onclick="toggleQuickAdd()">&#10005;</button>
      </div>

      <div class="lib-subheader">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <h2 id="libHeaderTitle">All Games</h2>
          <div id="activeFilterChips" class="active-filters-strip"></div>
          <span id="brokenWarnBadge" class="warn-chip" style="display:none;" onclick="filterToBroken()" title="Click to show games with missing executables"></span>
        </div>
        <span id="filteredCount" style="font-size:12px; color:var(--dim);">0 games</span>
      </div>

      <div class="center-scroll">
        <div id="emptyWelcome" class="empty-welcome">
          <img src="/app-icon.png" alt="ChronoPlay" style="width:64px; height:64px; border-radius:16px; object-fit:cover; box-shadow:0 12px 28px rgba(0,0,0,0.34);" />
          <h2 style="font-size:20px; color:var(--text-strong); letter-spacing:-0.02em;">Welcome to ChronoPlay</h2>
          <p style="font-size:13px; color:var(--muted); line-height:1.5;">
            Add your first PC game to start tracking playtime, launching with custom arguments, and backing up your configs.
          </p>
          <div style="display:flex; gap:10px; flex-wrap:wrap; justify-content:center; margin-top:4px;">
            <button class="btn primary" style="padding:9px 18px;" onclick="openModal()">+ Add Your First Game</button>
            <button class="btn" style="padding:9px 16px;" onclick="runAutoScan()">&#128269; Auto-Scan PC</button>
          </div>
          <span style="font-size:11.5px; color:var(--dim); margin-top:4px;">Tip: You can also drag &amp; drop any game <strong>.exe</strong> file directly onto this window.</span>
        </div>
        <div id="gameList" class="game-grid"></div>
        <div id="libraryShelves" style="display:flex; flex-direction:column; gap:18px;"></div>
      </div>

      <div id="bulkBar" class="bulk-bar">
        <span id="bulkCount" style="font-size:12.5px; font-weight:600; color:var(--text-strong);">0 selected</span>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn ghost-sm" onclick="bulkAction('pin')">+ Quick Launch</button>
          <button class="btn ghost-sm" onclick="bulkAddCategory()">+ Category</button>
          <button class="btn ghost-sm" onclick="bulkMoveCategory()">Move Category</button>
          <button class="btn ghost-sm" onclick="bulkEditProps()">Edit Genre/Args</button>
          <button class="btn danger" style="padding:5px 10px; font-size:11.5px;" onclick="bulkRemove()">Remove Selected</button>
          <button class="btn ghost-sm" onclick="clearSelection()">Esc</button>
        </div>
      </div>

      <button class="fab-add" title="Quick Add Game" onclick="toggleQuickAdd()">+</button>
    </div>

    <!-- DEDICATED GAME DETAILS VIEW -->
    <div id="gameDetailsView" class="details-view"></div>

    <!-- DEDICATED GAMING TIMELINE VIEW -->
    <div id="timelineView" class="timeline-page"></div>

    <!-- DEDICATED FULL SETTINGS PAGE -->
    <div id="settingsView" class="settings-page">
      <div class="details-topbar">
        <button class="btn ghost-sm" onclick="closeSettings()">&larr; Back to Library</button>
        <h2 style="font-size:16px; color:var(--text-strong);">ChronoPlay Settings</h2>
        <span style="font-size:11.5px; color:var(--dim);">Changes save automatically</span>
      </div>
      <div class="settings-shell">
        <div class="settings-nav">
          <button class="settings-nav-btn active" data-tab="appearance" onclick="switchSettingsTab('appearance')">Appearance</button>
          <button class="settings-nav-btn" data-tab="library" onclick="switchSettingsTab('library')">Library</button>
          <button class="settings-nav-btn" data-tab="tracking" onclick="switchSettingsTab('tracking')">Tracking</button>
          <button class="settings-nav-btn" data-tab="launching" onclick="switchSettingsTab('launching')">Launching</button>
          <button class="settings-nav-btn" data-tab="general" onclick="switchSettingsTab('general')">General</button>
          <button class="settings-nav-btn" data-tab="data" onclick="switchSettingsTab('data')">Data</button>
          <button class="settings-nav-btn" data-tab="about" onclick="switchSettingsTab('about')">About</button>
        </div>

        <div class="settings-body">
          <!-- APPEARANCE -->
          <div id="stab-appearance" class="settings-pane active">
            <div class="setting-row">
              <div class="setting-info"><strong>Frosted Glass Theme</strong><span>Dimmed white, dark mode, or colored glass</span></div>
              <select id="setThemeSelect" class="select-input" style="width:170px;" onchange="setTheme(this.value)">
                <option value="iphone">Dimmed White Glass</option>
                <option value="dark">Dark Mode Glass</option>
                <option value="indigo">Midnight Glass</option>
                <option value="cyberpunk">Cyberpunk Neon</option>
                <option value="emerald">Emerald Forest</option>
                <option value="amber">Solar Amber</option>
                <option value="transparent">Transparent Frosted Glass (May affect performance)</option>
              </select>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Custom Accent Color</strong><span>Override theme accent across buttons &amp; highlights</span></div>
              <div class="swatch-row">
                <button class="swatch-btn" style="background:#7c6cf6;" onclick="updateSetting('accentColor','#7c6cf6')" title="Violet"></button>
                <button class="swatch-btn" style="background:#007aff;" onclick="updateSetting('accentColor','#007aff')" title="Apple Blue"></button>
                <button class="swatch-btn" style="background:#10b981;" onclick="updateSetting('accentColor','#10b981')" title="Emerald"></button>
                <button class="swatch-btn" style="background:#f43f5e;" onclick="updateSetting('accentColor','#f43f5e')" title="Rose"></button>
                <button class="swatch-btn" style="background:#f59e0b;" onclick="updateSetting('accentColor','#f59e0b')" title="Amber"></button>
                <button class="swatch-btn" style="background:#06b6d4;" onclick="updateSetting('accentColor','#06b6d4')" title="Cyan"></button>
                <input id="setAccentPicker" type="color" style="width:32px; height:26px; padding:0; border:none; background:transparent; cursor:pointer;" onchange="updateSetting('accentColor', this.value)" />
                <button class="btn ghost-sm" onclick="updateSetting('accentColor','')">Reset</button>
              </div>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Custom Background</strong><span>Use any local image, URL, or game banner as backdrop</span></div>
              <div class="input-row">
                <input id="setBgInput" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" placeholder="Image URL or /assets/... (empty = theme orbs)" onchange="updateSetting('customBg', this.value.trim())" />
                <button class="btn ghost-sm" onclick="browseCustomBg()">Browse</button>
                <button class="btn ghost-sm" onclick="updateSetting('customBg','')">Clear</button>
              </div>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; padding-top:4px;">
                <div>
                  <div class="field-label" style="margin-bottom:4px;">Background Blur (<span id="lblBgBlur">18</span>px)</div>
                  <input id="setBgBlur" type="range" min="0" max="36" value="18" oninput="document.getElementById('lblBgBlur').textContent=this.value; previewBgStyle()" onchange="updateSetting('bgBlur', Number(this.value))" />
                </div>
                <div>
                  <div class="field-label" style="margin-bottom:4px;">Background Dimming (<span id="lblBgDim">45</span>%)</div>
                  <input id="setBgDim" type="range" min="10" max="85" value="45" oninput="document.getElementById('lblBgDim').textContent=this.value; previewBgStyle()" onchange="updateSetting('bgDim', Number(this.value)/100)" />
                </div>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Card Size &amp; Style</strong><span>Auto adapts card size to your library count</span></div>
              <div style="display:flex; gap:6px;">
                <select id="setCardSize" class="select-input" style="width:130px;" onchange="updateSetting('cardSize', this.value)">
                  <option value="auto">Auto (Adaptive)</option>
                  <option value="compact">Compact</option>
                  <option value="balanced">Medium</option>
                  <option value="large">Large</option>
                </select>
                <select id="setCardStyle" class="select-input" style="width:125px;" onchange="updateSetting('cardStyle', this.value)">
                  <option value="rounded">Rounded Glass</option>
                  <option value="sharp">Sharp Minimal</option>
                  <option value="neon">Neon Border</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Discovery Shelves Below Grid</strong><span>Show Jump Back In &amp; Rediscover shelves under cards</span></div>
              <button id="setShelvesBtn" class="btn ghost-sm" onclick="toggleBoolSetting('showShelves')">ON</button>
            </div>
          </div>

          <!-- LIBRARY -->
          <div id="stab-library" class="settings-pane">
            <div class="setting-row">
              <div class="setting-info"><strong>Default View &amp; Sort</strong><span>Choose how your library opens</span></div>
              <div style="display:flex; gap:6px;">
                <select id="setViewMode" class="select-input" style="width:110px;" onchange="updateSetting('viewMode', this.value)">
                  <option value="grid">Grid</option>
                  <option value="list">List</option>
                </select>
                <select id="setDefaultSort" class="select-input" style="width:145px;" onchange="updateSetting('defaultSort', this.value); setSort(this.value);">
                  <option value="recent">Recently Played</option>
                  <option value="alpha">Name (A-Z)</option>
                  <option value="genre">Genre</option>
                  <option value="playtime">Most Played</option>
                  <option value="sessions">Most Sessions</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Metadata &amp; Online Notes Fetching</strong><span>Auto-fetch HD banners, covers &amp; online game notes (Steam + PCGamingWiki)</span></div>
              <div style="display:flex; gap:6px;">
                <button id="setAutoMetaBtn" class="btn ghost-sm" onclick="toggleBoolSetting('autoFetchMeta')">ON</button>
                <button class="btn primary" style="padding:5px 10px; font-size:11.5px;" onclick="fetchMissingMetadata()">Fetch Missing</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Offline Mode (Offline-First)</strong><span>Work completely offline without making Steam or PCGamingWiki requests</span></div>
              <button id="setOfflineBtn" class="btn ghost-sm" onclick="toggleBoolSetting('offlineMode')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Duplicate &amp; Broken Shortcut Check</strong><span>Merge duplicate library entries or jump to missing .exe files</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn ghost-sm" onclick="findDuplicatesModal()">Find Duplicates</button>
                <button id="setBrokenBtn" class="btn ghost-sm" onclick="filterToBroken(); closeSettings();">Check Missing (0)</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Game Scanning Folders</strong><span>Auto-scan Steam, Epic, GOG, Xbox &amp; custom folders</span></div>
              <button class="btn primary" style="padding:6px 12px; font-size:12px;" onclick="runAutoScan()">Scan PC Now</button>
            </div>
            <div id="settingsScanFolders" style="display:flex; flex-direction:column; gap:6px;"></div>
            <div><button class="btn ghost-sm" onclick="addCustomScanFolder()">+ Add Custom Game Folder</button></div>
          </div>

          <!-- TRACKING -->
          <div id="stab-tracking" class="settings-pane">
            <div class="setting-row">
              <div class="setting-info"><strong>Playtime Tracking</strong><span>Automatically detect &amp; time running games</span></div>
              <button id="setTrackingBtn" class="btn ghost-sm" onclick="toggleBoolSetting('trackingEnabled')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Alt-Tab Auto-Pause</strong><span>Pause timer when the game window loses focus</span></div>
              <button id="setBlurBtn" class="btn ghost-sm" onclick="toggleBlur()">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Minimum Session Duration</strong><span>Ignore brief launches shorter than threshold</span></div>
              <select id="setMinSession" class="select-input" style="width:120px;" onchange="updateSetting('minSessionSeconds', Number(this.value))">
                <option value="5">5 seconds</option>
                <option value="15">15 seconds</option>
                <option value="30">30 seconds</option>
                <option value="60">60 seconds</option>
              </select>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Live Performance Dashboard (CPU / GPU / RAM)</strong><span>Show real-time hardware usage widget in the right panel</span></div>
              <button id="setPerfDashBtn" class="btn ghost-sm" onclick="toggleBoolSetting('showPerfMonitor')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Clear Session History</strong><span>Reset recorded playtime &amp; session logs without deleting games</span></div>
              <button class="btn danger" style="padding:6px 12px; font-size:12px;" onclick="askClearSessions()">Clear History</button>
            </div>
          </div>

          <!-- LAUNCHING -->
          <div id="stab-launching" class="settings-pane">
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Default Launch Arguments</strong><span>Global arguments prepended to every game launch</span></div>
              <input id="setDefaultArgs" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" placeholder="e.g., -novid" onchange="updateSetting('defaultLaunchArgs', this.value.trim())" />
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Quick Launch Shortcuts (Alt+1 to Alt+9)</strong><span>Launch pinned Quick Launch games with keyboard shortcuts</span></div>
              <button id="setShortcutsBtn" class="btn ghost-sm" onclick="toggleBoolSetting('quickShortcuts')">ON</button>
            </div>
            <div class="field-label" style="margin-top:2px;">Executable Management</div>
            <div id="settingsExeList" style="display:flex; flex-direction:column; gap:6px;"></div>
          </div>

          <!-- GENERAL -->
          <div id="stab-general" class="settings-pane">
            <div class="setting-row">
              <div class="setting-info"><strong>Launch on Windows Startup</strong><span>Start ChronoPlay automatically when you sign in to Windows</span></div>
              <button id="setStartupBtn" class="btn ghost-sm" onclick="toggleBoolSetting('runOnStartup')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Minimize to System Tray</strong><span>Hide to Windows tray instead of exiting when closing window</span></div>
              <button id="setTrayBtn" class="btn ghost-sm" onclick="toggleBoolSetting('minimizeToTray')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Auto-Optimize While Gaming (Low GPU)</strong><span>Pause background animations, blur &amp; UI redraws while playing to protect FPS</span></div>
              <button id="setPerfModeBtn" class="btn ghost-sm" onclick="toggleBoolSetting('performanceMode')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Auto-Hide Window When Game Launches</strong><span>Automatically minimize or hide ChronoPlay to tray when a game starts</span></div>
              <button id="setAutoMinBtn" class="btn ghost-sm" onclick="toggleBoolSetting('autoMinimizeOnLaunch')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Confirm Before Removing Game</strong><span>Ask confirmation before removing a game or resetting data</span></div>
              <button id="setConfirmRemoveBtn" class="btn ghost-sm" onclick="toggleBoolSetting('confirmRemove')">ON</button>
            </div>
          </div>

          <!-- DATA -->
          <div id="stab-data" class="settings-pane">
            <div class="setting-row">
              <div class="setting-info"><strong>Share Stats Card (HTML)</strong><span>Export a standalone frosted-glass HTML stats page to share with friends</span></div>
              <button class="btn primary" onclick="exportData('html')">Export HTML</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Backup Library (JSON)</strong><span>Export games, sessions, Quick Launch, notes, achievements &amp; settings</span></div>
              <button class="btn" onclick="exportData('json')">Backup JSON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Export Sessions (CSV)</strong><span>Export session history as a CSV spreadsheet</span></div>
              <button class="btn" onclick="exportData('csv')">Export CSV</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Restore / Import Backup</strong><span>Merge games from JSON or replace current library</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn" onclick="importLibrary('merge')">Merge</button>
                <button class="btn danger" onclick="importLibrary('replace')">Replace</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Reset All Library Data</strong><span>Remove all games, sessions &amp; Quick Launch pins</span></div>
              <button class="btn danger" onclick="askResetAll()">Reset Data</button>
            </div>
          </div>

          <!-- ABOUT -->
          <div id="stab-about" class="settings-pane">
            <div class="setting-row" style="flex-direction:column; align-items:flex-start; gap:8px;">
              <strong style="font-size:15px;">ChronoPlay PC — v2.6.0</strong>
              <span style="font-size:12.5px; color:var(--muted);">Portable frosted-glass PC game launcher with automatic playtime tracking, Quick Launch pinning, Config Vault backups, personal achievements, and game notes.</span>
              <div style="font-size:12px; color:var(--dim);">Update status: Running latest local build (v2.6.0)</div>
              <button class="btn ghost-sm" onclick="askOpenGithub()">Made by KingPlutoRequiem &rarr; GitHub</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>

  <!-- RIGHT TRACKER & ACTIVITY SIDEBAR (PERMANENTLY VISIBLE) -->
  <aside class="right-panel">
    <section id="nowCard" class="now-card">
      <div id="heroBg" class="now-bg"></div>
      <div class="now-content">
        <div id="statusPill" class="status-pill"><span class="dot"></span><span id="statusText">LAUNCHER READY</span></div>
        <div class="now-row">
          <div id="heroCoverWrap"><div class="now-cover">CP</div></div>
          <div style="min-width:0; flex:1;">
            <div id="activeTitle" class="now-title">Ready to Play</div>
            <div id="activeSub" class="now-sub">Select a game to launch</div>
          </div>
        </div>
        <div class="timer-row">
          <div class="timer" id="liveTimer">00:00:00</div>
          <div id="heroQuickPlay"></div>
        </div>
      </div>
    </section>

    <div class="panel-section-head">
      <span>Statistics</span>
      <button class="btn ghost-sm" style="padding:2px 8px; font-size:10px; text-transform:none; letter-spacing:0;" onclick="exportData('html')" title="Export shareable HTML stats card for friends">Share HTML</button>
    </div>
    <section class="stats-trio">
      <div class="kpi-mini">
        <div class="kpi-label">Total</div>
        <div class="kpi-val" id="kpiTotal">0.0h</div>
      </div>
      <div class="kpi-mini">
        <div class="kpi-label">Owned</div>
        <div class="kpi-val" id="kpiGames">0</div>
      </div>
      <div class="kpi-mini">
        <div class="kpi-label">Today</div>
        <div class="kpi-val" id="kpiToday" style="color:var(--green);">0 (0m)</div>
      </div>
    </section>

    <div id="perfCard" class="perf-widget">
      <div class="panel-section-head"><span>Live Hardware</span><span id="perfGpuName" style="font-size:9.5px; color:var(--dim); max-width:130px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"></span></div>
      <div class="perf-grid">
        <div class="perf-cell"><div class="perf-k">CPU</div><div class="perf-v" id="perfCpu">0%</div></div>
        <div class="perf-cell"><div class="perf-k">GPU</div><div class="perf-v" id="perfGpu">—</div></div>
        <div class="perf-cell"><div class="perf-k">RAM</div><div class="perf-v" id="perfRam">0%</div></div>
      </div>
    </div>

    <div class="panel-section-head"><span>Most Played</span></div>
    <div id="mostPlayedCard" class="most-played-card" onclick="openMostPlayedDetails()">
      <div class="mp-cover">CP</div>
      <div style="min-width:0; flex:1;">
        <div id="kpiTop" style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">—</div>
        <div id="kpiTopSub" style="font-size:11px; color:var(--dim);">No playtime yet</div>
      </div>
    </div>

    <div class="panel-section-head">
      <span>Weekly Activity</span>
      <span id="sessionCount">0 logs</span>
    </div>
    <div id="weekChart" class="chart-box"></div>

    <div class="panel-section-head"><span>Recent Activity</span></div>
    <div id="sessionList" class="scroll-area"></div>
  </aside>
</div>

<div id="toast" class="toast"><span id="toastMsg"></span><button id="toastUndoBtn" class="toast-undo" style="display:none;" onclick="undoLastAction()">Undo</button></div>

<!-- RIGHT-CLICK GAME CONTEXT MENU -->
<div id="gameContextMenu" class="ctx-menu" onclick="event.stopPropagation()"></div>

<!-- DRAG & DROP .EXE OVERLAY -->
<div id="dropOverlay" class="drop-overlay">
  <div class="drop-box">
    <div style="font-size:28px; margin-bottom:6px;">&#128229;</div>
    <strong style="font-size:16px;">Drop .EXE to Add Game</strong>
    <div style="font-size:12px; color:var(--muted); margin-top:4px;">Release executable files to add them straight to ChronoPlay</div>
  </div>
</div>

<!-- ADD / EDIT GAME MODAL -->
<div id="modalBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:540px;">
    <h3 id="modalHeading" style="font-size:16px;">Add Game to Launcher</h3>
    <div id="modalMissingWarn" style="display:none; font-size:12px; color:#fecaca; background:rgba(239,68,68,0.16); border:1px solid rgba(248,113,113,0.4); border-radius:9px; padding:8px 10px;">
      Executable file was not found at the saved path. Click <strong>Browse...</strong> to locate the missing .exe.
    </div>

    <div class="field-label">Executable Path (for Launcher)</div>
    <div class="input-row">
      <input id="inpPath" placeholder="C:\Games\Game\game.exe (or steam://rungameid/...)" />
      <button class="btn" onclick="browseExe()" style="flex-shrink:0;">Browse...</button>
    </div>

    <div class="field-label">Custom Launch Arguments (optional)</div>
    <input id="inpArgs" placeholder="e.g., -dx11 -novid --fullscreen" />

    <div class="modal-two-col">
      <div>
        <div class="field-label" style="margin-bottom:5px;">Game Title</div>
        <input id="inpTitle" placeholder="e.g., Red Dead Redemption 2" />
      </div>
      <div>
        <div class="field-label" style="margin-bottom:5px;">Process Name (.exe)</div>
        <input id="inpExe" placeholder="e.g., rdr2.exe" />
      </div>
    </div>

    <div class="field-label">Genre</div>
    <input id="inpGenre" list="genreList" placeholder="e.g., Action, RPG, Shooter" />
    <datalist id="genreList">
      <option value="Action"></option>
      <option value="Adventure"></option>
      <option value="RPG"></option>
      <option value="Shooter"></option>
      <option value="Strategy"></option>
      <option value="Simulation"></option>
      <option value="Indie"></option>
      <option value="Racing"></option>
      <option value="Sports"></option>
      <option value="Puzzle"></option>
    </datalist>

    <div class="field-label">Cover Art URL or Local Image</div>
    <div class="input-row" style="align-items:center;">
      <img id="coverPreview" class="media-preview" style="display:none;" />
      <input id="inpLogo" placeholder="https://... or browse local image" oninput="updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('cover')" style="flex-shrink:0;">Browse</button>
      <button class="btn ghost-sm" onclick="autoFetchCover()" style="flex-shrink:0;" title="Fetch cover, hero banner, icon & genre from Steam">Fetch</button>
    </div>

    <div class="field-label">Details Hero Banner URL (wide artwork)</div>
    <div class="input-row" style="align-items:center;">
      <img id="bannerPreview" class="media-preview" style="display:none;" />
      <input id="inpBanner" placeholder="Optional wide hero banner (library_hero / screenshot)" oninput="updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('banner')" style="flex-shrink:0;">Browse</button>
    </div>

    <div class="field-label">Game Icon / Poster URL or Local Image</div>
    <div class="input-row" style="align-items:center;">
      <img id="iconPreview" class="media-preview icon-prev" style="display:none;" />
      <input id="inpIcon" placeholder="Optional icon or poster (.png, .ico, URL)" oninput="updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('icon')" style="flex-shrink:0;">Browse</button>
    </div>

    <div class="field-label">Categories / Collections</div>
    <div id="modalCollections" class="chip-grid"></div>
    <div class="input-row">
      <input id="inpNewCat" placeholder="Create new category (e.g., Soulslike, Co-Op)..." onkeydown="if(event.key==='Enter'){event.preventDefault();addInlineCategory();}" />
      <button class="btn ghost-sm" onclick="addInlineCategory()" style="flex-shrink:0;">+ Add</button>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:6px;">
      <button id="modalDeleteBtn" class="btn danger" style="display:none;" onclick="deleteFromEditModal()">Delete Game</button>
      <div style="display:flex; gap:8px; margin-left:auto;">
        <button class="btn" onclick="closeModal()">Cancel</button>
        <button class="btn primary" onclick="saveNewGame()">Save Game</button>
      </div>
    </div>
  </div>
</div>

<!-- AUTO-SCAN RESULTS & MANUAL FALLBACK MODAL -->
<div id="scanBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 style="font-size:16px;">PC Game Scanner</h3>
      <button class="btn ghost-sm" onclick="runAutoScan()">&#128269; Re-Scan Now</button>
    </div>
    <p id="scanSummary" style="font-size:12.5px; color:var(--muted);"></p>
    <div class="field-label">Custom Game Folders (in addition to Steam, Epic, GOG, Xbox)</div>
    <div id="scanFoldersList" style="display:flex; flex-direction:column; gap:5px;"></div>
    <div>
      <button class="btn ghost-sm" onclick="addCustomScanFolder()">+ Add Custom Game Folder</button>
    </div>
    <div class="field-label">Folders Needing Executable Selection</div>
    <div id="scanManualList" style="display:flex; flex-direction:column; gap:10px;"></div>
    <div style="display:flex; justify-content:flex-end; margin-top:6px;">
      <button class="btn primary" onclick="document.getElementById('scanBackdrop').style.display='none'">Done</button>
    </div>
  </div>
</div>

<!-- SAVE & CONFIG BACKUP MANAGER MODAL -->
<div id="vaultBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <h3 id="vaultTitle" style="font-size:16px;">Save &amp; Config Backup Manager</h3>
    <p style="font-size:12px; color:var(--muted);">Link game save folders, graphics .ini/.cfg presets, or controller profiles to maintain timestamped backup history inside ChronoPlay.</p>
    <div id="vaultLastBackup" style="font-size:11.5px; color:var(--green);"></div>

    <div class="field-label">Linked Save Folders &amp; Config Files</div>
    <div id="vaultPathList" style="display:flex; flex-direction:column; gap:6px;"></div>

    <div style="display:flex; gap:8px;">
      <button class="btn" style="flex:1;" onclick="addVaultTarget('file')">+ Link File</button>
      <button class="btn" style="flex:1;" onclick="addVaultTarget('folder')">+ Link Save Folder</button>
    </div>

    <div class="field-label" style="margin-top:4px;">Create New Backup Snapshot</div>
    <div class="input-row">
      <input id="vaultBackupLabel" placeholder="Optional label (e.g., Before Final Boss, Clean Mod Setup)..." />
      <button class="btn primary" style="flex-shrink:0;" onclick="runVaultAction('backup')">&#8679; Backup Now</button>
    </div>

    <div class="field-label" style="margin-top:4px;">Backup History</div>
    <div id="vaultHistoryList" style="display:flex; flex-direction:column; gap:6px; max-height:190px; overflow-y:auto;"></div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:4px;">
      <button class="btn ghost-sm" onclick="runVaultAction('restore')">Restore Latest</button>
      <button class="btn ghost-sm" onclick="document.getElementById('vaultBackdrop').style.display='none'">Close</button>
    </div>
  </div>
</div>

<!-- DUPLICATE GAMES MODAL -->
<div id="dupBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <h3 style="font-size:16px;">Duplicate Game Detection</h3>
    <p style="font-size:12.5px; color:var(--muted);">Merge duplicate entries into one game while keeping combined playtime, sessions, mods, and notes.</p>
    <div id="dupList" style="display:flex; flex-direction:column; gap:10px; max-height:360px; overflow-y:auto;"></div>
    <div style="display:flex; justify-content:flex-end; margin-top:6px;">
      <button class="btn primary" onclick="document.getElementById('dupBackdrop').style.display='none'">Done</button>
    </div>
  </div>
</div>

<!-- REUSABLE CONFIRMATION MODAL -->
<div id="deleteBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:420px;">
    <h3 id="confirmModalTitle" style="font-size:16px; color:var(--red);">Remove Game</h3>
    <p id="deleteConfirmText" style="font-size:13px; color:var(--muted); line-height:1.45;"></p>
    <p id="confirmSubText" style="font-size:11.5px; color:var(--dim);">Your actual game installation files on disk will not be affected.</p>
    <div style="display:flex; gap:8px; justify-content:flex-end; margin-top:6px;">
      <button class="btn" onclick="closeDeleteModal()">Cancel</button>
      <button id="confirmDeleteBtn" class="btn danger" onclick="runConfirmAction()">Remove</button>
    </div>
  </div>
</div>

<!-- OPEN EXTERNAL GITHUB LINK MODAL -->
<div id="linkBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:420px;">
    <h3 style="font-size:16px;">Open Browser</h3>
    <p style="font-size:13px; color:var(--muted); line-height:1.45;">
      Open <strong>https://github.com/KingPlutoRequiem</strong> in your default web browser?
    </p>
    <div style="display:flex; gap:8px; justify-content:flex-end; margin-top:6px;">
      <button class="btn" onclick="closeLinkModal()">Cancel</button>
      <button class="btn primary" onclick="confirmOpenGithub()">Open Browser</button>
    </div>
  </div>
</div>

<script>
let appState = { data: { games: [], sessions: [], collections: [], quickLaunch: [], theme: 'indigo', settings: {} }, live: {} };
let selectedCollection = 'ALL';
let currentSort = 'recent';
let defaultSortApplied = false;
let selectedGameId = null;
let modalSelectedCols = [];
let activeVaultGameId = null;
let editingGameId = null;
let pendingConfirmAction = null;
let currentMostPlayedId = null;
let selectedIds = new Set();
let lastFilteredIds = [];
let cardClickTimer = null;
let ctxTargetGameId = null;
let draggedQlId = null;
let selectModeActive = false;
let activeNoteTab = 'general';
let timelineRange = '7d';
let toastTimer = null;

function showToast(msg, canUndo = false) {
  const t = document.getElementById('toast');
  const m = document.getElementById('toastMsg');
  const u = document.getElementById('toastUndoBtn');
  m.textContent = msg;
  const showUndo = Boolean(canUndo && appState.undoAvailable);
  u.style.display = showUndo ? 'inline-flex' : 'none';
  t.classList.toggle('has-undo', showUndo);
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), showUndo ? 5200 : 3400);
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function fmtHMS(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = String(Math.floor(sec / 3600)).padStart(2, '0');
  const m = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${h}:${m}:${s}`;
}
function fmtHours(sec) {
  return ((sec || 0) / 3600).toFixed(1) + 'h';
}
function fmtHumanDur(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m`;
  return `${sec}s`;
}
function fmtLastPlayed(ts, isRunning) {
  if (isRunning) return 'Playing now';
  if (!ts) return 'Unplayed';
  const d = new Date(ts);
  if (isNaN(d.getTime())) return 'Unplayed';
  const now = new Date();
  if (d.toDateString() === now.toDateString()) return 'Today';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

function getSettings() {
  return Object.assign({
    accentColor: '',
    customBg: '',
    bgBlur: 18,
    bgDim: 0.45,
    cardStyle: 'rounded',
    cardSize: 'auto',
    showShelves: true,
    quickShortcuts: true,
    confirmRemove: true,
    viewMode: 'grid',
    autoFetchMeta: true,
    defaultSort: 'recent',
    trackingEnabled: true,
    minSessionSeconds: 5,
    defaultLaunchArgs: '',
    runOnStartup: false,
    minimizeToTray: false,
    performanceMode: true,
    autoMinimizeOnLaunch: false,
    offlineMode: false,
    showPerfMonitor: false
  }, (appState.data && appState.data.settings) || {});
}

function applyThemeUI(themeName) {
  const s = getSettings();
  const activeTheme = themeName || 'indigo';
  document.documentElement.style.background = activeTheme === 'transparent' ? 'transparent' : '';
  document.body.setAttribute('data-theme', activeTheme);
  document.body.setAttribute('data-card-style', s.cardStyle || 'rounded');
  document.body.setAttribute('data-card-size', s.cardSize || 'auto');

  if (s.accentColor) {
    document.body.style.setProperty('--accent', s.accentColor);
    document.body.style.setProperty('--accent-2', s.accentColor);
  } else {
    document.body.style.removeProperty('--accent');
    document.body.style.removeProperty('--accent-2');
  }

  const bgLayer = document.getElementById('customBgLayer');
  const bgDim = document.getElementById('customBgDim');
  if (s.customBg) {
    bgLayer.style.backgroundImage = `url('${s.customBg}')`;
    bgLayer.style.opacity = '1';
    bgLayer.style.filter = `blur(${s.bgBlur ?? 18}px)`;
    bgDim.style.opacity = String(s.bgDim ?? 0.45);
  } else {
    bgLayer.style.backgroundImage = 'none';
    bgLayer.style.opacity = '0';
    bgDim.style.opacity = '0';
  }

  document.querySelectorAll('.theme-dot').forEach(el => {
    el.classList.toggle('active', el.dataset.t === (themeName || 'indigo'));
  });
}

function previewBgStyle() {
  const blur = document.getElementById('setBgBlur').value;
  const dim = Number(document.getElementById('setBgDim').value) / 100;
  document.getElementById('customBgLayer').style.filter = `blur(${blur}px)`;
  document.getElementById('customBgDim').style.opacity = String(dim);
}

async function applySelectedTheme(themeName) {
  const prevTheme = appState.data.theme || 'indigo';
  appState.data.theme = themeName;
  applyThemeUI(themeName);
  const sel = document.getElementById('setThemeSelect');
  if (sel) sel.value = themeName;
  const res = await fetch('/api/set-theme', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ theme: themeName })
  });
  const out = await res.json().catch(() => ({}));
  if ((prevTheme === 'transparent' || themeName === 'transparent') && prevTheme !== themeName && out.needsRelaunch) {
    showToast('Restarting window to apply transparency mode...');
    setTimeout(() => { fetch('/api/relaunch', { method: 'POST' }); }, 350);
  }
}

async function setTheme(themeName) {
  if (themeName === 'transparent' && appState.data.theme !== 'transparent') {
    const sel = document.getElementById('setThemeSelect');
    if (sel) sel.value = appState.data.theme || 'indigo';
    openConfirmModal(
      'Performance Warning',
      'Transparent Frosted Glass uses real-time desktop acrylic & translucent window compositing, which may reduce gaming FPS. ChronoPlay will restart briefly to enable window transparency.',
      'Switching back to Dark Mode or Dimmed White restores zero-overhead opaque rendering.',
      'Enable & Restart',
      async () => {
        await applySelectedTheme('transparent');
      },
      'warn'
    );
    return;
  }
  await applySelectedTheme(themeName);
}

async function updateSetting(key, val) {
  appState.data.settings = Object.assign(getSettings(), { [key]: val });
  applyThemeUI(appState.data.theme);
  renderFromCache();
  if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
  const res = await fetch('/api/save-settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ settings: { [key]: val } })
  });
  try {
    const out = await res.json();
    if (out.warning) showToast(out.warning);
  } catch (e) {}
}

function toggleBoolSetting(key) {
  const cur = getSettings()[key];
  updateSetting(key, !cur);
}

let lastStateSig = '';

function updatePerfWidgetUI() {
  const card = document.getElementById('perfCard');
  const s = getSettings();
  const p = appState.perf;
  if (!card || !s.showPerfMonitor || !p) {
    if (card) card.classList.remove('open');
    return;
  }
  card.classList.add('open');
  document.getElementById('perfCpu').textContent = `${Math.round(p.cpu || 0)}%`;
  document.getElementById('perfRam').textContent = `${Math.round(p.ramPct || 0)}%`;
  document.getElementById('perfRam').title = `${p.ramUsedGb} / ${p.ramTotalGb} GB`;
  const gpuEl = document.getElementById('perfGpu');
  gpuEl.textContent = p.gpuUtil !== null && p.gpuUtil !== undefined ? `${p.gpuUtil}%` : 'N/A';
  gpuEl.title = (p.vramUsedMb !== null && p.vramTotalMb) ? `VRAM: ${p.vramUsedMb} / ${p.vramTotalMb} MB` : 'GPU utilization';
  document.getElementById('perfGpuName').textContent = p.gpuName ? p.gpuName.replace('NVIDIA GeForce ', '') : '';
}

function updateUndoUI() {
  const btn = document.getElementById('btnUndoSide');
  if (!btn) return;
  const avail = Boolean(appState.undoAvailable);
  btn.disabled = !avail;
  btn.style.opacity = avail ? '1' : '0.42';
  btn.title = avail ? `Undo: ${appState.undoLabel} (Ctrl+Z)` : 'Nothing to undo (Ctrl+Z)';
}

async function refresh(force = false) {
  if (!force && document.hidden) return;
  try {
    const res = await fetch('/api/state');
    appState = await res.json();
    const s = getSettings();
    const live = appState.live || {};
    const activeId = live.activeGame ? live.activeGame.id : '';
    const gamingSaver = Boolean(s.performanceMode !== false && live.activeGame && !live.isPaused);
    document.body.classList.toggle('perf-saver', gamingSaver);

    updatePerfWidgetUI();
    updateUndoUI();

    if (!defaultSortApplied && appState.data && appState.data.settings && appState.data.settings.defaultSort) {
      currentSort = appState.data.settings.defaultSort;
      defaultSortApplied = true;
    }

    const sig = `${appState.rev || 0}|${activeId}|${live.isPaused ? 1 : 0}|${live.pauseOnBlur ? 1 : 0}`;
    if (!force && sig === lastStateSig) {
      // Lightweight live timer tick only: zero DOM rebuilds
      if (live.activeGame) {
        const tm = document.getElementById('liveTimer');
        if (tm) tm.textContent = fmtHMS(live.currentSessionSeconds);
        if (selectedGameId) updateDetailsLiveParts();
      }
      return;
    }
    lastStateSig = sig;
    applyThemeUI(appState.data.theme);
    renderFromCache();
    if (selectedGameId) updateDetailsLiveParts();
    if (document.getElementById('scanBackdrop').style.display === 'grid') renderScanFolders();
    if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
    if (document.getElementById('timelineView').classList.contains('open')) renderTimelineView();
  } catch (e) {}
}

function toggleToolPopover(id, evt) {
  if (evt) evt.stopPropagation();
  const target = document.getElementById(id);
  const wasOpen = target.classList.contains('open');
  closePopovers();
  if (!wasOpen) target.classList.add('open');
}
function closePopovers() {
  document.querySelectorAll('.tool-popover').forEach(p => p.classList.remove('open'));
  if (typeof closeGameMenu === 'function') closeGameMenu();
}
document.addEventListener('click', closePopovers);

function setSort(mode) {
  currentSort = mode;
  closePopovers();
  renderFromCache();
}
function clearFilters() {
  document.getElementById('statusFilter').value = 'all';
  document.getElementById('genreFilter').value = 'all';
  document.getElementById('searchBox').value = '';
  closePopovers();
  renderFromCache();
}
function toggleViewMode() {
  const cur = getSettings().viewMode || 'grid';
  updateSetting('viewMode', cur === 'grid' ? 'list' : 'grid');
}

function renderFromCache() {
  const { data, live } = appState;
  const s = getSettings();
  const sessions = data.sessions || [];
  const sessionCounts = {};
  const latestSessionTs = {};
  sessions.forEach(sess => {
    sessionCounts[sess.gameId] = (sessionCounts[sess.gameId] || 0) + 1;
    const t = new Date(sess.endTime || sess.startTime).getTime() || 0;
    if (t > (latestSessionTs[sess.gameId] || 0)) latestSessionTs[sess.gameId] = t;
  });

  const allGames = (data.games || []).map(g => {
    const isRunning = live.activeGame && live.activeGame.id === g.id;
    const extra = isRunning ? live.currentSessionSeconds : 0;
    const storedTs = g.lastPlayed ? (new Date(g.lastPlayed).getTime() || 0) : 0;
    const lastTs = isRunning ? Date.now() : Math.max(latestSessionTs[g.id] || 0, storedTs);
    return {
      ...g,
      isRunning,
      liveTotal: (g.totalSeconds || 0) + extra,
      sessCount: sessionCounts[g.id] || 0,
      lastPlayedTs: lastTs,
      lastPlayedIso: lastTs ? new Date(lastTs).toISOString() : '',
    };
  });

  // Populate dynamic genre filter dropdown
  const genreSel = document.getElementById('genreFilter');
  const prevGenre = genreSel.value || 'all';
  const genresSet = new Set();
  allGames.forEach(g => {
    (g.genre || '').split(',').map(x => x.trim()).filter(Boolean).forEach(x => genresSet.add(x));
  });
  const sortedGenres = [...genresSet].sort((a, b) => a.localeCompare(b));
  genreSel.innerHTML = `<option value="all">All Genres</option>` + sortedGenres.map(gn => `<option value="${esc(gn)}">${esc(gn)}</option>`).join('');
  if (sortedGenres.includes(prevGenre)) genreSel.value = prevGenre;

  // Sidebar Collections
  const cols = data.collections || [];
  const installedCount = allGames.filter(g => g.launchPath && !g.exeMissing).length;
  const navHtml = [
    `<button class="nav-btn ${selectedCollection === 'ALL' ? 'active' : ''}" onclick="selectCollection('ALL')"><span class="nav-left-inner">All Games</span><span class="badge-count">${allGames.length}</span></button>`,
    `<button class="nav-btn ${selectedCollection === 'INSTALLED' ? 'active' : ''}" onclick="selectCollection('INSTALLED')"><span class="nav-left-inner">Installed</span><span class="badge-count">${installedCount}</span></button>`,
    ...cols.map(c => {
      const cnt = allGames.filter(g => (g.collections || []).includes(c)).length;
      const enc = encodeURIComponent(c);
      return `<button class="nav-btn ${selectedCollection === c ? 'active' : ''}" onclick="selectCollection(decodeURIComponent('${enc}'))"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(c)}</span><span class="nav-right"><span class="nav-del" title="Remove category" onclick="deleteCollection(decodeURIComponent('${enc}'), event)">&#10005;</span><span class="badge-count">${cnt}</span></span></button>`;
    })
  ].join('');
  document.getElementById('collectionNav').innerHTML = navHtml;
  document.getElementById('libHeaderTitle').textContent =
    selectedCollection === 'ALL' ? 'All Games' :
    (selectedCollection === 'INSTALLED' ? 'Installed Games' : selectedCollection);

  // Sidebar Quick Launch (Dedicated pinned list with reorder, unpin, hover Play & Alt+1..9)
  const qlOrder = data.quickLaunch || [];
  const allById = {};
  allGames.forEach(x => { allById[x.id] = x; });
  const qlGames = qlOrder.map(id => allById[id]).filter(Boolean);
  document.getElementById('quickLaunchNav').innerHTML = qlGames.length ? qlGames.map((fg, idx) => {
    const thumbImg = fg.iconUrl || fg.logoUrl;
    const iconHtml = thumbImg
      ? `<img src="${esc(thumbImg)}" style="width:18px;height:18px;border-radius:5px;object-fit:cover;flex-shrink:0;" />`
      : `<span style="width:18px;height:18px;border-radius:5px;background:var(--pill-bg);display:grid;place-items:center;font-size:9px;font-weight:700;color:var(--accent);flex-shrink:0;">${esc(fg.title.slice(0,2).toUpperCase())}</span>`;
    const kbd = (s.quickShortcuts && idx < 9) ? `<span class="ql-kbd badge-count" style="font-size:9.5px;">Alt+${idx+1}</span>` : '';
    return `
      <div class="ql-item" draggable="true" data-ql-id="${fg.id}"
           ondragstart="qlDragStart(event, '${fg.id}')"
           ondragover="qlDragOver(event)"
           ondrop="qlDrop(event, '${fg.id}')"
           ondragend="qlDragEnd(event)"
           onclick="openGameDetails('${fg.id}')"
           title="Click for Details &bull; Hover to Play or Reorder">
        <span style="display:flex;align-items:center;gap:7px;min-width:0;flex:1;">
          ${iconHtml}
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px;font-weight:500;">${esc(fg.title)}</span>
        </span>
        ${kbd}
        <span class="ql-actions" onclick="event.stopPropagation()">
          ${fg.launchPath && !fg.exeMissing ? `<button class="ql-btn" title="Play" onclick="launchGame('${fg.id}')">&#9654;</button>` : ''}
          ${idx > 0 ? `<button class="ql-btn" title="Move Up" onclick="reorderQuickLaunch('${fg.id}', -1)">&#8593;</button>` : ''}
          ${idx < qlGames.length - 1 ? `<button class="ql-btn" title="Move Down" onclick="reorderQuickLaunch('${fg.id}', 1)">&#8595;</button>` : ''}
          <button class="ql-btn del" title="Remove from Quick Launch" onclick="pinQuickLaunch('${fg.id}', 'remove')">&#10005;</button>
        </span>
      </div>`;
  }).join('') : '<span style="font-size:11px;color:var(--dim);padding:2px 8px;">Right-click a game &rarr; Add to Quick Launch</span>';

  // RIGHT PANEL: 1) Currently Playing (visually prominent)
  const nowCard = document.getElementById('nowCard');
  const pill = document.getElementById('statusPill');
  const sText = document.getElementById('statusText');
  const aTitle = document.getElementById('activeTitle');
  const aSub = document.getElementById('activeSub');
  const timer = document.getElementById('liveTimer');
  const heroBg = document.getElementById('heroBg');
  const coverWrap = document.getElementById('heroCoverWrap');
  const quickPlay = document.getElementById('heroQuickPlay');

  if (live.activeGame) {
    nowCard.className = 'now-card ' + (live.isPaused ? 'is-paused' : 'is-live');
    pill.className = 'status-pill ' + (live.isPaused ? 'paused' : 'active');
    sText.textContent = live.isPaused ? 'AUTO-PAUSED (ALT-TABBED)' : 'CURRENTLY PLAYING';
    aTitle.textContent = live.activeGame.title;
    aSub.textContent = `Active process: ${live.activeExe}`;
    timer.textContent = fmtHMS(live.currentSessionSeconds);
    quickPlay.innerHTML = `<button class="btn ghost-sm" onclick="openGameDetails('${live.activeGame.id}')">Details</button>`;
    const heroImg = live.activeGame.logoUrl || live.activeGame.iconUrl;
    heroBg.style.backgroundImage = heroImg ? `url('${heroImg}')` : 'none';
    coverWrap.innerHTML = heroImg
      ? `<img class="now-cover" src="${esc(heroImg)}" />`
      : `<div class="now-cover">${esc(live.activeGame.title.slice(0,2).toUpperCase())}</div>`;
  } else {
    nowCard.className = 'now-card';
    const sortedByRecent = [...allGames].sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal));
    const topGame = sortedByRecent.find(g => g.launchPath && !g.exeMissing);
    pill.className = 'status-pill';
    sText.textContent = 'LAUNCHER READY';
    aTitle.textContent = topGame ? topGame.title : 'No Game Running';
    aSub.textContent = topGame ? 'Last played — ready to launch' : 'Add or scan PC games';
    timer.textContent = '00:00:00';
    if (topGame) {
      const heroImg = topGame.logoUrl || topGame.iconUrl;
      heroBg.style.backgroundImage = heroImg ? `url('${heroImg}')` : 'none';
      coverWrap.innerHTML = heroImg
        ? `<img class="now-cover" src="${esc(heroImg)}" />`
        : `<div class="now-cover">${esc(topGame.title.slice(0,2).toUpperCase())}</div>`;
      quickPlay.innerHTML = `<button class="btn play" onclick="launchGame('${topGame.id}')">&#9654; Play</button>`;
    } else {
      heroBg.style.backgroundImage = 'none';
      coverWrap.innerHTML = `<div class="now-cover">CP</div>`;
      quickPlay.innerHTML = '';
    }
  }

  // Toolbar icons state & sort active markers & broken shortcut alert
  const stFilter = document.getElementById('statusFilter').value;
  const gnFilter = document.getElementById('genreFilter').value;
  document.getElementById('btnFilterPop').classList.toggle('has-filter', stFilter !== 'all' || gnFilter !== 'all');
  document.getElementById('btnSelectMode').classList.toggle('active', selectModeActive);
  document.querySelectorAll('#sortPopover .pop-option').forEach(b => b.classList.toggle('active', b.dataset.sort === currentSort));

  const missingGames = allGames.filter(g => g.exeMissing);
  const brokenBadge = document.getElementById('brokenWarnBadge');
  if (brokenBadge) {
    if (missingGames.length > 0) {
      brokenBadge.style.display = 'inline-flex';
      brokenBadge.textContent = `! ${missingGames.length} Broken Shortcut${missingGames.length === 1 ? '' : 's'}`;
    } else {
      brokenBadge.style.display = 'none';
    }
  }

  const viewMode = s.viewMode || 'grid';
  document.getElementById('viewToggleIcon').innerHTML = viewMode === 'grid'
    ? '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>'
    : '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>';

  // Filter & Sort Games
  const q = document.getElementById('searchBox').value.trim().toLowerCase();
  let filtered = allGames.filter(g => {
    if (selectedCollection === 'INSTALLED' && (!g.launchPath || g.exeMissing)) return false;
    else if (selectedCollection !== 'ALL' && selectedCollection !== 'INSTALLED' && !(g.collections || []).includes(selectedCollection)) return false;
    if (q) {
      const hay = `${g.title} ${g.exeName || ''} ${g.genre || ''} ${(g.collections || []).join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    if (stFilter === 'installed' && (!g.launchPath || g.exeMissing)) return false;
    if (stFilter === 'running' && !g.isRunning) return false;
    if (stFilter === 'favorites' && !(g.collections || []).includes('Favorites')) return false;
    if (stFilter === 'missing' && !g.exeMissing) return false;
    if (stFilter === 'unplayed' && g.liveTotal > 0) return false;
    if (gnFilter !== 'all') {
      const gs = (g.genre || '').split(',').map(x => x.trim().toLowerCase());
      if (!gs.includes(gnFilter.toLowerCase())) return false;
    }
    return true;
  });

  if (currentSort === 'alpha') {
    filtered.sort((a, b) => a.title.localeCompare(b.title));
  } else if (currentSort === 'genre') {
    filtered.sort((a, b) => ((a.genre || 'zzzz').toLowerCase()).localeCompare((b.genre || 'zzzz').toLowerCase()) || a.title.localeCompare(b.title));
  } else if (currentSort === 'recent') {
    filtered.sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal) || a.title.localeCompare(b.title));
  } else if (currentSort === 'sessions') {
    filtered.sort((a, b) => (b.sessCount - a.sessCount) || (b.liveTotal - a.liveTotal));
  } else {
    filtered.sort((a, b) => (b.liveTotal - a.liveTotal) || a.title.localeCompare(b.title));
  }

  // Active filter chips
  const chips = [];
  if (stFilter !== 'all') chips.push(`<span class="filter-chip" onclick="document.getElementById('statusFilter').value='all';renderFromCache();">Status: ${esc(stFilter)} &#10005;</span>`);
  if (gnFilter !== 'all') chips.push(`<span class="filter-chip" onclick="document.getElementById('genreFilter').value='all';renderFromCache();">Genre: ${esc(gnFilter)} &#10005;</span>`);
  document.getElementById('activeFilterChips').innerHTML = chips.join('');
  document.getElementById('filteredCount').textContent = `${filtered.length} game${filtered.length === 1 ? '' : 's'}`;

  const gameMap = {};
  let grandTotal = 0;
  allGames.forEach(g => { grandTotal += g.liveTotal; gameMap[g.id] = g; });

  const emptyEl = document.getElementById('emptyWelcome');
  const listEl = document.getElementById('gameList');
  lastFilteredIds = filtered.map(g => g.id);

  if (allGames.length === 0) {
    emptyEl.classList.add('show');
    listEl.className = 'game-grid';
    listEl.innerHTML = '';
    renderLibraryShelves(allGames, s);
    updateBulkBar();
  } else {
    emptyEl.classList.remove('show');
    if (viewMode === 'list') {
      listEl.className = 'game-list-view';
      listEl.innerHTML = filtered.length ? filtered.map(g => {
        const coverSrc = g.logoUrl || g.iconUrl;
        const thumb = coverSrc
          ? `<img class="list-thumb" src="${esc(coverSrc)}" />`
          : `<div class="list-thumb">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
        const st = getCardStatus(g);
        const isSel = selectedIds.has(g.id);
        return `
          <div class="game-list-row ${isSel ? 'selected' : ''}"
               onclick="handleCardClick(event, '${g.id}')"
               ondblclick="handleCardDblClick(event, '${g.id}')"
               oncontextmenu="openGameMenu(event, '${g.id}')"
               title="Click for Details &bull; Double-click to Play &bull; Right-click for options">
            ${thumb}
            <div class="list-info">
              <div class="list-title">${esc(g.title)}</div>
              <div class="list-sub">${esc(g.genre || g.exeName || 'PC Game')} &bull; ${fmtHours(g.liveTotal)} &bull; ${fmtLastPlayed(g.lastPlayedIso, g.isRunning)}</div>
            </div>
            <span class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>
            ${renderCardActionBtn(g, true)}
          </div>`;
      }).join('') : '<p style="color:var(--dim); font-size:13px;">No games match your current filter.</p>';
    } else {
      let sizeCls = '';
      if ((s.cardSize || 'auto') === 'auto') {
        if (filtered.length === 1) sizeCls = ' size-1';
        else if (filtered.length <= 3) sizeCls = ' size-few';
        else if (filtered.length <= 10) sizeCls = ' size-med';
        else sizeCls = ' size-dense';
      }
      listEl.className = 'game-grid' + sizeCls;
      listEl.innerHTML = filtered.length ? filtered.map(g => {
        const coverSrc = g.logoUrl || g.iconUrl;
        const coverHtml = coverSrc
          ? `<img class="game-cover-img" src="${esc(coverSrc)}" />`
          : `<div class="game-cover-fallback">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
        const st = getCardStatus(g);
        const isFav = (g.collections || []).includes('Favorites');
        const isSel = selectedIds.has(g.id);
        const favSvg = isFav
          ? `<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`
          : `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`;
        const forceClass = (g.isRunning || g.exeMissing) ? 'force-actions' : '';
        const subLine = `${g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed'}${g.genre ? ' • ' + g.genre.split(',')[0].trim() : ''}`;

        return `
          <div class="game-card ${forceClass} ${isSel ? 'selected' : ''}"
               onclick="handleCardClick(event, '${g.id}')"
               ondblclick="handleCardDblClick(event, '${g.id}')"
               oncontextmenu="openGameMenu(event, '${g.id}')"
               title="Click for Details &bull; Double-click to Play &bull; Right-click for menu">
            ${coverHtml}
            <div class="game-cover-shade"></div>
            <div class="select-check">&#10003;</div>
            <div class="card-top-row">
              <span class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>
              <button class="fav-btn ${isFav ? 'active' : ''}" title="${isFav ? 'In Favorites (click to remove)' : 'Bookmark to Favorites'}" onclick="toggleFavorite('${g.id}', event)">
                ${favSvg}<span class="fav-label">${isFav ? 'Saved' : 'Bookmark'}</span>
              </button>
            </div>
            <div class="card-bottom">
              <div class="card-title-block">
                <div class="game-title" title="${esc(g.title)}">${esc(g.title)}</div>
                <div class="card-meta">${esc(subLine)}</div>
              </div>
              <div class="card-hover-play">${renderCardActionBtn(g, false)}</div>
            </div>
          </div>`;
      }).join('') : '<p style="color:var(--dim); font-size:13px; grid-column:1/-1;">No games match your current filter.</p>';
    }

    // Below-library shelves to fill empty space purposefully
    renderLibraryShelves(allGames, s);
    updateBulkBar();
  }

  // RIGHT PANEL: 2) Statistics, 3) Most Played, 4) Weekly Activity, 5) Recent Activity
  const days = [];
  for (let i = 6; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    days.push({ key: d.toDateString(), label: d.toLocaleDateString(undefined, { weekday: 'short' }), sec: 0 });
  }
  const todayGamesSet = new Set();
  const todayKey = new Date().toDateString();
  sessions.forEach(sess => {
    const k = new Date(sess.startTime).toDateString();
    const found = days.find(d => d.key === k);
    if (found) found.sec += (sess.durationSeconds || 0);
    if (k === todayKey && sess.gameId) todayGamesSet.add(sess.gameId);
  });
  if (live.activeGame) {
    days[6].sec += live.currentSessionSeconds;
    todayGamesSet.add(live.activeGame.id);
  }

  const maxDay = Math.max(...days.map(d => d.sec), 60);
  document.getElementById('weekChart').innerHTML = days.map(d => {
    const h = Math.max(6, Math.round((d.sec / maxDay) * 52));
    return `<div class="chart-col" title="${fmtHMS(d.sec)}"><div class="chart-bar" style="height:${h}px"></div><div class="chart-day">${d.label}</div></div>`;
  }).join('');

  const topByTime = [...allGames].sort((a, b) => b.liveTotal - a.liveTotal);
  const todayMins = Math.floor(days[6].sec / 60);
  const todayStr = todayMins >= 60 ? (todayMins / 60).toFixed(1) + 'h' : todayMins + 'm';
  document.getElementById('kpiTotal').textContent = fmtHours(grandTotal);
  document.getElementById('kpiGames').textContent = allGames.length;
  document.getElementById('kpiToday').textContent = `${todayGamesSet.size} (${todayStr})`;

  const mpCard = document.getElementById('mostPlayedCard');
  if (topByTime.length && topByTime[0].liveTotal > 0) {
    const top = topByTime[0];
    currentMostPlayedId = top.id;
    const mpImg = top.logoUrl || top.iconUrl;
    mpCard.querySelector('.mp-cover').outerHTML = mpImg
      ? `<img class="mp-cover" src="${esc(mpImg)}" />`
      : `<div class="mp-cover">${esc(top.title.slice(0,2).toUpperCase())}</div>`;
    document.getElementById('kpiTop').textContent = top.title;
    document.getElementById('kpiTopSub').textContent = `${fmtHumanDur(top.liveTotal)} • ${top.sessCount} session${top.sessCount===1?'':'s'}`;
  } else {
    currentMostPlayedId = topByTime.length ? topByTime[0].id : null;
    document.getElementById('kpiTop').textContent = topByTime.length ? topByTime[0].title : '—';
    document.getElementById('kpiTopSub').textContent = 'No playtime recorded yet';
  }

  document.getElementById('sessionCount').textContent = `${sessions.length} logs`;
  document.getElementById('sessionList').innerHTML = sessions.length ? sessions.slice(0, 20).map(sess => {
    const g = gameMap[sess.gameId] || { title: 'Unknown Game' };
    const dateStr = new Date(sess.startTime).toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    return `
      <div class="session-row" onclick="${gameMap[sess.gameId] ? `openGameDetails('${sess.gameId}')` : ''}">
        <div style="min-width:0;">
          <div style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
          <div style="font-size:10.5px; color:var(--dim);">${dateStr}</div>
        </div>
        <div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div>
      </div>`;
  }).join('') : '<p style="color:var(--dim); font-size:12px;">Completed sessions will appear here automatically.</p>';
}

function getCardStatus(g) {
  if (g.isRunning) return g.isPaused ? { cls: 'paused', label: 'Paused' } : { cls: 'running', label: 'Running' };
  if (g.exeMissing) return { cls: 'missing', label: 'Missing' };
  if (g.liveTotal <= 0) return { cls: 'unplayed', label: 'Unplayed' };
  return { cls: 'ready', label: 'Ready' };
}

function renderCardActionBtn(g, stopProp) {
  const sp = stopProp ? 'event.stopPropagation();' : 'event.stopPropagation();';
  if (g.isRunning) return `<button class="btn play running" onclick="${sp}">Running</button>`;
  if (g.exeMissing) return `<button class="btn warn-btn" onclick="${sp}locateGame('${g.id}')">Locate .EXE</button>`;
  if (g.launchPath) return `<button class="btn play" onclick="${sp}launchGame('${g.id}')">&#9654; Play</button>`;
  return `<button class="btn ghost-sm" onclick="${sp}locateGame('${g.id}')">Set .EXE</button>`;
}

function renderLibraryShelves(allGames, settings) {
  const container = document.getElementById('libraryShelves');
  if (!settings.showShelves || allGames.length === 0) {
    container.innerHTML = '';
    return;
  }
  const sections = [];
  const recent = [...allGames].filter(g => g.lastPlayedTs > 0).sort((a, b) => b.lastPlayedTs - a.lastPlayedTs).slice(0, 4);
  if (recent.length) {
    sections.push(`
      <div class="shelf-section">
        <div class="shelf-head"><h3>Jump Back In</h3><span class="shelf-sub">Recently played</span></div>
        <div class="shelf-row">${recent.map(renderShelfMiniCard).join('')}</div>
      </div>`);
  }
  const rediscover = [...allGames].filter(g => g.liveTotal === 0 || (g.lastPlayedTs > 0 && Date.now() - g.lastPlayedTs > 7 * 86400000)).slice(0, 4);
  if (rediscover.length) {
    sections.push(`
      <div class="shelf-section">
        <div class="shelf-head"><h3>Rediscover</h3><span class="shelf-sub">Unplayed or haven't played lately</span></div>
        <div class="shelf-row">${rediscover.map(renderShelfMiniCard).join('')}</div>
      </div>`);
  }
  container.innerHTML = sections.join('');
}

function renderShelfMiniCard(g) {
  const img = g.logoUrl || g.iconUrl;
  const thumb = img ? `<img class="shelf-mini-img" src="${esc(img)}" />` : `<div class="shelf-mini-img">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
  return `
    <div class="shelf-mini-card" onclick="openGameDetails('${g.id}')">
      ${thumb}
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
        <div style="font-size:11px; color:var(--dim);">${g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed'}</div>
      </div>
    </div>`;
}

function openMostPlayedDetails() {
  if (currentMostPlayedId) openGameDetails(currentMostPlayedId);
}

/* ==========================================
 * DEDICATED GAME DETAILS PAGE
 * ========================================== */
function openGameDetails(gameId, scrollTarget = null) {
  selectedGameId = gameId;
  activeNoteTab = 'general';
  document.getElementById('settingsView').classList.remove('open');
  document.getElementById('timelineView').classList.remove('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.remove('active');
  document.getElementById('libraryView').style.display = 'none';
  const dv = document.getElementById('gameDetailsView');
  dv.classList.add('open');
  renderDetailsView();
  if (scrollTarget) {
    setTimeout(() => {
      const el = document.getElementById(scrollTarget);
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 50);
  }
}

function closeGameDetails() {
  selectedGameId = null;
  document.getElementById('gameDetailsView').classList.remove('open');
  document.getElementById('settingsView').classList.remove('open');
  document.getElementById('timelineView').classList.remove('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.remove('active');
  document.getElementById('libraryView').style.display = 'flex';
}

function getEnrichedGame(gameId) {
  const { data, live } = appState;
  const g = (data.games || []).find(x => x.id === gameId);
  if (!g) return null;
  const sessions = (data.sessions || []).filter(s => s.gameId === gameId);
  const isRunning = live.activeGame && live.activeGame.id === g.id;
  const extra = isRunning ? live.currentSessionSeconds : 0;
  const latestSess = sessions.length ? Math.max(...sessions.map(s => new Date(s.endTime || s.startTime).getTime() || 0)) : 0;
  const storedTs = g.lastPlayed ? (new Date(g.lastPlayed).getTime() || 0) : 0;
  const lastTs = isRunning ? Date.now() : Math.max(latestSess, storedTs);
  return {
    ...g,
    isRunning,
    isPaused: isRunning && live.isPaused,
    liveTotal: (g.totalSeconds || 0) + extra,
    gameSessions: sessions,
    lastPlayedTs: lastTs,
    lastPlayedIso: lastTs ? new Date(lastTs).toISOString() : '',
  };
}

function renderDetailsView() {
  const g = getEnrichedGame(selectedGameId);
  if (!g) { closeGameDetails(); return; }
  const dv = document.getElementById('gameDetailsView');
  const heroImg = g.bannerUrl || g.logoUrl || g.iconUrl;
  const st = getCardStatus(g);
  const isFav = (g.collections || []).includes('Favorites');
  const achs = g.achievements || [];
  const unlockedCount = achs.filter(a => a.unlocked).length;
  const avgSec = g.gameSessions.length ? Math.round(g.gameSessions.reduce((a, s) => a + (s.durationSeconds || 0), 0) / g.gameSessions.length) : 0;
  const favIdx = (appState.data.games || []).filter(x => (x.collections || []).includes('Favorites') && x.launchPath && !x.exeMissing).findIndex(x => x.id === g.id);
  const shortcutLabel = favIdx >= 0 && favIdx < 9 ? `Alt+${favIdx + 1}` : 'Pin to Favorites';

  let playBtn;
  if (g.isRunning) playBtn = `<button class="btn play play-lg running">Running (${fmtHMS(appState.live.currentSessionSeconds)})</button>`;
  else if (g.exeMissing) playBtn = `<button class="btn warn-btn play-lg" onclick="locateGame('${g.id}')">&#9888; Locate Missing .EXE</button>`;
  else if (g.launchPath) playBtn = `<button class="btn play play-lg" onclick="launchGame('${g.id}')">&#9654; Play</button>`;
  else playBtn = `<button class="btn primary play-lg" onclick="locateGame('${g.id}')">Set Executable</button>`;

  const tags = [];
  if (g.genre) g.genre.split(',').forEach(x => { if (x.trim()) tags.push(`<span class="tag-pill">${esc(x.trim())}</span>`); });
  (g.collections || []).forEach(c => tags.push(`<span class="tag-pill">${esc(c)}</span>`));

  dv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="closeGameDetails()">&larr; Back to Library</button>
      <div style="display:flex; gap:7px;">
        <button class="btn ghost-sm" onclick="openVault('${g.id}')">&#128190; Saves &amp; Configs</button>
        <button class="btn ghost-sm" onclick="editGame('${g.id}')">&#9998; Edit Game</button>
        <button class="btn danger" style="padding:5px 10px; font-size:11.5px;" onclick="removeGameFromDetails('${g.id}')">Remove from Library</button>
      </div>
    </div>

    <section class="details-hero">
      ${heroImg ? `<img class="details-hero-img" src="${esc(heroImg)}" />` : ''}
      <div class="details-hero-grad"></div>
      <div class="details-hero-body">
        <div class="details-title-row">
          ${g.iconUrl
            ? `<img class="details-icon ${g.iconUrl.includes('library_600x900') ? 'poster' : ''}" src="${esc(g.iconUrl)}" />`
            : (g.logoUrl
              ? `<img class="details-icon wide-thumb" src="${esc(g.logoUrl)}" />`
              : `<div class="details-icon">${esc(g.title.slice(0,2).toUpperCase())}</div>`)}
          <div style="min-width:0; flex:1;">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <h1 class="details-title">${esc(g.title)}</h1>
              <span id="detStatusBadge" class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>
            </div>
            <div class="details-pills">${tags.join('') || '<span class="tag-pill">PC Game</span>'}</div>
          </div>
        </div>
        <div class="details-actions">
          <span id="detPlayWrap">${playBtn}</span>
          <button class="btn btn-glass-dark" onclick="toggleFavorite('${g.id}', event)">${isFav ? '&#9733; Favorited' : '&#9734; Favorite'}</button>
          ${heroImg ? `<button class="btn btn-glass-dark" onclick="useCoverAsBg('${esc(heroImg)}')">Use as Background</button>` : ''}
          <button class="btn btn-glass-dark" onclick="scanGameOnline('${g.id}', true, false)" title="Fetch high-res hero banner, cover & poster online">&#127760; Refresh Art</button>
        </div>
      </div>
    </section>

    <section class="details-stats-bar">
      <div class="d-stat-box"><div class="d-stat-lbl">Total Playtime</div><div id="detPlaytime" class="d-stat-val">${fmtHumanDur(g.liveTotal)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Sessions</div><div id="detSessCount" class="d-stat-val">${g.gameSessions.length}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Last Played</div><div id="detLastPlayed" class="d-stat-val">${fmtLastPlayed(g.lastPlayedIso, g.isRunning)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Achievements</div><div id="detAchStat" class="d-stat-val">${unlockedCount} / ${achs.length}</div></div>
    </section>

    <div class="details-columns">
      <div style="display:flex; flex-direction:column; gap:14px;">
        <div class="details-panel">
          <h4><span>Game Location &amp; Launch Options</span></h4>
          <div class="kv-row"><span class="kv-k">Executable</span><span class="kv-v" style="font-size:11.5px;">${esc(g.launchPath || 'Not configured')}</span></div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn ghost-sm" onclick="locateGame('${g.id}')">${g.exeMissing ? 'Locate Missing .EXE' : 'Change .EXE'}</button>
            ${g.launchPath && !g.launchPath.includes('://') ? `<button class="btn ghost-sm" onclick="openGameFolder('${g.id}')">Open Folder</button>` : ''}
          </div>
          <div class="field-label" style="margin-top:4px;">Launch Arguments</div>
          <div class="input-row">
            <input id="detArgs" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" value="${esc(g.launchArgs || '')}" placeholder="e.g., -dx11 -novid --fullscreen" />
            <button class="btn ghost-sm" onclick="saveDetailLaunchArgs('${g.id}')">Save</button>
          </div>
        </div>

        <div class="details-panel">
          <h4>
            <span>Personal Game Notes</span>
            <span style="display:flex; gap:6px;">
              <button id="btnScanNotesOnline" class="btn ghost-sm" onclick="scanGameOnline('${g.id}', true, true)" title="Scan Steam & PCGamingWiki for overview, save/config paths & HD artwork">&#127760; Scan Online</button>
              <button class="btn ghost-sm" onclick="saveDetailNotes('${g.id}')">Save Notes</button>
            </span>
          </h4>
          <div class="note-tabs">
            <button class="note-tab-btn ${activeNoteTab === 'general' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'general')">General / Overview</button>
            <button class="note-tab-btn ${activeNoteTab === 'builds' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'builds')">Builds</button>
            <button class="note-tab-btn ${activeNoteTab === 'tips' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'tips')">Tips &amp; Reminders</button>
            <button class="note-tab-btn ${activeNoteTab === 'story' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'story')">Story Notes</button>
          </div>
          <textarea id="detNotes" class="notes-box" placeholder="Store builds, keybinds, tips, reminders, save paths, or story notes...">${esc((g.noteTabs && g.noteTabs[activeNoteTab] !== undefined) ? g.noteTabs[activeNoteTab] : (activeNoteTab === 'general' ? (g.notes || '') : ''))}</textarea>
        </div>

        <div class="details-panel">
          <h4>
            <span>Mod Shortcuts &amp; Folders</span>
            <span style="display:flex; gap:5px;">
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'folder')">+ Mod Folder</button>
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'exe')">+ Mod Manager</button>
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'url')">+ URL</button>
            </span>
          </h4>
          <div style="display:flex; flex-direction:column; gap:6px;">
            ${(g.modLinks && g.modLinks.length) ? g.modLinks.map(m => `
              <div class="mod-row">
                <div style="min-width:0; flex:1;">
                  <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(m.name)}</div>
                  <div style="font-size:10.5px; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(m.path)}">[${esc((m.kind || 'exe').toUpperCase())}] ${esc(m.path)}</div>
                </div>
                <div style="display:flex; gap:5px; flex-shrink:0;">
                  <button class="btn ghost-sm" style="padding:3px 9px; font-size:11px;" onclick="launchModLink('${g.id}', '${m.id}')">${m.kind === 'folder' ? 'Open' : 'Launch'}</button>
                  <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="deleteModLink('${g.id}', '${m.id}')">&#10005;</button>
                </div>
              </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">Link Vortex/MO2, mod folders, Nexus Mods pages, or custom mod tools.</span>'}
          </div>
        </div>

        <div class="details-panel">
          <h4><span>Personal Achievements</span><span style="font-size:11px; color:var(--dim);">${achs.length ? Math.round((unlockedCount/achs.length)*100) : 0}%</span></h4>
          <div class="input-row">
            <input id="detAchTitle" style="flex:1; background:var(--input-bg); color:var(--text-strong); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px; font-size:12.5px; user-select:text;" placeholder="New achievement (e.g., Beat Final Boss)..." onkeydown="if(event.key==='Enter'){addPersonalAch('${g.id}');}" />
            <button class="btn primary" style="padding:6px 12px; font-size:12px;" onclick="addPersonalAch('${g.id}')">+ Add</button>
          </div>
          <div id="detAchList" style="display:flex; flex-direction:column; gap:6px;">
            ${achs.length ? achs.map((a, idx) => `
              <div class="ach-row">
                <button class="ach-check ${a.unlocked ? 'done' : ''}" onclick="togglePersonalAch('${g.id}', ${idx})">${a.unlocked ? '&#10003;' : ''}</button>
                <div style="flex:1; min-width:0;">
                  <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); ${a.unlocked ? '' : 'opacity:0.85;'}">${esc(a.title)}</div>
                  ${a.unlockedAt ? `<div style="font-size:10.5px; color:var(--green);">Unlocked ${esc(a.unlockedAt)}</div>` : ''}
                </div>
                <button class="btn ghost-sm" style="padding:2px 6px;" onclick="deletePersonalAch('${g.id}', ${idx})">&#10005;</button>
              </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">Track personal goals or milestones for any game here.</span>'}
          </div>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:14px;">
        <div class="details-panel">
          <h4><span>Play Statistics</span></h4>
          <div class="kv-row"><span class="kv-k">Total Play Time</span><span class="kv-v">${fmtHumanDur(g.liveTotal)} (${fmtHMS(g.liveTotal)})</span></div>
          <div class="kv-row"><span class="kv-k">Process Name</span><span class="kv-v">${esc(g.exeName || '—')}</span></div>
          <div class="kv-row"><span class="kv-k">Avg Session</span><span class="kv-v">${avgSec ? fmtHumanDur(avgSec) : '—'}</span></div>
          <div class="kv-row"><span class="kv-k">Last Played</span><span class="kv-v">${fmtLastPlayed(g.lastPlayedIso, g.isRunning)}</span></div>
          <div class="kv-row"><span class="kv-k">Added</span><span class="kv-v">${esc(g.addedAt || '—')}</span></div>
          <div class="kv-row"><span class="kv-k">Quick Shortcut</span><span class="kv-v">${esc(shortcutLabel)}</span></div>
        </div>

        <div class="details-panel" style="flex:1;">
          <h4><span>Game Session History</span><span style="font-size:11px; color:var(--dim);">${g.gameSessions.length} total</span></h4>
          <div id="detSessions" style="display:flex; flex-direction:column; gap:6px; max-height:260px; overflow-y:auto;">
            ${g.gameSessions.length ? g.gameSessions.map(sess => {
              const dt = new Date(sess.startTime).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
              return `<div class="session-row"><div><div style="font-weight:600;">${dt}</div></div><div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div></div>`;
            }).join('') : '<span style="font-size:12px; color:var(--dim);">No completed sessions recorded for this game yet.</span>'}
          </div>
        </div>
      </div>
    </div>
  `;
}

function updateDetailsLiveParts() {
  const g = getEnrichedGame(selectedGameId);
  if (!g) { closeGameDetails(); return; }
  const pt = document.getElementById('detPlaytime');
  if (pt) pt.textContent = fmtHumanDur(g.liveTotal);
  const lp = document.getElementById('detLastPlayed');
  if (lp) lp.textContent = fmtLastPlayed(g.lastPlayedIso, g.isRunning);
  const sc = document.getElementById('detSessCount');
  if (sc) sc.textContent = g.gameSessions.length;
  const st = getCardStatus(g);
  const badge = document.getElementById('detStatusBadge');
  if (badge) {
    badge.className = `status-badge ${st.cls}`;
    badge.innerHTML = `<span class="s-dot"></span>${st.label}`;
  }
  const pw = document.getElementById('detPlayWrap');
  if (pw) {
    if (g.isRunning) pw.innerHTML = `<button class="btn play play-lg running">Running (${fmtHMS(appState.live.currentSessionSeconds)})</button>`;
    else if (g.exeMissing) pw.innerHTML = `<button class="btn warn-btn play-lg" onclick="locateGame('${g.id}')">&#9888; Locate Missing .EXE</button>`;
    else if (g.launchPath) pw.innerHTML = `<button class="btn play play-lg" onclick="launchGame('${g.id}')">&#9654; Play</button>`;
    else pw.innerHTML = `<button class="btn primary play-lg" onclick="locateGame('${g.id}')">Set Executable</button>`;
  }
}

function selectCollection(col) {
  selectedCollection = col;
  if (selectedGameId) closeGameDetails();
  document.getElementById('settingsView').classList.remove('open');
  document.getElementById('timelineView').classList.remove('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.remove('active');
  document.getElementById('libraryView').style.display = 'flex';
  renderFromCache();
}

function toggleQuickAdd() {
  const dr = document.getElementById('quickAddDrawer');
  dr.classList.toggle('open');
  if (dr.classList.contains('open')) document.getElementById('qaTitle').focus();
}

async function quickAddBrowse() {
  const res = await fetch('/api/browse-exe', { method: 'POST' });
  const out = await res.json();
  if (out.path) {
    document.getElementById('qaPath').value = out.path;
    if (!document.getElementById('qaTitle').value.trim()) {
      document.getElementById('qaTitle').value = out.suggestedTitle;
    }
  }
}

async function submitQuickAdd() {
  const title = document.getElementById('qaTitle').value.trim();
  const launchPath = document.getElementById('qaPath').value.trim();
  const launchArgs = document.getElementById('qaArgs').value.trim();
  let exe = '';
  if (launchPath && launchPath.toLowerCase().endsWith('.exe')) {
    exe = launchPath.split(/[\\/]/).pop().toLowerCase();
  }
  if (!title || !exe) {
    showToast('Enter a Title and browse to a .exe (or use Full Form).');
    return;
  }
  await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, exe, launchPath, launchArgs, collections: [] })
  });
  document.getElementById('qaTitle').value = '';
  document.getElementById('qaPath').value = '';
  document.getElementById('qaArgs').value = '';
  document.getElementById('quickAddDrawer').classList.remove('open');
  showToast(`Added "${title}"!`);
  refresh();
}

async function saveDetailLaunchArgs(gameId) {
  const val = document.getElementById('detArgs').value.trim();
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, launchArgs: val })
  });
  showToast('Saved launch arguments');
  refresh();
}

function switchNoteTab(gameId, tabKey) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const ta = document.getElementById('detNotes');
  if (g && ta) {
    g.noteTabs = g.noteTabs || { general: g.notes || '', builds: '', tips: '', story: '' };
    g.noteTabs[activeNoteTab] = ta.value;
    if (activeNoteTab === 'general') g.notes = ta.value;
  }
  activeNoteTab = tabKey;
  renderDetailsView();
  const scanBtn = document.getElementById('btnScanNotesOnline');
  if (scanBtn) scanBtn.style.display = tabKey === 'general' ? 'inline-flex' : 'none';
}

async function saveDetailNotes(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const val = document.getElementById('detNotes').value;
  const noteTabs = Object.assign({ general: g ? (g.notes || '') : '', builds: '', tips: '', story: '' }, (g && g.noteTabs) || {});
  noteTabs[activeNoteTab] = val;
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, noteTabs })
  });
  await refresh(true);
  showToast('Saved game notes', true);
}

async function addModLink(gameId, kind) {
  let path = '';
  let name = '';
  if (kind === 'url') {
    path = prompt('Enter mod page or nexus URL (e.g., https://nexusmods.com/...):');
    if (!path || !path.trim()) return;
    name = prompt('Shortcut label (e.g., Nexus Mods Page):', 'Nexus Mods') || 'Mod Link';
  } else {
    const res = await fetch('/api/mod-pick', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind })
    });
    const out = await res.json();
    if (!out.ok || !out.path) return;
    path = out.path;
    name = prompt('Shortcut name:', out.suggestedName || (kind === 'folder' ? 'Mods Folder' : 'Mod Manager')) || out.suggestedName || 'Mod Shortcut';
  }
  let args = '';
  if (kind === 'exe') {
    args = prompt('Optional launch arguments (leave blank if none):', '') || '';
  }
  await fetch('/api/mod-save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, action: 'add', name: name.trim(), path: path.trim(), args: args.trim(), kind })
  });
  await refresh(true);
  if (selectedGameId === gameId) renderDetailsView();
  showToast(`Added "${name.trim()}"`, true);
}

async function launchModLink(gameId, modId) {
  const res = await fetch('/api/mod-launch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, modId })
  });
  const out = await res.json();
  if (!out.ok) showToast(out.error || 'Could not launch mod shortcut');
}

async function deleteModLink(gameId, modId) {
  await fetch('/api/mod-save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, action: 'delete', modId })
  });
  await refresh(true);
  if (selectedGameId === gameId) renderDetailsView();
  showToast('Removed mod shortcut', true);
}

async function scanGameOnline(gameId, updateArt = true, updateNotes = true) {
  if (getSettings().offlineMode) {
    showToast('Offline Mode is enabled in Settings → Library.');
    return;
  }
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const doScan = async () => {
    showToast(updateNotes ? `Scanning Steam & PCGamingWiki for "${g.title}"...` : `Refreshing artwork for "${g.title}"...`);
    const res = await fetch('/api/scan-game-online', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ gameId, updateArt, updateNotes })
    });
    const out = await res.json();
    await refresh(true);
    if (selectedGameId === gameId) renderDetailsView();
    if (out.offline) showToast('Offline Mode is active.');
    else showToast(out.ok ? (updateNotes ? 'Updated game notes & HD artwork!' : 'Updated high-res artwork!') : 'No newer online metadata found.');
  };
  const notesBox = document.getElementById('detNotes');
  if (updateNotes && activeNoteTab === 'general' && notesBox && notesBox.value.trim()) {
    openConfirmModal(
      'Replace General Notes?',
      `Replace General notes for "${g.title}" with freshly scanned online notes (overview, config & save locations)?`,
      'Your Builds, Tips, and Story tabs will not be touched.',
      'Scan & Replace',
      doScan,
      'warn'
    );
    return;
  }
  await doScan();
}

async function addPersonalAch(gameId) {
  const inp = document.getElementById('detAchTitle');
  const title = inp.value.trim();
  if (!title) return;
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || []), { id: 'ach_' + Date.now(), title, unlocked: false, unlockedAt: '' }];
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  inp.value = '';
  await refresh();
  renderDetailsView();
}

async function togglePersonalAch(gameId, idx) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || [])];
  if (!achs[idx]) return;
  achs[idx] = {
    ...achs[idx],
    unlocked: !achs[idx].unlocked,
    unlockedAt: !achs[idx].unlocked ? new Date().toLocaleDateString() : ''
  };
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  await refresh();
  renderDetailsView();
}

async function deletePersonalAch(gameId, idx) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || [])];
  achs.splice(idx, 1);
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  await refresh();
  renderDetailsView();
}

async function openGameFolder(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g || !g.launchPath) return;
  const res = await fetch('/api/open-folder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path: g.launchPath })
  });
  const out = await res.json();
  if (!out.ok) showToast(out.error || 'Could not open folder');
}

async function useCoverAsBg(url) {
  await updateSetting('customBg', url);
  showToast('Set as custom ChronoPlay background!');
}

function removeGameFromDetails(gameId) {
  if (!getSettings().confirmRemove) {
    executeDeleteGame(gameId);
  } else {
    askDeleteGame(gameId);
  }
}

async function toggleFavorite(gameId, evt) {
  if (evt) evt.stopPropagation();
  const res = await fetch('/api/toggle-favorite', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(out.favorite ? 'Added to Favorites' : 'Removed from Favorites');
    refresh();
  }
}

async function promptNewCollection() {
  const name = prompt("Enter new category name (e.g., Cozy Games, Soulslike, Co-Op):");
  if (!name || !name.trim()) return;
  await fetch('/api/add-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name: name.trim() })
  });
  showToast(`Created category "${name.trim()}"`);
  refresh();
}

async function deleteCollection(name, evt) {
  if (evt) evt.stopPropagation();
  await fetch('/api/delete-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name })
  });
  if (selectedCollection === name) selectedCollection = 'ALL';
  showToast(`Removed category "${name}"`);
  refresh();
}

function renderScanFolders() {
  const folders = appState.data.scanFolders || [];
  document.getElementById('scanFoldersList').innerHTML = folders.length ? folders.map(f => {
    const enc = encodeURIComponent(f);
    return `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:6px 10px; border-radius:8px; font-size:11.5px;">
        <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(f)}">${esc(f)}</span>
        <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeScanFolder(decodeURIComponent('${enc}'))">&#10005;</button>
      </div>`;
  }).join('') : '<span style="font-size:11.5px; color:var(--dim);">No extra custom folders added yet.</span>';
}

async function addCustomScanFolder() {
  const res = await fetch('/api/add-scan-folder', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    showToast(`Added folder: ${out.folder}`);
    await refresh();
    renderScanFolders();
  }
}

async function removeScanFolder(folder) {
  await fetch('/api/remove-scan-folder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ folder })
  });
  await refresh();
  renderScanFolders();
}

async function runAutoScan() {
  showToast("Scanning Steam, Epic, GOG & custom game folders...");
  const res = await fetch('/api/auto-scan', { method: 'POST' });
  const out = await res.json();
  await refresh();
  renderScanFolders();

  const summary = document.getElementById('scanSummary');
  const list = document.getElementById('scanManualList');
  summary.textContent = `Automatically added ${out.added.length} game(s) across ${out.scannedRoots.length} folder(s). ${out.manual.length} folder(s) need manual executable selection:`;

  if (out.manual.length === 0) {
    list.innerHTML = `<p style="font-size:12.5px; color:var(--green);">All detected game folders were matched automatically!</p>`;
  } else {
    list.innerHTML = out.manual.map(m => {
      const encTitle = encodeURIComponent(m.folderName);
      const candidateBtns = m.candidates.map(c => {
        const encExe = encodeURIComponent(c.exe);
        const encPath = encodeURIComponent(c.path);
        return `<button class="btn ghost-sm" onclick="quickManualAdd(decodeURIComponent('${encTitle}'), decodeURIComponent('${encExe}'), decodeURIComponent('${encPath}'), this)">Use ${esc(c.exe)} (${c.sizeMb} MB)</button>`;
      }).join('');
      return `
        <div class="scan-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="font-size:13px;">${esc(m.folderName)}</strong>
            <button class="btn primary" style="padding:5px 10px; font-size:11.5px;" onclick="manualPickFromScan(decodeURIComponent('${encTitle}'))">Browse .EXE Manually</button>
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:6px;">${candidateBtns || '<span style="font-size:11px; color:var(--dim);">No obvious .exe found inside top folders</span>'}</div>
        </div>`;
    }).join('');
  }
  document.getElementById('scanBackdrop').style.display = 'grid';
}

async function quickManualAdd(title, exe, launchPath, btnEl) {
  await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, exe, launchPath, collections: [] })
  });
  btnEl.closest('.scan-item').innerHTML = `<span style="color:var(--green); font-size:12.5px;">&#10003; Added ${esc(title)} (${esc(exe)})</span>`;
  refresh();
}

function manualPickFromScan(folderTitle) {
  document.getElementById('scanBackdrop').style.display = 'none';
  openModal({ title: folderTitle, exeName: '', launchPath: '', collections: [] });
}

async function launchGame(gameId) {
  const res = await fetch('/api/launch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  showToast(out.ok ? `Launching ${out.title}...` : `Launch failed: ${out.error}`);
}

async function locateGame(gameId) {
  const res = await fetch('/api/locate-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(`Located ${out.title} (${out.exe})`);
    await refresh();
    if (selectedGameId === gameId) renderDetailsView();
  }
}

async function toggleBlur() {
  await fetch('/api/toggle-blur', { method: 'POST' });
  await refresh();
  if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
}

function renderModalCollections() {
  const cols = appState.data.collections || [];
  document.getElementById('modalCollections').innerHTML = cols.map(c => {
    const active = modalSelectedCols.includes(c);
    const enc = encodeURIComponent(c);
    return `<div class="col-chip ${active ? 'selected' : ''}" onclick="toggleModalCol(decodeURIComponent('${enc}'))">${active ? '✓ ' : '+ '}${esc(c)}</div>`;
  }).join('');
}

function toggleModalCol(c) {
  if (modalSelectedCols.includes(c)) modalSelectedCols = modalSelectedCols.filter(x => x !== c);
  else modalSelectedCols.push(c);
  renderModalCollections();
}

async function addInlineCategory() {
  const inp = document.getElementById('inpNewCat');
  const name = inp.value.trim();
  if (!name) return;
  await fetch('/api/add-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name })
  });
  if (!modalSelectedCols.includes(name)) modalSelectedCols.push(name);
  inp.value = '';
  await refresh();
  renderModalCollections();
}

function updateMediaPreviews() {
  const logoVal = document.getElementById('inpLogo').value.trim();
  const bannerVal = document.getElementById('inpBanner').value.trim();
  const iconVal = document.getElementById('inpIcon').value.trim();
  const cp = document.getElementById('coverPreview');
  const bp = document.getElementById('bannerPreview');
  const ip = document.getElementById('iconPreview');
  if (logoVal) { cp.src = logoVal; cp.style.display = 'block'; } else { cp.style.display = 'none'; }
  if (bannerVal) { bp.src = bannerVal; bp.style.display = 'block'; } else { bp.style.display = 'none'; }
  if (iconVal) { ip.src = iconVal; ip.style.display = 'block'; } else { ip.style.display = 'none'; }
}

async function browseImage(kind) {
  const res = await fetch('/api/browse-image', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kind })
  });
  const out = await res.json();
  if (out.ok && out.url) {
    if (kind === 'icon') document.getElementById('inpIcon').value = out.url;
    else if (kind === 'banner') document.getElementById('inpBanner').value = out.url;
    else document.getElementById('inpLogo').value = out.url;
    updateMediaPreviews();
  }
}

async function autoFetchCover() {
  const title = document.getElementById('inpTitle').value.trim();
  if (!title) { showToast('Enter a Game Title first.'); return; }
  showToast(`Searching Steam for "${title}"...`);
  const res = await fetch('/api/fetch-cover', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title })
  });
  const out = await res.json();
  if (out.ok) {
    if (out.logoUrl) document.getElementById('inpLogo').value = out.logoUrl;
    if (out.bannerUrl) document.getElementById('inpBanner').value = out.bannerUrl;
    if (out.iconUrl && !document.getElementById('inpIcon').value.trim()) {
      document.getElementById('inpIcon').value = out.iconUrl;
    }
    if (out.genre && !document.getElementById('inpGenre').value.trim()) {
      document.getElementById('inpGenre').value = out.genre;
    }
    updateMediaPreviews();
    showToast('Updated cover, hero banner & metadata!');
  } else {
    showToast('No Steam match found for that title.');
  }
}

function openModal(prefill = null) {
  editingGameId = prefill?.id || null;
  document.getElementById('modalHeading').textContent = editingGameId ? `Edit ${prefill.title}` : (prefill ? `Configure ${prefill.title}` : 'Add Game to Launcher');
  document.getElementById('modalMissingWarn').style.display = prefill?.exeMissing ? 'block' : 'none';
  document.getElementById('inpPath').value = prefill?.launchPath || '';
  document.getElementById('inpArgs').value = prefill?.launchArgs || '';
  document.getElementById('inpTitle').value = prefill?.title || '';
  document.getElementById('inpExe').value = prefill?.exeName || '';
  document.getElementById('inpGenre').value = prefill?.genre || '';
  document.getElementById('inpLogo').value = prefill?.logoUrl || '';
  document.getElementById('inpBanner').value = prefill?.bannerUrl || '';
  document.getElementById('inpIcon').value = prefill?.iconUrl || '';
  document.getElementById('inpNewCat').value = '';
  document.getElementById('modalDeleteBtn').style.display = editingGameId ? 'inline-flex' : 'none';
  modalSelectedCols = [...(prefill?.collections || [])];
  renderModalCollections();
  updateMediaPreviews();
  document.getElementById('modalBackdrop').style.display = 'grid';
}
function closeModal() {
  editingGameId = null;
  document.getElementById('modalBackdrop').style.display = 'none';
}

function editGame(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (g) openModal(g);
}

function deleteFromEditModal() {
  const id = editingGameId;
  if (!id) return;
  closeModal();
  askDeleteGame(id);
}

function openConfirmModal(title, message, subtext, btnText, onConfirm, variant = 'danger') {
  pendingConfirmAction = onConfirm;
  const titleEl = document.getElementById('confirmModalTitle');
  const btnEl = document.getElementById('confirmDeleteBtn');
  titleEl.textContent = title;
  titleEl.style.color = variant === 'warn' ? 'var(--amber)' : 'var(--red)';
  document.getElementById('deleteConfirmText').textContent = message;
  document.getElementById('confirmSubText').textContent = subtext || '';
  btnEl.textContent = btnText || 'Confirm';
  btnEl.className = variant === 'warn' ? 'btn primary' : 'btn danger';
  document.getElementById('deleteBackdrop').style.display = 'grid';
}

function askDeleteGame(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  if (!getSettings().confirmRemove) {
    executeDeleteGame(gameId);
    return;
  }
  openConfirmModal(
    'Remove Game',
    `Remove "${g.title}" from ChronoPlay? This will delete its library entry, recorded playtime sessions, and Config Vault snapshots.`,
    'Your actual game installation files on disk will not be affected.',
    'Remove',
    () => executeDeleteGame(gameId)
  );
}

function askClearSessions() {
  const act = () => executeClearSessions();
  if (!getSettings().confirmRemove) {
    act();
    return;
  }
  openConfirmModal(
    'Clear Session History',
    'Clear all recorded playtime counters and session history across every game?',
    'Your library games, custom categories, and settings will be preserved.',
    'Clear History',
    act
  );
}

function askResetAll() {
  openConfirmModal(
    'Reset All Library Data',
    'Remove ALL games, session logs, Quick Launch pins, and custom categories?',
    'This cannot be undone unless you saved a JSON backup.',
    'Reset Everything',
    () => executeResetAll()
  );
}

function closeDeleteModal() {
  pendingConfirmAction = null;
  document.getElementById('deleteBackdrop').style.display = 'none';
}

async function runConfirmAction() {
  const fn = pendingConfirmAction;
  closeDeleteModal();
  if (typeof fn === 'function') await fn();
}

async function executeDeleteGame(gameId) {
  if (!gameId) return;
  const res = await fetch('/api/delete-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  selectedIds.delete(gameId);
  if (activeVaultGameId === gameId) {
    activeVaultGameId = null;
    document.getElementById('vaultBackdrop').style.display = 'none';
  }
  if (selectedGameId === gameId) {
    closeGameDetails();
  }
  if (out.ok) {
    await refresh(true);
    showToast(`Removed "${out.title}" from library`, true);
  } else {
    showToast(out.error || 'Failed to delete game');
  }
}

async function executeClearSessions() {
  const res = await fetch('/api/clear-sessions', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    showToast('Cleared session history and playtime counters.', true);
  }
}

async function executeResetAll() {
  const res = await fetch('/api/reset-data', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    selectedIds.clear();
    selectedCollection = 'ALL';
    if (selectedGameId) closeGameDetails();
    await refresh(true);
    showToast('All library data has been reset.', true);
  }
}

async function browseExe() {
  const res = await fetch('/api/browse-exe', { method: 'POST' });
  const out = await res.json();
  if (out.path) {
    document.getElementById('inpPath').value = out.path;
    document.getElementById('inpExe').value = out.exe;
    document.getElementById('modalMissingWarn').style.display = 'none';
    if (!document.getElementById('inpTitle').value.trim()) {
      document.getElementById('inpTitle').value = out.suggestedTitle;
    }
  }
}

async function saveNewGame() {
  const launchPath = document.getElementById('inpPath').value.trim();
  const launchArgs = document.getElementById('inpArgs').value.trim();
  const title = document.getElementById('inpTitle').value.trim();
  let exe = document.getElementById('inpExe').value.trim().toLowerCase();
  const genre = document.getElementById('inpGenre').value.trim();
  const logoUrl = document.getElementById('inpLogo').value.trim();
  const bannerUrl = document.getElementById('inpBanner').value.trim();
  const iconUrl = document.getElementById('inpIcon').value.trim();

  if (!exe && launchPath && launchPath.toLowerCase().endsWith('.exe')) {
    exe = launchPath.split(/[\\/]/).pop().toLowerCase();
  }
  if (!title || !exe) {
    showToast('Please enter both a Title and .EXE name.');
    return;
  }

  await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      gameId: editingGameId,
      title,
      exe,
      launchPath,
      launchArgs,
      genre,
      logoUrl,
      bannerUrl,
      iconUrl,
      collections: modalSelectedCols
    })
  });
  closeModal();
  await refresh(true);
  showToast(`Saved ${title}!`, true);
  if (selectedGameId) renderDetailsView();
}

// SAVE & CONFIG BACKUP MANAGER
function openVault(gameId) {
  activeVaultGameId = gameId;
  const lbl = document.getElementById('vaultBackupLabel');
  if (lbl) lbl.value = '';
  renderVaultModal();
  document.getElementById('vaultBackdrop').style.display = 'grid';
}

function fmtBytesShort(b) {
  b = Number(b || 0);
  if (b >= 1048576) return (b / 1048576).toFixed(1) + ' MB';
  if (b >= 1024) return Math.round(b / 1024) + ' KB';
  return b + ' B';
}

function renderVaultModal() {
  const g = (appState.data.games || []).find(x => x.id === activeVaultGameId);
  if (!g) return;
  document.getElementById('vaultTitle').textContent = `Save & Config Backup — ${g.title}`;
  document.getElementById('vaultLastBackup').textContent = g.lastBackup ? `Last backup: ${g.lastBackup}` : 'No backup created yet';
  const paths = g.configPaths || [];
  document.getElementById('vaultPathList').innerHTML = paths.length ? paths.map((p, i) => `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:7px 10px; border-radius:8px; font-size:11.5px;">
      <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(p)}">${esc(p)}</span>
      <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeVaultPath(${i})">&#10005;</button>
    </div>`).join('') : '<p style="font-size:12px; color:var(--dim);">No save folders or config files linked yet.</p>';

  const hist = g.backupHistory || [];
  const histEl = document.getElementById('vaultHistoryList');
  if (histEl) {
    histEl.innerHTML = hist.length ? hist.map(h => `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--glass-card); border:1px solid var(--border-glass); padding:7px 10px; border-radius:9px;">
        <div style="min-width:0; flex:1;">
          <div style="font-size:12px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(h.label || 'Backup')}</div>
          <div style="font-size:10.5px; color:var(--dim);">${esc(h.timestamp)} &bull; ${h.fileCount} item(s) &bull; ${fmtBytesShort(h.sizeBytes)}</div>
        </div>
        <div style="display:flex; gap:5px; flex-shrink:0;">
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="runVaultAction('restore', '${h.id}')">Restore</button>
          <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="runVaultAction('delete-backup', '${h.id}')">&#10005;</button>
        </div>
      </div>`).join('') : '<span style="font-size:11.5px; color:var(--dim);">No backup snapshots yet. Link save/config paths and click Backup Now.</span>';
  }
}

async function addVaultTarget(kind) {
  const res = await fetch('/api/vault-pick', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, kind })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    renderVaultModal();
  }
}

async function removeVaultPath(index) {
  await fetch('/api/vault-remove', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, index })
  });
  await refresh(true);
  renderVaultModal();
}

async function runVaultAction(action, backupId = '') {
  const lblEl = document.getElementById('vaultBackupLabel');
  const label = (action === 'backup' && lblEl) ? lblEl.value.trim() : '';
  const res = await fetch('/api/vault-sync', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, action, backupId, label })
  });
  const out = await res.json();
  if (action === 'backup' && out.ok && lblEl) lblEl.value = '';
  await refresh(true);
  renderVaultModal();
  showToast(out.message);
}

async function exportData(format) {
  const res = await fetch('/api/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ format })
  });
  const out = await res.json();
  if (out.ok) showToast(`Exported to ${out.path}`);
}

function askOpenGithub() {
  document.getElementById('linkBackdrop').style.display = 'grid';
}
function closeLinkModal() {
  document.getElementById('linkBackdrop').style.display = 'none';
}
async function confirmOpenGithub() {
  closeLinkModal();
  const res = await fetch('/api/open-url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://github.com/KingPlutoRequiem' })
  });
  const out = await res.json();
  if (out.ok) showToast('Opening GitHub in your browser...');
  else showToast('Could not open browser.');
}

// ==========================================
// SETTINGS PAGE & QUICK LAUNCH & CONTEXT MENU & BULK & DROP & SHORTCUTS
// ==========================================
function openSettings(tab = 'appearance') {
  closePopovers();
  selectedGameId = null;
  document.getElementById('gameDetailsView').classList.remove('open');
  document.getElementById('timelineView').classList.remove('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.remove('active');
  document.getElementById('libraryView').style.display = 'none';
  document.getElementById('settingsView').classList.add('open');
  switchSettingsTab(tab);
  renderSettingsUI();
}

function closeSettings() {
  document.getElementById('settingsView').classList.remove('open');
  if (selectedGameId) {
    document.getElementById('gameDetailsView').classList.add('open');
  } else {
    document.getElementById('libraryView').style.display = 'flex';
  }
}

function switchSettingsTab(tab) {
  document.querySelectorAll('.settings-nav-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.settings-pane').forEach(p => p.classList.toggle('active', p.id === `stab-${tab}`));
}

function renderSettingsUI() {
  const s = getSettings();
  document.getElementById('setThemeSelect').value = appState.data.theme || 'indigo';
  document.getElementById('setAccentPicker').value = s.accentColor || '#7c6cf6';
  document.getElementById('setBgInput').value = s.customBg || '';
  document.getElementById('setBgBlur').value = s.bgBlur ?? 18;
  document.getElementById('lblBgBlur').textContent = s.bgBlur ?? 18;
  const dimPct = Math.round((s.bgDim ?? 0.45) * 100);
  document.getElementById('setBgDim').value = dimPct;
  document.getElementById('lblBgDim').textContent = dimPct;
  document.getElementById('setCardStyle').value = s.cardStyle || 'rounded';
  document.getElementById('setCardSize').value = s.cardSize || 'auto';
  document.getElementById('setShelvesBtn').textContent = s.showShelves ? 'ON' : 'OFF';

  document.getElementById('setViewMode').value = s.viewMode || 'grid';
  document.getElementById('setDefaultSort').value = s.defaultSort || 'recent';
  document.getElementById('setAutoMetaBtn').textContent = s.autoFetchMeta ? 'ON' : 'OFF';
  document.getElementById('setOfflineBtn').textContent = s.offlineMode ? 'ON' : 'OFF';
  const missingCnt = (appState.data.games || []).filter(g => g.launchPath && g.exeMissing).length;
  document.getElementById('setBrokenBtn').textContent = `Check Missing (${missingCnt})`;

  document.getElementById('setTrackingBtn').textContent = s.trackingEnabled !== false ? 'ON' : 'OFF';
  document.getElementById('setBlurBtn').textContent = appState.live.pauseOnBlur ? 'ON' : 'OFF';
  document.getElementById('setMinSession').value = String(s.minSessionSeconds || 5);
  document.getElementById('setPerfDashBtn').textContent = s.showPerfMonitor ? 'ON' : 'OFF';

  document.getElementById('setDefaultArgs').value = s.defaultLaunchArgs || '';
  document.getElementById('setShortcutsBtn').textContent = s.quickShortcuts ? 'ON' : 'OFF';

  document.getElementById('setStartupBtn').textContent = s.runOnStartup ? 'ON' : 'OFF';
  document.getElementById('setTrayBtn').textContent = s.minimizeToTray ? 'ON' : 'OFF';
  document.getElementById('setPerfModeBtn').textContent = s.performanceMode !== false ? 'ON' : 'OFF';
  document.getElementById('setAutoMinBtn').textContent = s.autoMinimizeOnLaunch ? 'ON' : 'OFF';
  document.getElementById('setConfirmRemoveBtn').textContent = s.confirmRemove ? 'ON' : 'OFF';

  const folders = appState.data.scanFolders || [];
  document.getElementById('settingsScanFolders').innerHTML = folders.length ? folders.map(f => {
    const enc = encodeURIComponent(f);
    return `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:6px 10px; border-radius:8px; font-size:11.5px;">
        <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(f)}">${esc(f)}</span>
        <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeScanFolder(decodeURIComponent('${enc}'))">&#10005;</button>
      </div>`;
  }).join('') : '<span style="font-size:12px; color:var(--dim);">No extra custom folders added yet.</span>';

  const games = appState.data.games || [];
  document.getElementById('settingsExeList').innerHTML = games.length ? games.map(g => `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:7px 10px; border-radius:9px;">
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
        <div style="font-size:11px; color:${g.exeMissing ? 'var(--red)' : 'var(--dim)'}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(g.launchPath || '')}">
          ${g.exeMissing ? 'Missing: ' : ''}${esc(g.launchPath || g.exeName || 'No executable set')}${g.launchArgs ? ' (' + esc(g.launchArgs) + ')' : ''}
        </div>
      </div>
      <div style="display:flex; gap:5px; flex-shrink:0;">
        <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="locateGame('${g.id}')">Change .exe</button>
        <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="editGame('${g.id}')">Edit</button>
      </div>
    </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">No games added yet.</span>';
}

async function fetchMissingMetadata() {
  showToast('Scanning Steam & PCGamingWiki for HD art & game notes...');
  const res = await fetch('/api/fetch-missing-metadata', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    showToast(`Updated HD art & online notes for ${out.updated} game(s).`);
    await refresh();
  }
}

async function browseCustomBg() {
  const res = await fetch('/api/browse-image', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kind: 'bg' })
  });
  const out = await res.json();
  if (out.ok && out.url) {
    await updateSetting('customBg', out.url);
    showToast('Updated background image!');
  }
}

async function importLibrary(mode) {
  const res = await fetch('/api/import-library', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(`Restored library (${out.totalGames} games total)!`);
    await refresh();
  } else if (out.error && out.error !== 'No file selected') {
    showToast(`Import failed: ${out.error}`);
  }
}

// Quick Launch Pin & Reorder
async function pinQuickLaunch(gameId, mode = 'toggle') {
  const res = await fetch('/api/quick-launch-pin', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, mode })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(out.pinned ? 'Pinned to Quick Launch' : 'Removed from Quick Launch');
    await refresh();
  }
}

async function reorderQuickLaunch(gameId, direction) {
  await fetch('/api/quick-launch-reorder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, direction })
  });
  await refresh();
}

function qlDragStart(evt, gameId) {
  draggedQlId = gameId;
  evt.dataTransfer.effectAllowed = 'move';
  const row = evt.currentTarget;
  if (row) row.classList.add('dragging');
}

function qlDragOver(evt) {
  evt.preventDefault();
  evt.dataTransfer.dropEffect = 'move';
}

async function qlDrop(evt, targetId) {
  evt.preventDefault();
  if (!draggedQlId || draggedQlId === targetId) return;
  const order = [...(appState.data.quickLaunch || [])];
  const fromIdx = order.indexOf(draggedQlId);
  const toIdx = order.indexOf(targetId);
  if (fromIdx < 0 || toIdx < 0) return;
  order.splice(fromIdx, 1);
  order.splice(toIdx, 0, draggedQlId);
  draggedQlId = null;
  await fetch('/api/quick-launch-reorder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ order })
  });
  await refresh();
}

function qlDragEnd(evt) {
  draggedQlId = null;
  if (evt.currentTarget) evt.currentTarget.classList.remove('dragging');
}

// Card Single-Click vs Double-Click & Bulk Selection & Random Picker
function handleCardClick(evt, gameId) {
  if (selectModeActive || evt.ctrlKey || evt.metaKey || selectedIds.size > 0) {
    evt.stopPropagation();
    if (selectedIds.has(gameId)) selectedIds.delete(gameId);
    else selectedIds.add(gameId);
    renderFromCache();
    return;
  }
  clearTimeout(cardClickTimer);
  cardClickTimer = setTimeout(() => {
    openGameDetails(gameId);
  }, 210);
}

function handleCardDblClick(evt, gameId) {
  evt.stopPropagation();
  clearTimeout(cardClickTimer);
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  if (g.launchPath && !g.exeMissing) launchGame(gameId);
  else locateGame(gameId);
}

function toggleSelectMode() {
  selectModeActive = !selectModeActive;
  if (!selectModeActive) selectedIds.clear();
  renderFromCache();
  showToast(selectModeActive ? 'Multi-select active: click games to select' : 'Multi-select off');
}

function pickRandomGame() {
  const games = (appState.data.games || []).filter(g => lastFilteredIds.includes(g.id));
  if (!games.length) {
    showToast('No games in current view to pick from.');
    return;
  }
  const playable = games.filter(g => g.launchPath && !g.exeMissing);
  const pool = playable.length ? playable : games;
  const picked = pool[Math.floor(Math.random() * pool.length)];
  openGameDetails(picked.id);
  showToast(`Random pick: ${picked.title}!`);
}

function filterToBroken() {
  closeTimeline();
  if (selectedGameId) closeGameDetails();
  document.getElementById('statusFilter').value = 'missing';
  selectedCollection = 'ALL';
  renderFromCache();
}

function updateBulkBar() {
  const bar = document.getElementById('bulkBar');
  const validIds = new Set((appState.data.games || []).map(g => g.id));
  [...selectedIds].forEach(id => { if (!validIds.has(id)) selectedIds.delete(id); });
  if (selectedIds.size > 0) {
    bar.classList.add('open');
    document.getElementById('bulkCount').textContent = `${selectedIds.size} selected`;
  } else {
    bar.classList.remove('open');
  }
}

function clearSelection() {
  selectModeActive = false;
  if (selectedIds.size === 0) {
    renderFromCache();
    return;
  }
  selectedIds.clear();
  renderFromCache();
}

async function bulkAction(action, category = '', extra = {}) {
  const gameIds = [...selectedIds];
  if (!gameIds.length) return;
  const res = await fetch('/api/bulk-action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(Object.assign({ action, gameIds, category }, extra))
  });
  const out = await res.json();
  if (out.ok) {
    if (action === 'remove') selectedIds.clear();
    await refresh(true);
    const lbl = action === 'pin' ? `Pinned ${out.count} game(s) to Quick Launch`
      : action === 'remove' ? `Removed ${out.count} game(s)`
      : action === 'move-category' ? `Moved ${out.count} game(s) to "${category}"`
      : `Updated ${out.count} game(s)`;
    showToast(lbl, true);
  }
}

function bulkAddCategory() {
  const cat = prompt('Category name to add to selected games:');
  if (!cat || !cat.trim()) return;
  bulkAction('add-category', cat.trim());
}

function bulkMoveCategory() {
  const cat = prompt('Move selected games to category (replaces existing categories):');
  if (!cat || !cat.trim()) return;
  bulkAction('move-category', cat.trim());
}

function bulkEditProps() {
  const genre = prompt('New Genre for selected games (leave blank to keep existing):');
  if (genre === null) return;
  const args = prompt('New Launch Arguments for selected games (leave blank to skip):');
  const payload = {};
  if (genre.trim()) payload.genre = genre.trim();
  if (args !== null && args.trim()) payload.launchArgs = args.trim();
  if (!Object.keys(payload).length) return;
  bulkAction('bulk-edit', '', payload);
}

// Undo & Duplicate Detection & Gaming Timeline
async function undoLastAction() {
  const res = await fetch('/api/undo', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    if (selectedGameId) renderDetailsView();
    showToast(`Undid: ${out.label}`);
  } else {
    showToast(out.error || 'Nothing to undo');
  }
}

async function findDuplicatesModal() {
  const res = await fetch('/api/find-duplicates', { method: 'POST' });
  const out = await res.json();
  const listEl = document.getElementById('dupList');
  if (!out.groups || out.groups.length === 0) {
    listEl.innerHTML = '<p style="font-size:13px; color:var(--green);">No duplicate games detected in your library!</p>';
  } else {
    listEl.innerHTML = out.groups.map(grp => {
      const sorted = [...grp].sort((a, b) => (b.totalSeconds || 0) - (a.totalSeconds || 0));
      const keep = sorted[0];
      const allIds = sorted.map(x => x.id);
      const rows = sorted.map((g, idx) => `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:12px;">
          <span style="min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${idx === 0 ? '&#9733; ' : ''}${esc(g.title)} <span style="color:var(--dim);">(${esc(g.exeName || 'no exe')})</span></span>
          <span style="color:var(--accent); flex-shrink:0;">${fmtHumanDur(g.totalSeconds || 0)}</span>
        </div>`).join('');
      return `
        <div class="scan-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="font-size:13px;">${esc(keep.title)} (${grp.length} entries)</strong>
            <button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick='mergeDuplicateGroup(${JSON.stringify(keep.id)}, ${JSON.stringify(allIds)})'>Merge Into Top</button>
          </div>
          ${rows}
        </div>`;
    }).join('');
  }
  document.getElementById('dupBackdrop').style.display = 'grid';
}

async function mergeDuplicateGroup(keepId, allIds) {
  const res = await fetch('/api/merge-duplicates', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ keepId, mergeIds: allIds })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    findDuplicatesModal();
    showToast('Merged duplicate entries!', true);
  }
}

function openTimeline(range = timelineRange) {
  timelineRange = range || '7d';
  closePopovers();
  selectedGameId = null;
  document.getElementById('gameDetailsView').classList.remove('open');
  document.getElementById('settingsView').classList.remove('open');
  document.getElementById('libraryView').style.display = 'none';
  document.getElementById('timelineView').classList.add('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.add('active');
  renderTimelineView();
}

function closeTimeline() {
  document.getElementById('timelineView').classList.remove('open');
  const tnb = document.getElementById('btnNavTimeline');
  if (tnb) tnb.classList.remove('active');
  if (!selectedGameId && !document.getElementById('settingsView').classList.contains('open')) {
    document.getElementById('libraryView').style.display = 'flex';
  }
}

function setTimelineRange(r) {
  timelineRange = r;
  renderTimelineView();
}

function renderTimelineView() {
  const tv = document.getElementById('timelineView');
  if (!tv) return;
  const games = appState.data.games || [];
  const sessions = appState.data.sessions || [];
  const gameMap = {};
  games.forEach(g => { gameMap[g.id] = g; });

  const nowMs = Date.now();
  const cutoffMs = timelineRange === '7d' ? nowMs - 7 * 86400000
    : timelineRange === '30d' ? nowMs - 30 * 86400000
    : timelineRange === '365d' ? nowMs - 365 * 86400000
    : 0;

  const filteredSess = sessions.filter(s => {
    const t = new Date(s.startTime).getTime() || 0;
    return t >= cutoffMs;
  });

  const perGame = {};
  const activeDaySet = new Set();
  const grouped = {};
  let totalSec = 0;

  filteredSess.forEach(s => {
    const sec = Number(s.durationSeconds || 0);
    totalSec += sec;
    const gid = s.gameId || 'unknown';
    if (!perGame[gid]) perGame[gid] = { id: gid, title: (gameMap[gid] && gameMap[gid].title) || 'Unknown Game', seconds: 0, count: 0 };
    perGame[gid].seconds += sec;
    perGame[gid].count += 1;

    const dt = new Date(s.startTime);
    const dayKey = isNaN(dt.getTime()) ? 'Unknown Date'
      : (timelineRange === '365d' || timelineRange === 'all'
        ? dt.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
        : dt.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }));
    if (!isNaN(dt.getTime())) activeDaySet.add(dt.toDateString());
    if (!grouped[dayKey]) grouped[dayKey] = [];
    grouped[dayKey].push(s);
  });

  const rankedGames = Object.values(perGame).sort((a, b) => b.seconds - a.seconds);
  const maxGameSec = rankedGames.length ? Math.max(rankedGames[0].seconds, 1) : 1;
  const topTitle = rankedGames.length ? rankedGames[0].title : '—';

  const tabBtn = (k, label) => `<button class="note-tab-btn ${timelineRange === k ? 'active' : ''}" onclick="setTimelineRange('${k}')">${label}</button>`;

  const gameBreakdownHtml = rankedGames.length ? rankedGames.map(rg => `
    <div class="tl-game-row" onclick="${gameMap[rg.id] ? `openGameDetails('${rg.id}')` : ''}">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <strong style="font-size:13px; color:var(--text-strong); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(rg.title)}</strong>
        <span style="font-size:12px; font-weight:700; color:var(--accent); flex-shrink:0;">${fmtHumanDur(rg.seconds)} (${rg.count})</span>
      </div>
      <div class="tl-track"><div class="tl-fill" style="width:${Math.max(5, Math.round((rg.seconds / maxGameSec) * 100))}%"></div></div>
    </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">No play sessions logged in this period yet.</span>';

  const groupKeys = Object.keys(grouped);
  const logHtml = groupKeys.length ? groupKeys.map(dk => `
    <div style="display:flex; flex-direction:column; gap:6px; margin-bottom:10px;">
      <div style="font-size:11px; font-weight:700; color:var(--dim); text-transform:uppercase; letter-spacing:0.04em;">${esc(dk)}</div>
      ${grouped[dk].map(sess => {
        const g = gameMap[sess.gameId];
        const tStr = new Date(sess.startTime).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
        return `
          <div class="session-row" onclick="${g ? `openGameDetails('${g.id}')` : ''}">
            <div style="min-width:0;">
              <div style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g ? g.title : 'Unknown Game')}</div>
              <div style="font-size:10.5px; color:var(--dim);">${tStr}</div>
            </div>
            <div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div>
          </div>`;
      }).join('')}
    </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">Sessions in this timeframe will appear chronologically here.</span>';

  tv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="closeTimeline()">&larr; Back to Library</button>
      <h2 style="font-size:16px; color:var(--text-strong);">Gaming Timeline</h2>
      <div class="timeline-tabs">
        ${tabBtn('7d', 'Past 7 Days')}
        ${tabBtn('30d', 'Past 30 Days')}
        ${tabBtn('365d', 'Past Months')}
        ${tabBtn('all', 'All Time')}
      </div>
    </div>

    <section class="details-stats-bar">
      <div class="d-stat-box"><div class="d-stat-lbl">Time in Period</div><div class="d-stat-val">${fmtHumanDur(totalSec)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Games Played</div><div class="d-stat-val">${rankedGames.length}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Active Days</div><div class="d-stat-val">${activeDaySet.size}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Top Game</div><div class="d-stat-val" style="font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(topTitle)}">${esc(topTitle)}</div></div>
    </section>

    <div class="tl-cols">
      <div class="details-panel">
        <h4><span>Total Time Played Per Game</span><span style="font-size:11px; color:var(--dim);">${rankedGames.length} game(s)</span></h4>
        <div style="display:flex; flex-direction:column; gap:8px; max-height:430px; overflow-y:auto;">${gameBreakdownHtml}</div>
      </div>
      <div class="details-panel">
        <h4><span>Activity Timeline</span><span style="font-size:11px; color:var(--dim);">${filteredSess.length} session(s)</span></h4>
        <div style="max-height:430px; overflow-y:auto; padding-right:2px;">${logHtml}</div>
      </div>
    </div>
  `;
}

function bulkRemove() {
  const count = selectedIds.size;
  if (!count) return;
  if (!getSettings().confirmRemove) {
    bulkAction('remove');
    return;
  }
  openConfirmModal(
    `Remove ${count} Selected Game${count === 1 ? '' : 's'}`,
    `Remove ${count} selected game(s) from ChronoPlay? This deletes their library entries, sessions, and Config Vault snapshots.`,
    'Your actual game installation files on disk will not be affected.',
    'Remove All Selected',
    () => bulkAction('remove')
  );
}

// Right-Click Game Context Menu
function openGameMenu(evt, gameId) {
  evt.preventDefault();
  evt.stopPropagation();
  closePopovers();
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  ctxTargetGameId = gameId;
  const isPinned = (appState.data.quickLaunch || []).includes(gameId);
  const menu = document.getElementById('gameContextMenu');
  menu.innerHTML = `
    <div style="padding:4px 10px 6px; font-size:11px; font-weight:700; color:var(--dim); border-bottom:1px solid var(--border-glass); margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
    <button class="ctx-item" onclick="closeGameMenu(); ${g.launchPath && !g.exeMissing ? `launchGame('${g.id}')` : `locateGame('${g.id}')`}">
      <span>&#9654;</span><span>${g.launchPath && !g.exeMissing ? 'Play' : 'Locate .EXE'}</span>
    </button>
    ${g.launchPath ? `<button class="ctx-item" onclick="closeGameMenu(); openGameFolder('${g.id}')"><span>&#128193;</span><span>Open game folder</span></button>` : ''}
    <button class="ctx-item" onclick="closeGameMenu(); editGame('${g.id}')"><span>&#9998;</span><span>Edit game</span></button>
    <button class="ctx-item" onclick="closeGameMenu(); pinQuickLaunch('${g.id}', 'toggle')">
      <span>&#128204;</span><span>${isPinned ? 'Remove from Quick Launch' : 'Add to Quick Launch'}</span>
    </button>
    <button class="ctx-item" onclick="closeGameMenu(); openGameDetails('${g.id}', 'detSessions')"><span>&#128337;</span><span>View play history</span></button>
    <div class="ctx-sep"></div>
    <button class="ctx-item danger" onclick="closeGameMenu(); askDeleteGame('${g.id}')"><span>&#128465;</span><span>Remove from library</span></button>
  `;
  const x = Math.min(evt.clientX, window.innerWidth - 228);
  const y = Math.min(evt.clientY, window.innerHeight - 250);
  menu.style.left = Math.max(8, x) + 'px';
  menu.style.top = Math.max(8, y) + 'px';
  menu.classList.add('open');
}

function closeGameMenu() {
  ctxTargetGameId = null;
  const menu = document.getElementById('gameContextMenu');
  if (menu) menu.classList.remove('open');
}

// Drag & Drop .EXE visual overlay (pywebview DOMEventHandler adds files via on_dom_drop)
let dropHideTimer = null;
document.addEventListener('dragover', (e) => {
  if (e.dataTransfer && [...(e.dataTransfer.types || [])].includes('Files')) {
    e.preventDefault();
    clearTimeout(dropHideTimer);
    document.getElementById('dropOverlay').classList.add('open');
    dropHideTimer = setTimeout(() => {
      document.getElementById('dropOverlay').classList.remove('open');
    }, 300);
  }
});
document.addEventListener('drop', (e) => {
  e.preventDefault();
  clearTimeout(dropHideTimer);
  document.getElementById('dropOverlay').classList.remove('open');
});

// Keyboard Shortcuts (Ctrl+F search, Ctrl+A select all, Esc back/close, Alt+1..9 Quick Launch)
document.addEventListener('keydown', (e) => {
  const tag = (document.activeElement && document.activeElement.tagName || '').toUpperCase();
  const inInput = (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT');

  if (e.ctrlKey && e.key.toLowerCase() === 'f') {
    e.preventDefault();
    closeTimeline();
    if (document.getElementById('settingsView').classList.contains('open')) closeSettings();
    if (selectedGameId) closeGameDetails();
    document.getElementById('searchBox').focus();
  } else if (e.ctrlKey && e.key.toLowerCase() === 'z' && !inInput) {
    e.preventDefault();
    undoLastAction();
  } else if (e.ctrlKey && e.key.toLowerCase() === 'a' && !inInput) {
    const libVisible = document.getElementById('libraryView').style.display !== 'none';
    if (libVisible && lastFilteredIds.length) {
      e.preventDefault();
      lastFilteredIds.forEach(id => selectedIds.add(id));
      renderFromCache();
    }
  } else if (e.key === 'Escape') {
    closePopovers();
    if (document.getElementById('modalBackdrop').style.display === 'grid') closeModal();
    else if (document.getElementById('deleteBackdrop').style.display === 'grid') closeDeleteModal();
    else if (document.getElementById('linkBackdrop').style.display === 'grid') closeLinkModal();
    else if (document.getElementById('vaultBackdrop').style.display === 'grid') document.getElementById('vaultBackdrop').style.display = 'none';
    else if (document.getElementById('scanBackdrop').style.display === 'grid') document.getElementById('scanBackdrop').style.display = 'none';
    else if (document.getElementById('dupBackdrop').style.display === 'grid') document.getElementById('dupBackdrop').style.display = 'none';
    else if (selectedIds.size > 0 || selectModeActive) clearSelection();
    else if (document.getElementById('timelineView').classList.contains('open')) closeTimeline();
    else if (document.getElementById('settingsView').classList.contains('open')) closeSettings();
    else if (selectedGameId) closeGameDetails();
  } else if (e.altKey && e.key >= '1' && e.key <= '9' && getSettings().quickShortcuts) {
    const idx = parseInt(e.key, 10) - 1;
    const allById = {};
    (appState.data.games || []).forEach(g => { allById[g.id] = g; });
    const qlOrder = (appState.data.quickLaunch || []).map(id => allById[id]).filter(g => g && g.launchPath && !g.exeMissing);
    const targets = qlOrder.length
      ? qlOrder
      : (appState.data.games || []).filter(g => (g.collections || []).includes('Favorites') && g.launchPath && !g.exeMissing);
    if (targets[idx]) {
      e.preventDefault();
      launchGame(targets[idx].id);
    }
  }
});

refresh(true);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) refresh(true);
});
setInterval(() => { refresh(false); }, 3000);
</script>
</body>
</html>
"""

# ==========================================
# 7. LOCAL HTTP SERVER & NATIVE WINDOW
# ==========================================
def _fmt_hms_py(sec):
    sec = max(0, int(sec or 0))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def _fmt_human_py(sec):
    sec = max(0, int(sec or 0))
    h = sec // 3600
    m = (sec % 3600) // 60
    if h > 0:
        return f"{h}h {m}m"
    if m > 0:
        return f"{m}m"
    return f"{sec}s"

def _safe_share_img(url):
    u = (url or "").strip()
    if not u:
        return ""
    if u.startswith("http://") or u.startswith("https://"):
        return u
    if u.startswith("/assets/"):
        fpath = os.path.join(ASSETS_DIR, os.path.basename(u))
        if os.path.isfile(fpath) and os.path.getsize(fpath) <= 450 * 1024:
            try:
                ctype, _ = mimetypes.guess_type(fpath)
                with open(fpath, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("ascii")
                return f"data:{ctype or 'image/png'};base64,{b64}"
            except Exception:
                return ""
    return ""

def generate_shareable_stats_html(data):
    """Build a self-contained, privacy-safe HTML stats showcase for sharing."""
    games = data.get("games") or []
    sessions = data.get("sessions") or []
    theme = data.get("theme", "indigo")
    settings = data.get("settings") or {}
    accent = (settings.get("accentColor") or "").strip() or (
        "#007aff" if theme == "iphone" else
        "#3b82f6" if theme == "dark" else
        "#f472b6" if theme == "cyberpunk" else
        "#34d399" if theme == "emerald" else
        "#fbbf24" if theme == "amber" else
        "#38bdf8" if theme == "transparent" else
        "#7c6cf6"
    )
    light_mode = (theme == "iphone")

    icon_data_uri = ""
    if os.path.isfile(APP_ICON_PNG):
        try:
            with open(APP_ICON_PNG, "rb") as f:
                icon_data_uri = "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
        except Exception:
            pass

    sess_counts = {}
    latest_ts = {}
    for s in sessions:
        gid = s.get("gameId")
        if not gid:
            continue
        sess_counts[gid] = sess_counts.get(gid, 0) + 1
        ts_str = s.get("endTime") or s.get("startTime") or ""
        if ts_str > latest_ts.get(gid, ""):
            latest_ts[gid] = ts_str

    total_sec = sum(int(g.get("totalSeconds") or 0) for g in games)
    total_sessions = len(sessions)
    avg_sess = int(total_sec / total_sessions) if total_sessions else 0
    total_ach = sum(len(g.get("achievements") or []) for g in games)
    unlocked_ach = sum(sum(1 for a in (g.get("achievements") or []) if a.get("unlocked")) for g in games)

    enriched = []
    genre_totals = {}
    for g in games:
        sec = int(g.get("totalSeconds") or 0)
        sc = sess_counts.get(g.get("id"), 0)
        lp = latest_ts.get(g.get("id")) or g.get("lastPlayed") or ""
        img = _safe_share_img(g.get("logoUrl")) or _safe_share_img(g.get("iconUrl"))
        banner = _safe_share_img(g.get("bannerUrl")) or img
        enriched.append({
            "id": g.get("id", ""),
            "title": g.get("title", "Unknown Game"),
            "genre": g.get("genre", "") or "PC Game",
            "seconds": sec,
            "sessions": sc,
            "lastPlayed": lp[:10] if lp else "Unplayed",
            "img": img,
            "banner": banner,
            "achTotal": len(g.get("achievements") or []),
            "achDone": sum(1 for a in (g.get("achievements") or []) if a.get("unlocked")),
        })
        for gn in [x.strip() for x in (g.get("genre") or "").split(",") if x.strip()]:
            genre_totals[gn] = genre_totals.get(gn, 0) + max(sec, 1)

    enriched.sort(key=lambda x: (x["seconds"], x["sessions"]), reverse=True)
    top_game = enriched[0] if enriched and enriched[0]["seconds"] > 0 else (enriched[0] if enriched else None)
    top_genres = sorted(genre_totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    max_genre_val = max((v for _, v in top_genres), default=1)

    # Weekly bar data (last 7 UTC/local calendar dates)
    from datetime import timedelta
    today_d = datetime.now().date()
    days = []
    for offset in range(6, -1, -1):
        d_obj = today_d - timedelta(days=offset)
        d_iso = d_obj.isoformat()
        day_sec = 0
        for s in sessions:
            st = (s.get("startTime") or "")[:10]
            if st == d_iso:
                day_sec += int(s.get("durationSeconds") or 0)
        days.append((d_obj.strftime("%a"), day_sec))
    max_day = max((x[1] for x in days), default=1) or 1

    game_lookup = {g["id"]: g["title"] for g in enriched}
    generated_at = datetime.now().strftime("%b %d, %Y at %H:%M")

    # Build HTML fragments safely with html.escape
    e = html.escape
    top_hero_html = ""
    if top_game:
        bg_style = f"background-image:url('{e(top_game['banner'])}');" if top_game["banner"] else ""
        top_hero_html = f"""
        <section class="hero-card">
          <div class="hero-bg" style="{bg_style}"></div>
          <div class="hero-grad"></div>
          <div class="hero-inner">
            <span class="pill">#1 MOST PLAYED</span>
            <h2>{e(top_game['title'])}</h2>
            <p class="hero-meta">{e(top_game['genre'])} &bull; <strong>{_fmt_human_py(top_game['seconds'])}</strong> played &bull; {top_game['sessions']} session(s)</p>
          </div>
        </section>"""

    week_bars_html = "".join(
        f"""<div class="bar-col">
          <div class="bar-val">{_fmt_human_py(sec) if sec > 0 else ''}</div>
          <div class="bar" style="height:{max(8, round((sec / max_day) * 100)) if sec > 0 else 6}%"></div>
          <div class="bar-lbl">{e(lbl)}</div>
        </div>"""
        for lbl, sec in days
    )

    genres_html = "".join(
        f"""<div class="genre-row">
          <div class="genre-top"><span>{e(gn)}</span><span>{round((val / sum(v for _, v in top_genres)) * 100)}%</span></div>
          <div class="genre-track"><div class="genre-fill" style="width:{max(6, round((val / max_genre_val) * 100))}%"></div></div>
        </div>"""
        for gn, val in top_genres
    ) if top_genres else '<p class="muted">Play or categorize games to see your top genres.</p>'

    cards_html = "".join(
        f"""<div class="g-card">
          {f'<img class="g-cover" src="{e(g["img"])}" alt="{e(g["title"])}" />' if g["img"] else f'<div class="g-cover fallback">{e(g["title"][:2].upper())}</div>'}
          <div class="g-body">
            <div class="g-title" title="{e(g['title'])}">{e(g['title'])}</div>
            <div class="g-sub">{e(g['genre'])}</div>
            <div class="g-foot">
              <span class="time-pill">{_fmt_human_py(g['seconds'])}</span>
              <span class="muted-sm">{g['sessions']} sess{f" &bull; {g['achDone']}/{g['achTotal']} ach" if g['achTotal'] else ""}</span>
            </div>
          </div>
        </div>"""
        for g in enriched[:24]
    ) if enriched else '<p class="muted">No games recorded yet.</p>'

    recent_html = "".join(
        f"""<div class="sess-row">
          <div>
            <strong>{e(game_lookup.get(s.get('gameId', ''), 'Game'))}</strong>
            <span class="muted-sm">{e((s.get('startTime') or '')[:16].replace('T', ' '))}</span>
          </div>
          <span class="sess-dur">+{_fmt_hms_py(s.get('durationSeconds', 0))}</span>
        </div>"""
        for s in sessions[:10]
    ) if sessions else '<p class="muted">No completed sessions yet.</p>'

    bg_css = "#dce2ed" if light_mode else "#090b14"
    card_css = "rgba(255,255,255,0.78)" if light_mode else "rgba(22, 24, 40, 0.72)"
    border_css = "rgba(15,23,42,0.12)" if light_mode else "rgba(255,255,255,0.11)"
    text_css = "#0f172a" if light_mode else "#f8fafc"
    muted_css = "#475569" if light_mode else "#94a3b8"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ChronoPlay Gaming Stats</title>
{f'<link rel="icon" type="image/png" href="{icon_data_uri}" />' if icon_data_uri else ''}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "SF Pro Display", "Segoe UI Variable Text", -apple-system, BlinkMacSystemFont, sans-serif;
    background: radial-gradient(circle at 15% 10%, {accent}28 0%, {bg_css} 60%);
    background-color: {bg_css}; color: {text_css}; min-height: 100vh; padding: 32px 20px;
  }}
  .wrap {{ max-width: 1040px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }}
  .head {{
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px;
    padding: 18px 22px; border-radius: 18px; background: {card_css}; border: 1px solid {border_css};
    backdrop-filter: blur(18px);
  }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .brand img {{ width: 40px; height: 40px; border-radius: 11px; }}
  .brand h1 {{ font-size: 20px; letter-spacing: -0.02em; }}
  .brand p {{ font-size: 12px; color: {muted_css}; margin-top: 2px; }}
  .badge-date {{ font-size: 12px; color: {muted_css}; padding: 6px 12px; border-radius: 999px; border: 1px solid {border_css}; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }}
  .kpi {{
    padding: 16px 18px; border-radius: 16px; background: {card_css}; border: 1px solid {border_css};
  }}
  .kpi-l {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: {muted_css}; font-weight: 600; }}
  .kpi-v {{ font-size: 24px; font-weight: 700; margin-top: 4px; color: {accent}; }}
  .hero-card {{
    position: relative; border-radius: 20px; overflow: hidden; min-height: 210px;
    border: 1px solid {border_css}; display: flex; align-items: flex-end; padding: 24px;
    background: linear-gradient(135deg, #1b1934, #0f172a);
  }}
  .hero-bg {{ position: absolute; inset: 0; background-size: cover; background-position: center 22%; opacity: 0.85; }}
  .hero-grad {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(8,10,20,0.08), rgba(8,10,20,0.88)); }}
  .hero-inner {{ position: relative; z-index: 2; color: #fff; }}
  .hero-inner h2 {{ font-size: 26px; margin-top: 8px; letter-spacing: -0.02em; }}
  .hero-meta {{ font-size: 13.5px; color: #cbd5e1; margin-top: 4px; }}
  .pill {{
    display: inline-block; font-size: 10.5px; font-weight: 700; letter-spacing: 0.06em;
    padding: 4px 10px; border-radius: 999px; background: {accent}; color: #fff;
  }}
  .two-col {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 14px; }}
  @media (max-width: 760px) {{ .two-col {{ grid-template-columns: 1fr; }} }}
  .panel {{
    padding: 18px; border-radius: 16px; background: {card_css}; border: 1px solid {border_css};
    display: flex; flex-direction: column; gap: 12px;
  }}
  .panel h3 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; color: {muted_css}; }}
  .chart {{ display: flex; align-items: flex-end; gap: 10px; height: 130px; padding-top: 12px; }}
  .bar-col {{ flex: 1; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 5px; }}
  .bar {{ width: 100%; max-width: 34px; border-radius: 7px 7px 3px 3px; background: linear-gradient(180deg, {accent}, #a855f7); min-height: 6px; }}
  .bar-val {{ font-size: 10px; color: {muted_css}; }}
  .bar-lbl {{ font-size: 11px; color: {muted_css}; font-weight: 600; }}
  .genre-row {{ display: flex; flex-direction: column; gap: 5px; }}
  .genre-top {{ display: flex; justify-content: space-between; font-size: 12.5px; font-weight: 600; }}
  .genre-track {{ height: 7px; border-radius: 999px; background: rgba(148,163,184,0.2); overflow: hidden; }}
  .genre-fill {{ height: 100%; border-radius: 999px; background: {accent}; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }}
  .g-card {{
    border-radius: 14px; overflow: hidden; background: {card_css}; border: 1px solid {border_css};
    display: flex; flex-direction: column;
  }}
  .g-cover {{ width: 100%; aspect-ratio: 16 / 9; object-fit: cover; display: block; }}
  .g-cover.fallback {{
    display: grid; place-items: center; font-size: 26px; font-weight: 800; color: #fff;
    background: linear-gradient(135deg, {accent}, #1e293b);
  }}
  .g-body {{ padding: 11px 13px; display: flex; flex-direction: column; gap: 5px; }}
  .g-title {{ font-size: 14px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .g-sub {{ font-size: 11.5px; color: {muted_css}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .g-foot {{ display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }}
  .time-pill {{ font-size: 11.5px; font-weight: 700; color: {accent}; }}
  .sess-row {{
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 8px 11px; border-radius: 10px; border: 1px solid {border_css}; font-size: 12.5px;
  }}
  .sess-row div {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
  .sess-dur {{ font-family: ui-monospace, monospace; font-weight: 700; color: #10b981; font-size: 12px; flex-shrink: 0; }}
  .muted {{ font-size: 12.5px; color: {muted_css}; }}
  .muted-sm {{ font-size: 11px; color: {muted_css}; }}
  footer {{ text-align: center; font-size: 11.5px; color: {muted_css}; padding: 10px 0 4px; }}
  footer a {{ color: {accent}; text-decoration: none; font-weight: 600; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="head">
    <div class="brand">
      {f'<img src="{icon_data_uri}" alt="ChronoPlay" />' if icon_data_uri else ''}
      <div>
        <h1>ChronoPlay Gaming Stats</h1>
        <p>Portable PC Playtime &amp; Library Snapshot</p>
      </div>
    </div>
    <span class="badge-date">Exported {e(generated_at)}</span>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="kpi-l">Total Playtime</div><div class="kpi-v">{round(total_sec / 3600, 1)}h</div></div>
    <div class="kpi"><div class="kpi-l">Games Owned</div><div class="kpi-v">{len(games)}</div></div>
    <div class="kpi"><div class="kpi-l">Sessions Logged</div><div class="kpi-v">{total_sessions}</div></div>
    <div class="kpi"><div class="kpi-l">Avg Session</div><div class="kpi-v">{_fmt_human_py(avg_sess) if avg_sess else '0m'}</div></div>
    <div class="kpi"><div class="kpi-l">Achievements</div><div class="kpi-v">{unlocked_ach}/{total_ach}</div></div>
  </section>

  {top_hero_html}

  <div class="two-col">
    <section class="panel">
      <h3>Weekly Activity (Last 7 Days)</h3>
      <div class="chart">{week_bars_html}</div>
    </section>
    <section class="panel">
      <h3>Top Genres</h3>
      {genres_html}
    </section>
  </div>

  <section class="panel">
    <h3>Library Showcase ({len(enriched)} Games)</h3>
    <div class="grid">{cards_html}</div>
  </section>

  <section class="panel">
    <h3>Recent Sessions</h3>
    {recent_html}
  </section>

  <footer>
    Generated with <a href="https://github.com/KingPlutoRequiem" target="_blank" rel="noopener">ChronoPlay PC</a> &bull; Made by KingPlutoRequiem
  </footer>
</div>
</body>
</html>"""

class RequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, code=200):
        payload = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif self.path == "/api/state":
            with state_lock:
                self._send_json(build_state_payload(load_data()))
        elif self.path.startswith("/assets/"):
            fname = os.path.basename(urllib.parse.unquote(self.path[len("/assets/"):].split("?")[0]))
            fpath = os.path.join(ASSETS_DIR, fname)
            if fname and os.path.isfile(fpath):
                ctype, _ = mimetypes.guess_type(fpath)
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.end_headers()
                with open(fpath, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        elif self.path == "/app-icon.png":
            if os.path.isfile(APP_ICON_PNG):
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.end_headers()
                with open(APP_ICON_PNG, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def _is_local_origin_ok(self):
        host = (self.headers.get("Host") or "").lower()
        if host and not (host.startswith("127.0.0.1") or host.startswith("localhost")):
            return False
        origin = (self.headers.get("Origin") or "").lower()
        if origin and not (origin.startswith("http://127.0.0.1") or origin.startswith("http://localhost")):
            return False
        referer = (self.headers.get("Referer") or "").lower()
        if referer and not (referer.startswith("http://127.0.0.1") or referer.startswith("http://localhost")):
            return False
        return True

    def do_POST(self):
        if not self._is_local_origin_ok():
            self._send_json({"ok": False, "error": "Forbidden origin"}, 403)
            return
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        if self.path == "/api/toggle-blur":
            with state_lock:
                live_status["pauseOnBlur"] = not live_status["pauseOnBlur"]
            self._send_json({"ok": True})

        elif self.path == "/api/set-theme":
            theme = body.get("theme", "indigo")
            with state_lock:
                data = load_data()
                prev_theme = data.get("theme", "indigo")
                data["theme"] = theme
                save_data(data)
            apply_window_transparency(main_window, theme)
            needs_relaunch = (prev_theme == "transparent" or theme == "transparent") and (prev_theme != theme)
            self._send_json({"ok": True, "needsRelaunch": needs_relaunch})

        elif self.path == "/api/relaunch":
            self._send_json({"ok": True})
            def _do_relaunch():
                time.sleep(0.18)
                try:
                    remove_tray_icon()
                    if _http_server:
                        _http_server.shutdown()
                        _http_server.server_close()
                except Exception:
                    pass
                try:
                    if getattr(sys, "frozen", False):
                        subprocess.Popen([sys.executable], cwd=APP_DIR, close_fds=True)
                    else:
                        subprocess.Popen([sys.executable, os.path.abspath(__file__)], cwd=APP_DIR, close_fds=True)
                except Exception:
                    pass
                os._exit(0)
            threading.Thread(target=_do_relaunch, daemon=True).start()

        elif self.path == "/api/save-settings":
            patch = body.get("settings", {})
            startup_err = ""
            with state_lock:
                data = load_data()
                if isinstance(patch, dict):
                    for k, v in patch.items():
                        if k in data["settings"]:
                            data["settings"][k] = v
                    if "runOnStartup" in patch:
                        ok_st, err_st = set_windows_startup(bool(patch["runOnStartup"]))
                        if not ok_st:
                            startup_err = err_st
                    save_data(data)
            self._send_json({"ok": True, "settings": data["settings"], "warning": startup_err})

        elif self.path == "/api/quick-launch-pin":
            game_id = body.get("gameId", "").strip()
            mode = body.get("mode", "toggle")
            with state_lock:
                data = load_data()
                ql = data.setdefault("quickLaunch", [])
                if not any(g["id"] == game_id for g in data["games"]):
                    self._send_json({"ok": False})
                    return
                if mode == "add":
                    if game_id not in ql:
                        ql.append(game_id)
                    pinned = True
                elif mode == "remove":
                    data["quickLaunch"] = [x for x in ql if x != game_id]
                    pinned = False
                else:
                    if game_id in ql:
                        data["quickLaunch"] = [x for x in ql if x != game_id]
                        pinned = False
                    else:
                        ql.append(game_id)
                        pinned = True
                save_data(data)
            self._send_json({"ok": True, "pinned": pinned})

        elif self.path == "/api/quick-launch-reorder":
            with state_lock:
                data = load_data()
                ql = list(data.get("quickLaunch", []))
                if isinstance(body.get("order"), list):
                    valid = {g["id"] for g in data["games"]}
                    ql = [gid for gid in body["order"] if gid in valid]
                else:
                    gid = body.get("gameId", "")
                    direction = int(body.get("direction", 0))
                    if gid in ql and direction in (-1, 1):
                        idx = ql.index(gid)
                        nxt = idx + direction
                        if 0 <= nxt < len(ql):
                            push_undo("Reorder Quick Launch", data)
                            ql[idx], ql[nxt] = ql[nxt], ql[idx]
                data["quickLaunch"] = ql
                save_data(data)
            self._send_json({"ok": True, "quickLaunch": data["quickLaunch"]})

        elif self.path == "/api/bulk-action":
            action = body.get("action", "")
            game_ids = set(body.get("gameIds") or [])
            category = (body.get("category") or "").strip()
            bulk_genre = body.get("genre")
            bulk_args = body.get("launchArgs")
            with state_lock:
                data = load_data()
                push_undo(f"Bulk {action}", data)
                ql = data.setdefault("quickLaunch", [])
                if action == "pin":
                    for gid in body.get("gameIds") or []:
                        if any(g["id"] == gid for g in data["games"]) and gid not in ql:
                            ql.append(gid)
                elif action == "unpin":
                    data["quickLaunch"] = [x for x in ql if x not in game_ids]
                elif action == "add-category" and category:
                    if category not in data["collections"]:
                        data["collections"].append(category)
                    for g in data["games"]:
                        if g["id"] in game_ids and category not in g.setdefault("collections", []):
                            g["collections"].append(category)
                elif action == "move-category" and category:
                    if category not in data["collections"]:
                        data["collections"].append(category)
                    for g in data["games"]:
                        if g["id"] in game_ids:
                            g["collections"] = [category]
                elif action == "bulk-edit":
                    for g in data["games"]:
                        if g["id"] in game_ids:
                            if bulk_genre is not None and str(bulk_genre).strip():
                                g["genre"] = str(bulk_genre).strip()
                            if bulk_args is not None:
                                g["launchArgs"] = str(bulk_args).strip()
                elif action == "remove":
                    for gid in list(game_ids):
                        _remove_game_by_id(data, gid)
                save_data(data)
            self._send_json({"ok": True, "count": len(game_ids)})

        elif self.path == "/api/fetch-missing-metadata":
            updated = 0
            with state_lock:
                data = load_data()
                for g in data["games"]:
                    cur_logo = g.get("logoUrl") or ""
                    needs_logo = (not cur_logo) or ("/header.jpg" in cur_logo)
                    needs_banner = not g.get("bannerUrl")
                    needs_icon = not g.get("iconUrl")
                    needs_genre = not g.get("genre")
                    needs_notes = not (g.get("notes") or "").strip()
                    if needs_logo or needs_banner or needs_icon or needs_genre or needs_notes:
                        info = fetch_online_game_info(g["title"], include_notes=needs_notes)
                        changed = False
                        if info["logoUrl"] and (not cur_logo or ("/header.jpg" in cur_logo and "capsule_616x353" in info["logoUrl"])):
                            g["logoUrl"] = info["logoUrl"]
                            changed = True
                        if info["bannerUrl"] and needs_banner:
                            g["bannerUrl"] = info["bannerUrl"]
                            changed = True
                        if info["iconUrl"] and needs_icon:
                            g["iconUrl"] = info["iconUrl"]
                            changed = True
                        if info["genre"] and needs_genre:
                            g["genre"] = info["genre"]
                            changed = True
                        if info["notes"] and needs_notes:
                            g["notes"] = info["notes"]
                            changed = True
                        if changed:
                            updated += 1
                save_data(data)
            self._send_json({"ok": True, "updated": updated})

        elif self.path == "/api/scan-game-online":
            game_id = body.get("gameId", "").strip()
            update_art = bool(body.get("updateArt", True))
            update_notes = bool(body.get("updateNotes", True))
            with state_lock:
                data = load_data()
                if (data.get("settings") or {}).get("offlineMode"):
                    self._send_json({"ok": False, "offline": True, "error": "Offline Mode is enabled in Settings."})
                    return
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                info = fetch_online_game_info(g["title"], include_notes=update_notes)
                changed = False
                if update_art:
                    if info["logoUrl"]:
                        g["logoUrl"] = info["logoUrl"]
                        changed = True
                    if info["bannerUrl"]:
                        g["bannerUrl"] = info["bannerUrl"]
                        changed = True
                    if info["iconUrl"]:
                        g["iconUrl"] = info["iconUrl"]
                        changed = True
                    if info["genre"] and not g.get("genre"):
                        g["genre"] = info["genre"]
                        changed = True
                if update_notes and info["notes"]:
                    g["notes"] = info["notes"]
                    g.setdefault("noteTabs", {})["general"] = info["notes"]
                    changed = True
                if changed:
                    save_data(data)
            self._send_json({"ok": changed, "notes": g.get("notes", ""), "bannerUrl": g.get("bannerUrl", ""), "logoUrl": g.get("logoUrl", ""), "iconUrl": g.get("iconUrl", "")})

        elif self.path == "/api/clear-sessions":
            with state_lock:
                data = load_data()
                push_undo("Clear session history", data)
                data["sessions"] = []
                for g in data["games"]:
                    g["totalSeconds"] = 0
                    g["lastPlayed"] = ""
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/reset-data":
            with state_lock:
                data = load_data()
                push_undo("Reset library", data)
                data["games"] = []
                data["sessions"] = []
                data["quickLaunch"] = []
                data["settings"]["customBg"] = ""
                save_data(data)
                for exe_k in list(GAME_EXECUTABLES.keys()):
                    if exe_k not in DEFAULT_EXECUTABLES:
                        GAME_EXECUTABLES.pop(exe_k, None)
                save_executables(GAME_EXECUTABLES)
                live_status["activeGame"] = None
                live_status["activeExe"] = None
                live_status["isPaused"] = False
                live_status["currentSessionSeconds"] = 0
            self._send_json({"ok": True})

        elif self.path == "/api/save-game-extras":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                push_undo(f"Update {g.get('title', 'game')}", data)
                if "notes" in body:
                    g["notes"] = str(body.get("notes") or "")
                    g.setdefault("noteTabs", {})["general"] = g["notes"]
                if "noteTabs" in body and isinstance(body.get("noteTabs"), dict):
                    nt = g.setdefault("noteTabs", {})
                    for k in ("general", "builds", "tips", "story"):
                        if k in body["noteTabs"]:
                            nt[k] = str(body["noteTabs"][k] or "")
                    if "general" in body["noteTabs"]:
                        g["notes"] = nt["general"]
                if "achievements" in body and isinstance(body.get("achievements"), list):
                    g["achievements"] = body["achievements"]
                if "launchArgs" in body:
                    g["launchArgs"] = str(body.get("launchArgs") or "").strip()
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/open-folder":
            target_p = (body.get("path") or "").strip()
            if target_p and "://" not in target_p:
                folder = target_p if os.path.isdir(target_p) else os.path.dirname(target_p)
                if folder and os.path.isdir(folder):
                    try:
                        os.startfile(folder)
                        self._send_json({"ok": True})
                        return
                    except Exception as e:
                        self._send_json({"ok": False, "error": str(e)})
                        return
            self._send_json({"ok": False, "error": "Folder not found on disk"})

        elif self.path == "/api/import-library":
            mode = body.get("mode", "merge")
            picked = ""
            if main_window:
                res = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("JSON Backup (*.json)", "All Files (*.*)"),
                )
                if res and len(res) > 0:
                    picked = res[0]
            if not picked or not os.path.isfile(picked):
                self._send_json({"ok": False, "error": "No file selected"})
                return
            try:
                with open(picked, "r", encoding="utf-8") as f:
                    imp = json.load(f)
                if not isinstance(imp, dict) or not isinstance(imp.get("games"), list):
                    self._send_json({"ok": False, "error": "Invalid ChronoPlay backup JSON"})
                    return
                with state_lock:
                    data = load_data()
                    if mode == "replace":
                        data["games"] = []
                        data["sessions"] = []
                    existing_ids = {g["id"] for g in data["games"]}
                    existing_sess_ids = {s["id"] for s in data["sessions"]}
                    added_games = 0
                    for g in imp.get("games", []):
                        if not isinstance(g, dict) or not g.get("title"):
                            continue
                        g.setdefault("id", f"game_{uuid.uuid4().hex[:8]}")
                        g.setdefault("collections", [])
                        g.setdefault("configPaths", [])
                        g.setdefault("lastBackup", "")
                        g.setdefault("launchArgs", "")
                        g.setdefault("genre", "")
                        g.setdefault("iconUrl", "")
                        g.setdefault("logoUrl", "")
                        g.setdefault("bannerUrl", "")
                        g.setdefault("lastPlayed", "")
                        g.setdefault("notes", "")
                        g.setdefault("achievements", [])
                        g.setdefault("addedAt", "")
                        g.setdefault("totalSeconds", 0)
                        if g["id"] not in existing_ids:
                            data["games"].append(g)
                            existing_ids.add(g["id"])
                            added_games += 1
                        exe_n = (g.get("exeName") or "").strip().lower()
                        if exe_n:
                            GAME_EXECUTABLES[exe_n] = {"title": g["title"], "launchPath": g.get("launchPath", "")}
                    for s in imp.get("sessions", []):
                        if isinstance(s, dict) and s.get("id") and s["id"] not in existing_sess_ids:
                            data["sessions"].append(s)
                            existing_sess_ids.add(s["id"])
                    for c in imp.get("collections", []):
                        if isinstance(c, str) and c and c not in data["collections"]:
                            data["collections"].append(c)
                    save_executables(GAME_EXECUTABLES)
                    save_data(data)
                self._send_json({"ok": True, "addedGames": added_games, "totalGames": len(data["games"])})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})

        elif self.path == "/api/open-url":
            url = (body.get("url") or "").strip()
            if url == "https://github.com/KingPlutoRequiem":
                ok = webbrowser.open(url)
                self._send_json({"ok": bool(ok)})
            else:
                self._send_json({"ok": False, "error": "Invalid URL"})

        elif self.path == "/api/toggle-favorite":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False})
                    return
                cols = g.setdefault("collections", [])
                if "Favorites" in cols:
                    g["collections"] = [c for c in cols if c != "Favorites"]
                    fav = False
                else:
                    cols.append("Favorites")
                    if "Favorites" not in data["collections"]:
                        data["collections"].insert(0, "Favorites")
                    fav = True
                save_data(data)
            self._send_json({"ok": True, "favorite": fav})

        elif self.path == "/api/add-collection":
            name = body.get("name", "").strip()
            if name:
                with state_lock:
                    data = load_data()
                    if name not in data["collections"]:
                        data["collections"].append(name)
                        save_data(data)
            self._send_json({"ok": True, "name": name})

        elif self.path == "/api/delete-collection":
            name = body.get("name", "").strip()
            if name:
                with state_lock:
                    data = load_data()
                    data["collections"] = [c for c in data.get("collections", []) if c != name]
                    for g in data["games"]:
                        if name in (g.get("collections") or []):
                            g["collections"] = [c for c in g["collections"] if c != name]
                    save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/add-scan-folder":
            picked = ""
            if main_window:
                res = main_window.create_file_dialog(webview.FOLDER_DIALOG, allow_multiple=False)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                with state_lock:
                    data = load_data()
                    folders = data.setdefault("scanFolders", [])
                    if picked not in folders:
                        folders.append(picked)
                        save_data(data)
                self._send_json({"ok": True, "folder": picked})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/remove-scan-folder":
            folder = body.get("folder", "")
            with state_lock:
                data = load_data()
                data["scanFolders"] = [f for f in data.get("scanFolders", []) if f != folder]
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/auto-scan":
            with state_lock:
                data = load_data()
                result = scan_pc_for_games(data)
            self._send_json(result)

        elif self.path == "/api/browse-exe":
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Executable Files (*.exe)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected:
                exe_name = os.path.basename(selected).lower()
                raw_stem = os.path.splitext(os.path.basename(selected))[0]
                clean_title = raw_stem.replace("_", " ").replace("-", " ").title()
                self._send_json({"path": selected, "exe": exe_name, "suggestedTitle": clean_title})
            else:
                self._send_json({"path": ""})

        elif self.path == "/api/browse-image":
            kind = body.get("kind", "cover")
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Image Files (*.png;*.jpg;*.jpeg;*.webp;*.ico;*.bmp;*.gif)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected and os.path.isfile(selected):
                ext = os.path.splitext(selected)[1].lower() or ".png"
                safe_kind = kind if kind in ("icon", "cover", "bg") else "cover"
                fname = f"{safe_kind}_{uuid.uuid4().hex[:10]}{ext}"
                shutil.copy2(selected, os.path.join(ASSETS_DIR, fname))
                self._send_json({"ok": True, "url": f"/assets/{fname}"})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/fetch-cover":
            title = body.get("title", "").strip()
            if not title:
                self._send_json({"ok": False})
                return
            info = fetch_online_game_info(title, include_notes=True)
            ok = bool(info["logoUrl"] or info["bannerUrl"] or info["iconUrl"] or info["genre"] or info["notes"])
            self._send_json({
                "ok": ok,
                "logoUrl": info["logoUrl"],
                "bannerUrl": info["bannerUrl"],
                "iconUrl": info["iconUrl"],
                "genre": info["genre"],
                "notes": info["notes"],
            })

        elif self.path == "/api/locate-game":
            game_id = body.get("gameId", "").strip()
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Executable Files (*.exe)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected:
                exe_name = os.path.basename(selected).lower()
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if not g:
                        self._send_json({"ok": False, "error": "Game not found"})
                        return
                    old_exe = (g.get("exeName") or "").strip().lower()
                    g["launchPath"] = selected
                    g["exeName"] = exe_name
                    save_data(data)
                    if old_exe and old_exe != exe_name and not any((x.get("exeName") or "").strip().lower() == old_exe for x in data["games"]):
                        GAME_EXECUTABLES.pop(old_exe, None)
                    GAME_EXECUTABLES[exe_name] = {"title": g["title"], "launchPath": selected}
                    save_executables(GAME_EXECUTABLES)
                self._send_json({"ok": True, "path": selected, "exe": exe_name, "title": g["title"]})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/add-game":
            game_id = body.get("gameId") or None
            title = body.get("title", "").strip()
            exe = body.get("exe", "").strip().lower()
            launch_path = body.get("launchPath", "").strip()
            launch_args = body.get("launchArgs", "").strip()
            genre = body.get("genre", "").strip()
            logo_url = body.get("logoUrl", None)
            icon_url = body.get("iconUrl", None)
            banner_url = body.get("bannerUrl", None)
            collections = body.get("collections", [])
            if title and exe:
                if not exe.endswith(".exe"):
                    exe += ".exe"
                with state_lock:
                    data = load_data()
                    push_undo(f"Edit {title}" if game_id else f"Add {title}", data)
                    old_exe = ""
                    if game_id:
                        existing = next((x for x in data["games"] if x["id"] == game_id), None)
                        if existing:
                            old_exe = (existing.get("exeName") or "").strip().lower()
                    saved_game = get_or_create_game(
                        data,
                        title,
                        exe,
                        launch_path,
                        collections=collections,
                        launch_args=launch_args,
                        genre=genre,
                        logo_url=logo_url.strip() if isinstance(logo_url, str) else None,
                        icon_url=icon_url.strip() if isinstance(icon_url, str) else None,
                        banner_url=banner_url.strip() if isinstance(banner_url, str) else None,
                        game_id=game_id,
                    )
                    if old_exe and old_exe != exe and not any((x.get("exeName") or "").strip().lower() == old_exe for x in data["games"]):
                        GAME_EXECUTABLES.pop(old_exe, None)
                    GAME_EXECUTABLES[exe] = {"title": saved_game["title"], "launchPath": saved_game.get("launchPath", "")}
                    save_executables(GAME_EXECUTABLES)
                    if live_status.get("activeGame") and live_status["activeGame"].get("id") == saved_game["id"]:
                        live_status["activeGame"] = saved_game
            self._send_json({"ok": True})

        elif self.path == "/api/delete-game":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                push_undo("Remove game", data)
                target = _remove_game_by_id(data, game_id)
                if not target:
                    _undo_stack.pop()
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                save_data(data)
            self._send_json({"ok": True, "title": target.get("title", "Game")})

        elif self.path == "/api/launch":
            game_id = body.get("gameId", "")
            with state_lock:
                data = load_data()
                target_game = next((g for g in data["games"] if g["id"] == game_id), None)
                global_args = (data.get("settings") or {}).get("defaultLaunchArgs", "").strip()
            if not target_game:
                self._send_json({"ok": False, "error": "Game not found"})
                return
            combined_args = " ".join(x for x in [global_args, target_game.get("launchArgs", "").strip()] if x)
            ok, msg = launch_game_target(target_game.get("launchPath", ""), combined_args)
            self._send_json({"ok": ok, "title": target_game["title"], "error": msg})

        elif self.path == "/api/vault-pick":
            game_id = body.get("gameId", "")
            kind = body.get("kind", "file")
            picked = ""
            if main_window:
                mode = webview.FOLDER_DIALOG if kind == "folder" else webview.OPEN_DIALOG
                res = main_window.create_file_dialog(mode, allow_multiple=False)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if g and picked not in g["configPaths"]:
                        g["configPaths"].append(picked)
                        save_data(data)
                self._send_json({"ok": True})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/vault-remove":
            game_id = body.get("gameId", "")
            idx = int(body.get("index", -1))
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if g and 0 <= idx < len(g["configPaths"]):
                    g["configPaths"].pop(idx)
                    save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/vault-sync":
            game_id = body.get("gameId", "")
            action = body.get("action", "backup")
            backup_id = body.get("backupId", "")
            label = body.get("label", "")
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "message": "Game not found"})
                    return
                if action == "backup":
                    ok, msg = backup_game_configs(g, label=label)
                elif action == "delete-backup":
                    ok, msg = delete_game_backup(g, backup_id)
                else:
                    ok, msg = restore_game_configs(g, backup_id=backup_id)
                save_data(data)
            self._send_json({"ok": ok, "message": msg})

        elif self.path == "/api/undo":
            with state_lock:
                if not _undo_stack:
                    self._send_json({"ok": False, "error": "Nothing to undo"})
                    return
                snap = _undo_stack.pop()
                save_data(snap["data"])
                GAME_EXECUTABLES.clear()
                GAME_EXECUTABLES.update(snap["exes"])
                save_executables(GAME_EXECUTABLES)
            self._send_json({"ok": True, "label": snap["label"]})

        elif self.path == "/api/find-duplicates":
            with state_lock:
                data = load_data()
                games = data.get("games") or []
                buckets = {}
                for g in games:
                    key = _norm_title(g.get("title", "")) or _norm_path(g.get("launchPath", "")) or (g.get("exeName") or "").lower()
                    if not key:
                        continue
                    buckets.setdefault(key, []).append({
                        "id": g["id"],
                        "title": g.get("title", ""),
                        "exeName": g.get("exeName", ""),
                        "launchPath": g.get("launchPath", ""),
                        "totalSeconds": g.get("totalSeconds", 0),
                    })
                groups = [v for v in buckets.values() if len(v) > 1]
            self._send_json({"ok": True, "groups": groups})

        elif self.path == "/api/merge-duplicates":
            keep_id = (body.get("keepId") or "").strip()
            merge_ids = [x for x in (body.get("mergeIds") or []) if x and x != keep_id]
            with state_lock:
                data = load_data()
                keep = next((g for g in data["games"] if g["id"] == keep_id), None)
                if not keep or not merge_ids:
                    self._send_json({"ok": False, "error": "Invalid merge selection"})
                    return
                push_undo(f"Merge duplicates into {keep.get('title')}", data)
                for mid in merge_ids:
                    dup = next((g for g in data["games"] if g["id"] == mid), None)
                    if not dup:
                        continue
                    keep["totalSeconds"] = int(keep.get("totalSeconds") or 0) + int(dup.get("totalSeconds") or 0)
                    for c in dup.get("collections") or []:
                        if c not in keep.setdefault("collections", []):
                            keep["collections"].append(c)
                    for p_cfg in dup.get("configPaths") or []:
                        if p_cfg not in keep.setdefault("configPaths", []):
                            keep["configPaths"].append(p_cfg)
                    for mod in dup.get("modLinks") or []:
                        if mod not in keep.setdefault("modLinks", []):
                            keep["modLinks"].append(mod)
                    if not keep.get("notes") and dup.get("notes"):
                        keep["notes"] = dup["notes"]
                    for s in data.get("sessions") or []:
                        if s.get("gameId") == mid:
                            s["gameId"] = keep_id
                    _remove_game_by_id(data, mid)
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/mod-pick":
            kind = body.get("kind", "exe")
            picked = ""
            if main_window:
                mode = webview.FOLDER_DIALOG if kind == "folder" else webview.OPEN_DIALOG
                ft = None if kind == "folder" else ("Executables & Batch (*.exe;*.bat;*.cmd)", "All Files (*.*)")
                kwargs = {"allow_multiple": False}
                if ft:
                    kwargs["file_types"] = ft
                res = main_window.create_file_dialog(mode, **kwargs)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                name = os.path.splitext(os.path.basename(picked.rstrip("\\/")))[0] or "Mods"
                self._send_json({"ok": True, "path": picked, "suggestedName": name})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/mod-save":
            game_id = (body.get("gameId") or "").strip()
            action = body.get("action", "add")
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                mods = g.setdefault("modLinks", [])
                push_undo(f"Edit mod links ({g.get('title')})", data)
                if action == "add":
                    mods.append({
                        "id": f"mod_{uuid.uuid4().hex[:8]}",
                        "name": (body.get("name") or "Mod Shortcut").strip(),
                        "path": (body.get("path") or "").strip(),
                        "args": (body.get("args") or "").strip(),
                        "kind": (body.get("kind") or "exe").strip(),
                    })
                elif action == "delete":
                    mid = (body.get("modId") or "").strip()
                    g["modLinks"] = [m for m in mods if m.get("id") != mid]
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/mod-launch":
            game_id = (body.get("gameId") or "").strip()
            mod_id = (body.get("modId") or "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                mod = next((m for m in (g.get("modLinks") or []) if m.get("id") == mod_id), None) if g else None
            if not mod:
                self._send_json({"ok": False, "error": "Mod shortcut not found"})
                return
            target = (mod.get("path") or "").strip()
            kind = mod.get("kind", "exe")
            try:
                if kind == "url" or target.startswith(("http://", "https://", "nxm://")):
                    webbrowser.open(target)
                    self._send_json({"ok": True})
                elif kind == "folder" or os.path.isdir(target):
                    os.startfile(target)
                    self._send_json({"ok": True})
                else:
                    ok, msg = launch_game_target(target, mod.get("args", ""))
                    self._send_json({"ok": ok, "error": msg})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})

        elif self.path == "/api/export":
            fmt = body.get("format", "json")
            save_path = ""
            if main_window:
                prefix = "chronoplay_stats" if fmt == "html" else "chronoplay_export"
                default_name = f"{prefix}_{datetime.now().strftime('%Y%m%d')}.{fmt}"
                if fmt == "json":
                    ft = ("JSON Files (*.json)",)
                elif fmt == "html":
                    ft = ("Shareable Web Page (*.html)",)
                else:
                    ft = ("CSV Spreadsheet (*.csv)",)
                res = main_window.create_file_dialog(webview.SAVE_DIALOG, save_filename=default_name, file_types=ft)
                if res:
                    save_path = res[0] if isinstance(res, (list, tuple)) else res
            if save_path:
                with state_lock:
                    data = load_data()
                if fmt == "json":
                    with open(save_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)
                elif fmt == "html":
                    html_report = generate_shareable_stats_html(data)
                    with open(save_path, "w", encoding="utf-8") as f:
                        f.write(html_report)
                else:
                    game_lookup = {g["id"]: g["title"] for g in data["games"]}
                    with open(save_path, "w", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow(["Session ID", "Game Title", "Start Time (UTC)", "End Time (UTC)", "Duration (Seconds)", "Duration (Hours)"])
                        for s in data["sessions"]:
                            secs = s.get("durationSeconds", 0)
                            writer.writerow([
                                s.get("id", ""),
                                game_lookup.get(s.get("gameId"), "Unknown"),
                                s.get("startTime", ""),
                                s.get("endTime", ""),
                                secs,
                                round(secs / 3600, 3),
                            ])
                self._send_json({"ok": True, "path": save_path})
            else:
                self._send_json({"ok": False})

def _remove_game_by_id(data, game_id):
    target = next((g for g in data["games"] if g["id"] == game_id), None)
    if not target:
        return None
    data["games"] = [g for g in data["games"] if g["id"] != game_id]
    data["sessions"] = [s for s in data["sessions"] if s.get("gameId") != game_id]
    data["quickLaunch"] = [q for q in data.get("quickLaunch", []) if q != game_id]

    exe_name = (target.get("exeName") or "").strip().lower()
    if exe_name and not any((g.get("exeName") or "").strip().lower() == exe_name for g in data["games"]):
        if exe_name in GAME_EXECUTABLES:
            GAME_EXECUTABLES.pop(exe_name, None)
            save_executables(GAME_EXECUTABLES)

    custom_bg = (data.get("settings") or {}).get("customBg", "")
    for key in ("logoUrl", "iconUrl", "bannerUrl"):
        val = target.get(key) or ""
        if val.startswith("/assets/") and val != custom_bg:
            still_used = any((g.get("logoUrl") == val or g.get("iconUrl") == val or g.get("bannerUrl") == val) for g in data["games"])
            if not still_used:
                fpath = os.path.join(ASSETS_DIR, os.path.basename(val))
                if os.path.isfile(fpath):
                    try:
                        os.remove(fpath)
                    except Exception:
                        pass

    game_vault = os.path.join(VAULT_DIR, game_id)
    if os.path.exists(game_vault):
        shutil.rmtree(game_vault, ignore_errors=True)

    if live_status.get("activeGame") and live_status["activeGame"].get("id") == game_id:
        live_status["activeGame"] = None
        live_status["activeExe"] = None
        live_status["isPaused"] = False
        live_status["currentSessionSeconds"] = 0
    return target

def set_windows_startup(enabled):
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    cmd = f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(key, "ChronoPlay", 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, "ChronoPlay")
                except FileNotFoundError:
                    pass
        return True, ""
    except Exception as e:
        return False, str(e)

_tray_hwnd = None
_tray_thread = None
_force_exit = False
WM_TRAYICON = win32con.WM_USER + 20

def _tray_wnd_proc(hwnd, msg, wparam, lparam):
    if msg == WM_TRAYICON:
        if lparam in (win32con.WM_LBUTTONDBLCLK, win32con.WM_LBUTTONUP):
            if main_window:
                main_window.show()
                main_window.restore()
        elif lparam == win32con.WM_RBUTTONUP:
            menu = win32gui.CreatePopupMenu()
            win32gui.AppendMenu(menu, win32con.MF_STRING, 1001, "Open ChronoPlay")
            win32gui.AppendMenu(menu, win32con.MF_STRING, 1002, "Exit ChronoPlay")
            pos = win32gui.GetCursorPos()
            win32gui.SetForegroundWindow(hwnd)
            cmd = win32gui.TrackPopupMenu(
                menu,
                win32con.TPM_LEFTALIGN | win32con.TPM_RETURNCMD,
                pos[0],
                pos[1],
                0,
                hwnd,
                None,
            )
            win32gui.DestroyMenu(menu)
            if cmd == 1001 and main_window:
                main_window.show()
                main_window.restore()
            elif cmd == 1002:
                global _force_exit
                _force_exit = True
                remove_tray_icon()
                if main_window:
                    main_window.destroy()
                os._exit(0)
    elif msg == win32con.WM_DESTROY:
        remove_tray_icon()
    return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

def ensure_tray_icon():
    global _tray_hwnd, _tray_thread
    if _tray_hwnd:
        return
    def _run_tray():
        global _tray_hwnd
        try:
            wc = win32gui.WNDCLASS()
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = f"ChronoPlayTray_{uuid.uuid4().hex[:6]}"
            wc.lpfnWndProc = _tray_wnd_proc
            class_atom = win32gui.RegisterClass(wc)
            hwnd = win32gui.CreateWindow(class_atom, "ChronoPlayTray", 0, 0, 0, 0, 0, 0, 0, wc.hInstance, None)
            _tray_hwnd = hwnd
            if os.path.isfile(APP_ICON_ICO):
                hicon = win32gui.LoadImage(0, APP_ICON_ICO, win32con.IMAGE_ICON, 16, 16, win32con.LR_LOADFROMFILE)
            else:
                hicon = 0
            if not hicon:
                hicon = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
            win32gui.Shell_NotifyIcon(
                win32gui.NIM_ADD,
                (hwnd, 0, win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP, WM_TRAYICON, hicon, "ChronoPlay PC"),
            )
            win32gui.PumpMessages()
        except Exception:
            pass
    _tray_thread = threading.Thread(target=_run_tray, daemon=True)
    _tray_thread.start()

def remove_tray_icon():
    global _tray_hwnd
    if _tray_hwnd:
        try:
            win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (_tray_hwnd, 0))
            win32gui.DestroyWindow(_tray_hwnd)
        except Exception:
            pass
        _tray_hwnd = None

def on_dom_drop(event):
    files = (event.get("dataTransfer") or {}).get("files") or []
    added_titles = []
    for f in files:
        full_path = f.get("pywebviewFullPath") or ""
        if not full_path or not full_path.lower().endswith(".exe") or not os.path.isfile(full_path):
            continue
        exe_name = os.path.basename(full_path).lower()
        stem = os.path.splitext(os.path.basename(full_path))[0]
        clean_title = stem.replace("_", " ").replace("-", " ").title()
        with state_lock:
            GAME_EXECUTABLES[exe_name] = {"title": clean_title, "launchPath": full_path}
            save_executables(GAME_EXECUTABLES)
            data = load_data()
            get_or_create_game(data, clean_title, exe_name, full_path)
        added_titles.append(clean_title)
    if main_window and added_titles:
        msg = f"Added {', '.join(added_titles)}!"
        main_window.evaluate_js(f"showToast({json.dumps(msg)}); refresh();")
    elif main_window:
        main_window.evaluate_js("showToast('Drop a .exe file to add a game.');")

def on_window_closing():
    if _force_exit:
        remove_tray_icon()
        return True
    try:
        data = load_data()
        if (data.get("settings") or {}).get("minimizeToTray"):
            ensure_tray_icon()
            if main_window:
                main_window.hide()
            return False
    except Exception:
        pass
    remove_tray_icon()
    return True

class _DWM_MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]

class _ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint32),
        ("AnimationId", ctypes.c_int),
    ]

class _WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.POINTER(_ACCENT_POLICY)),
        ("SizeOfData", ctypes.c_size_t),
    ]

def apply_window_transparency(win, theme_name):
    """Toggle real Windows DWM Acrylic glass when using the transparent theme."""
    if not win or not getattr(win, "native", None):
        return
    try:
        form = win.native
        hwnd = int(form.Handle.ToInt32())
        is_trans = (theme_name == "transparent")
        dwmapi = ctypes.windll.dwmapi

        try:
            import clr
            clr.AddReference("System")
            clr.AddReference("System.Drawing")
            from System import Action
            import System.Drawing as SD

            def _set_bg():
                if is_trans:
                    form.BackColor = SD.Color.Black
                else:
                    hex_c = "#dde3ef" if theme_name == "iphone" else "#060913"
                    form.BackColor = SD.ColorTranslator.FromHtml(hex_c)

            if form.InvokeRequired:
                form.Invoke(Action(_set_bg))
            else:
                _set_bg()
        except Exception:
            pass

        dwmapi.DwmSetWindowAttribute(hwnd, 2, ctypes.byref(ctypes.c_int(2)), 4)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
        dark_val = 0 if theme_name == "iphone" else 1
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(dark_val)), 4)

        if is_trans:
            margins = _DWM_MARGINS(-1, -1, -1, -1)
            dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
            res = dwmapi.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(ctypes.c_int(3)), 4)
            if res != 0:
                accent = _ACCENT_POLICY(4, 2, 0x260C101C, 0)
                attr_data = _WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.pointer(accent), ctypes.sizeof(accent))
                ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(attr_data))
        else:
            dwmapi.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(ctypes.c_int(1)), 4)
            margins = _DWM_MARGINS(1, 1, 1, 1)
            dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
            try:
                accent = _ACCENT_POLICY(0, 0, 0, 0)
                attr_data = _WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.pointer(accent), ctypes.sizeof(accent))
                ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(attr_data))
            except Exception:
                pass
    except Exception:
        pass

def bind_window_events(win):
    try:
        win.events.closing += on_window_closing
        win.events.shown += lambda: apply_window_transparency(win, load_data().get("theme", "indigo"))
        win.dom.document.events.drop += DOMEventHandler(on_dom_drop, True, True)
        apply_window_transparency(win, load_data().get("theme", "indigo"))
    except Exception:
        pass

_http_server = None

def start_server():
    global _http_server
    HTTPServer.allow_reuse_address = True
    _http_server = HTTPServer(("127.0.0.1", PORT), RequestHandler)
    _http_server.serve_forever()

if __name__ == "__main__":
    threading.Thread(target=tracker_loop, daemon=True).start()
    threading.Thread(target=start_server, daemon=True).start()

    initial_theme = load_data().get("theme", "indigo")
    main_window = webview.create_window(
        "ChronoPlay PC — Launcher, Scanner & Tracker",
        f"http://127.0.0.1:{PORT}",
        width=1280,
        height=820,
        min_size=(960, 640),
        background_color="#060913",
        transparent=(initial_theme == "transparent"),
    )
    webview.start(
        bind_window_events,
        main_window,
        icon=APP_ICON_ICO if os.path.isfile(APP_ICON_ICO) else None,
    )
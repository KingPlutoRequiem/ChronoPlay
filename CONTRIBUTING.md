# Contributing to ChronoPlay PC

Thank you for your interest in contributing to **ChronoPlay PC**! Bug fixes, documentation improvements, metadata/scanner enhancements, and UI refinements are all welcome.

## Development Prerequisites

- **Operating System:** Windows 10 (64-bit) or Windows 11 (64-bit)
- **Python:** 3.10 or newer (CI builds on Python 3.12)
- **WebView2:** Microsoft Edge WebView2 Runtime (included by default on Windows 11)

## Getting Started Locally

1. Fork the repository and clone your fork locally.
2. Install dependencies into a virtual environment (recommended):
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Run ChronoPlay directly from source:
   ```powershell
   python game_tracker_daemon.py
   ```
   *(You can also double-click [start.bat](start.bat) when using your system Python environment.)*

## Building the Portable Executable

```powershell
python -m PyInstaller ChronoPlay.spec --noconfirm
```

The portable bundle is written to `dist\ChronoPlay\ChronoPlay.exe`.

## Checks Before Submitting a Pull Request

1. Verify Python syntax and warnings:
   ```powershell
   python -W default -m py_compile game_tracker_daemon.py
   ```
2. Test launching the app (or exercising modified backend endpoints cleanly against a temporary `DATA_FILE`).
3. Confirm `.gitignore` excludes personal user data (`chronoplay_pc_data.json`, `chronoplay_executables.json`, `chronoplay_meta_cache.json`, `config_vault/`, `game_assets/`, `custom_fonts/`, `build/`, `dist/`).

## Codebase Conventions

- Keep `HTML_PAGE` as a Python raw string (`r"""..."""`) so backslash escapes inside JavaScript regular expressions are preserved.
- Never hold `state_lock` across network calls (`requests`) or slow filesystem walks (`scan_pc_for_games`, `scan_library_storage`); snapshot inputs under the lock, run I/O unlocked, and merge cleanly under a brief lock.
- Keep inline `onclick="..."` handler names distinct from native `HTMLElement` / `Document` DOM methods (e.g., avoid `togglePopover`, `showPopover`, `focus`).
- Never hardcode or commit API keys, credentials, or user library data.
- Please adhere to our [Code of Conduct](CODE_OF_CONDUCT.md) and review [SECURITY.md](SECURITY.md) for security-sensitive changes.

## Reporting Bugs & Requesting Features

- **Bug Reports:** Use the **Bug Report** issue template in `.github/ISSUE_TEMPLATE/bug_report.yml` with Windows version, ChronoPlay version (`v2.7.0`), distribution type, and reproduction steps.
- **Feature Requests:** Use `.github/ISSUE_TEMPLATE/feature_request.yml` to describe the motivation and proposed behavior.

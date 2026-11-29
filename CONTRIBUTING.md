# Contributing to ChronoPlay PC

Thank you for helping improve **ChronoPlay PC**! Contributions of bug fixes, UI improvements, game scanner integrations, and documentation updates are welcome.

## Development Setup

ChronoPlay runs natively on **Windows 10 / 11** with Python 3.10+ and Microsoft Edge WebView2 Runtime.

1. Fork and clone the repository.
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the app directly from source:
   ```powershell
   python game_tracker_daemon.py
   ```
4. Check Python syntax before committing:
   ```powershell
   python -W default -m py_compile game_tracker_daemon.py
   ```

## Building a Portable Executable

```powershell
python -m PyInstaller ChronoPlay.spec --noconfirm
```

Outputs will be placed in `dist\ChronoPlay\ChronoPlay.exe`.

## Pull Request Guidelines

- Keep `HTML_PAGE` as a Python raw string (`r"""..."""`) so backslash escapes in JavaScript regexes remain intact.
- Never commit personal data files (`chronoplay_pc_data.json`, `chronoplay_executables.json`, `config_vault/`, `game_assets/`).
- Avoid adding external paid API keys or telemetry dependencies.
- Keep inline `onclick="..."` function names distinct from native `HTMLElement` / `Document` DOM methods (such as `togglePopover`, `showPopover`, `focus`, etc.).
- Summarize what you changed and how you tested it in your pull request description.

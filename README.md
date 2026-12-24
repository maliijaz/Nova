# Nova — a local, free virtual assistant

Nova is a Windows desktop assistant that runs entirely on your own PC. No API keys, no subscriptions, no cloud account — the LLM runs locally via [Ollama](https://ollama.com), GPU-accelerated on your NVIDIA card.

## What it can do
Nova has 56 tools across these areas — the model decides which to call from natural language, so you don't need to know exact commands:

- **Memory & notes**: remember facts about you, recall them later, a freeform journal.
- **Files & apps**: open apps/files/folders/URLs, create/read/append text files, list folder contents, find files in Desktop/Documents/Downloads.
- **Info & web**: live weather, air quality, web search, Wikipedia summaries, fetch & read a web page's text, news headlines, public holidays, translation.
- **Finance**: stock prices, crypto prices, currency conversion.
- **Fun/knowledge/creative**: jokes, quotes, advice, trivia questions, word synonyms, AI image generation.
- **Reminders & calendar**: natural-language reminders (with a real alarm tone) and a proper calendar for appointments — both deliver as real Windows notifications even if the window is closed to tray.
- **Communication**: send email (needs one-time setup — see below).
- **System control**: battery/CPU/RAM/disk status, volume, lock the PC, media play/pause/next/previous, open specific Settings pages, public IP/location, shutdown/restart/close-app/empty recycle bin — all destructive actions gated behind an explicit "yes" confirmation.
- **Utilities**: calculator, password/UUID/hash generation, dice/coin/random number, QR codes, world clock, distance between cities, clipboard read/write, screenshots.
- **Voice**: hold **F9** to talk, release to send; Nova speaks its reply back in a natural neural voice (edge-tts — needs internet to speak, everything else still works offline).
- **Chat history**: the ☰ button opens a sidebar of past conversations (auto-titled from your first message) — click one to revisit it, ✕ to delete it. **+ New Chat** starts a clean conversation without losing the old one.
- Lives in the system tray — closing the window just hides it; reminders keep firing in the background.

## Setup — one step
1. Clone this repo (or download it as a ZIP and extract it).
2. Double-click **`install.bat`**.

That's it. It installs Ollama if you don't have it, pulls the `qwen3:8b` model (~5GB, one-time), creates a Python virtual environment, installs all dependencies, generates the app icon, adds a **Nova** shortcut to your Desktop, sets Nova to auto-start on login, and launches it. Needs [Python 3.11+](https://python.org) installed first (check "Add to PATH" during its install) — the script tells you clearly if that's missing.

Re-running `install.bat` later is safe — it skips anything already set up and just makes sure everything's current.

The first voice command downloads the Whisper "small" speech model automatically (one-time, ~500MB).

### Starting Nova day to day
No need to run the installer or open a terminal again — the **Nova** shortcut on your Desktop launches it directly (no console window), and it also auto-starts silently in the tray whenever you log into Windows.

To turn off auto-start, delete the shortcut from `shell:startup` (Win+R → type `shell:startup` → Enter) — the Desktop shortcut still works for launching it manually.

<details>
<summary>Manual setup (if you'd rather not run install.bat)</summary>

```
ollama pull qwen3:8b
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

Run `powershell -ExecutionPolicy Bypass -File setup_shortcuts.ps1` afterward if you also want the Desktop/auto-start shortcuts.
</details>

### Enabling email (optional)
Ask Nova to send an email once and it will create `data/email_config.json`. Open that file and fill in:
- `sender_email` — your email address
- `app_password` — **not your normal password.** For Gmail: Google Account → Security → 2-Step Verification (must be on) → App passwords → generate one for "Mail". For Outlook/Yahoo, use their equivalent app-password setting.
- `smtp_server`/`smtp_port` — defaults are set for Gmail; change if using another provider (e.g. Outlook: `smtp.office365.com`).

This file is gitignored and never leaves your PC.

## Tests

```bash
pip install pytest requests
pytest
```

The tests cover the calculator, the confirmation step for destructive actions, and local storage.

## Notes
- Everything is free — no paid APIs or subscriptions anywhere in the stack; edge-tts and image generation are free with no signup, email just needs your own account's app password.
- Destructive actions (shutdown, restart, closing an app, emptying Recycle Bin) always ask for confirmation first.
- Conversation history, notes, and reminders persist in `data/assistant.db` (SQLite); calendar events in `data/nova_calendar.ics`, between restarts.

import os
import subprocess
import webbrowser
from pathlib import Path

OPEN_APP_SCHEMA = {
    "type": "function",
    "function": {
        "name": "open_app",
        "description": "Open an application, file, folder, or URL on the user's PC.",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "App name (e.g. 'notepad', 'chrome', 'calculator'), a file/folder path, or a URL.",
                }
            },
            "required": ["target"],
        },
    },
}

CREATE_TEXT_FILE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "create_text_file",
        "description": (
            "Create a new text file containing specific text content and save it to disk. "
            "Use this any time the user asks to write, note down, save, or put text into a new "
            "file, document, or notepad — never claim to have written or saved text without "
            "calling this tool first."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "File name, e.g. 'largest_cities.txt'. '.txt' is added if missing.",
                },
                "content": {
                    "type": "string",
                    "description": "The full text content to write into the file.",
                },
            },
            "required": ["filename", "content"],
        },
    },
}

FIND_FILE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "find_file",
        "description": "Search for a file by name in the user's Desktop, Documents, and Downloads folders.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Full or partial file name to search for.",
                }
            },
            "required": ["name"],
        },
    },
}

_APP_ALIASES = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "terminal": "wt.exe",
    "task manager": "taskmgr.exe",
    "control panel": "control.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "chrome": "chrome",
    "google chrome": "chrome",
    "edge": "msedge",
    "firefox": "firefox",
    "spotify": "spotify.exe",
    "vscode": "code",
    "vs code": "code",
    "visual studio code": "code",
}

_SEARCH_DIRS = [
    Path.home() / "Desktop",
    Path.home() / "Documents",
    Path.home() / "Downloads",
]

READ_FILE_CONTENT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "read_file_content",
        "description": "Read and return the text content of a file on disk (e.g. a .txt file, from a path returned by create_text_file or find_file).",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Full path to the file."}},
            "required": ["path"],
        },
    },
}

APPEND_TO_FILE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "append_to_file",
        "description": "Append text to the end of an existing text file on the Desktop.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "File name on the Desktop, e.g. 'notes.txt'."},
                "content": {"type": "string", "description": "Text to append."},
            },
            "required": ["filename", "content"],
        },
    },
}

LIST_FILES_SCHEMA = {
    "type": "function",
    "function": {
        "name": "list_files",
        "description": "List files in a named folder (desktop, documents, downloads) or a full path.",
        "parameters": {
            "type": "object",
            "properties": {
                "folder": {
                    "type": "string",
                    "description": "'desktop', 'documents', 'downloads', or a full folder path.",
                }
            },
            "required": ["folder"],
        },
    },
}

_FOLDER_ALIASES = {
    "desktop": Path.home() / "Desktop",
    "documents": Path.home() / "Documents",
    "my documents": Path.home() / "Documents",
    "downloads": Path.home() / "Downloads",
}


def open_app(target: str) -> str:
    target = target.strip()
    lowered = target.lower()

    if lowered.startswith(("http://", "https://", "www.")):
        url = target if lowered.startswith("http") else f"https://{target}"
        webbrowser.open(url)
        return f"Opening {url} in your browser."

    candidate_path = Path(target)
    if candidate_path.exists():
        os.startfile(candidate_path)
        return f"Opening {candidate_path}."

    command = _APP_ALIASES.get(lowered)
    if command is None and target.endswith(".exe"):
        command = target

    if command:
        try:
            subprocess.Popen(command, shell=True)
            return f"Opening {target}."
        except OSError as exc:
            return f"Couldn't open {target}: {exc}"

    try:
        os.startfile(target)
        return f"Opening {target}."
    except OSError:
        return f"I don't know how to open '{target}' yet."


def create_text_file(filename: str, content: str) -> str:
    filename = Path(filename.strip() or "note.txt").name
    if not filename.lower().endswith(".txt"):
        filename += ".txt"

    target_dir = Path.home() / "Desktop"
    target_dir.mkdir(parents=True, exist_ok=True)
    path = target_dir / filename
    path.write_text(content, encoding="utf-8")
    return f"Created {path}"


def read_file_content(path: str) -> str:
    p = Path(path.strip())
    if not p.exists() or not p.is_file():
        return f"File not found: {p}"
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"Couldn't read {p}: {exc}"
    if len(text) > 4000:
        text = text[:4000] + "\n... (truncated)"
    return text


def append_to_file(filename: str, content: str) -> str:
    filename = Path(filename.strip()).name
    if not filename.lower().endswith(".txt"):
        filename += ".txt"
    path = Path.home() / "Desktop" / filename
    if not path.exists():
        return f"File not found on Desktop: {filename}. Use create_text_file to make a new one."
    with open(path, "a", encoding="utf-8") as f:
        f.write(("\n" if path.stat().st_size else "") + content)
    return f"Appended to {path}"


def list_files(folder: str) -> str:
    key = folder.strip().lower()
    target = _FOLDER_ALIASES.get(key, Path(folder.strip()))
    if not target.exists() or not target.is_dir():
        return f"Folder not found: {folder}"

    entries = sorted(p.name for p in target.iterdir())[:50]
    if not entries:
        return f"{target} is empty."
    return f"Contents of {target}:\n" + "\n".join(f"- {e}" for e in entries)


def find_file(name: str) -> str:
    matches = []
    name_lower = name.lower()
    scanned = 0
    max_scanned = 5000

    for base_dir in _SEARCH_DIRS:
        if not base_dir.exists():
            continue
        for root, _dirs, files in os.walk(base_dir):
            for f in files:
                scanned += 1
                if name_lower in f.lower():
                    matches.append(str(Path(root) / f))
                if scanned >= max_scanned or len(matches) >= 8:
                    break
            if scanned >= max_scanned or len(matches) >= 8:
                break
        if scanned >= max_scanned or len(matches) >= 8:
            break

    if not matches:
        return f"No files matching '{name}' found in Desktop, Documents, or Downloads."

    listing = "\n".join(f"- {m}" for m in matches[:8])
    return f"Found these files matching '{name}':\n{listing}"

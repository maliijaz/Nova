from datetime import datetime
from pathlib import Path

ADD_JOURNAL_ENTRY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "add_journal_entry",
        "description": "Append a freeform timestamped entry to the user's personal journal (for thoughts/notes, not structured facts).",
        "parameters": {
            "type": "object",
            "properties": {"entry": {"type": "string"}},
            "required": ["entry"],
        },
    },
}

_JOURNAL_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "journal.txt"


def add_journal_entry(entry: str) -> str:
    _JOURNAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(_JOURNAL_PATH, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now():%Y-%m-%d %H:%M}] {entry}\n")
    return "Added to your journal."

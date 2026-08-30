import uuid
from datetime import datetime, timedelta
from pathlib import Path

import dateparser

ADD_EVENT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "add_calendar_event",
        "description": "Add an event to Nova's local calendar (separate from reminders — for appointments/meetings with a date/time and optional duration).",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "when": {"type": "string", "description": "Natural language date/time, e.g. 'tomorrow at 3pm'."},
                "duration_minutes": {"type": "integer", "description": "Event length in minutes, default 60."},
            },
            "required": ["title", "when"],
        },
    },
}

LIST_EVENTS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "list_calendar_events",
        "description": "List upcoming calendar events.",
        "parameters": {"type": "object", "properties": {}},
    },
}

DELETE_EVENT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "delete_calendar_event",
        "description": "Delete a calendar event by the title shown in list_calendar_events.",
        "parameters": {
            "type": "object",
            "properties": {"title": {"type": "string"}},
            "required": ["title"],
        },
    },
}

_ICS_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "nova_calendar.ics"


def _load_events() -> list[dict]:
    if not _ICS_PATH.exists():
        return []
    events = []
    current = {}
    for line in _ICS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line == "BEGIN:VEVENT":
            current = {}
        elif line.startswith("UID:"):
            current["uid"] = line[4:]
        elif line.startswith("SUMMARY:"):
            current["title"] = line[8:]
        elif line.startswith("DTSTART:"):
            current["start"] = datetime.strptime(line[8:], "%Y%m%dT%H%M%S")
        elif line.startswith("DTEND:"):
            current["end"] = datetime.strptime(line[6:], "%Y%m%dT%H%M%S")
        elif line == "END:VEVENT":
            events.append(current)
    return events


def _save_events(events: list[dict]) -> None:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Nova//EN"]
    for e in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{e['uid']}",
            f"SUMMARY:{e['title']}",
            f"DTSTART:{e['start'].strftime('%Y%m%dT%H%M%S')}",
            f"DTEND:{e['end'].strftime('%Y%m%dT%H%M%S')}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    _ICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    _ICS_PATH.write_text("\n".join(lines), encoding="utf-8")


def add_calendar_event(title: str, when: str, duration_minutes: int = 60) -> str:
    start = dateparser.parse(when, settings={"PREFER_DATES_FROM": "future"})
    if start is None:
        return f"I couldn't understand the time '{when}'."
    end = start + timedelta(minutes=duration_minutes or 60)

    events = _load_events()
    events.append({"uid": str(uuid.uuid4()), "title": title, "start": start, "end": end})
    events.sort(key=lambda e: e["start"])
    _save_events(events)

    return f"Added '{title}' to your calendar on {start.strftime('%a %b %d, %I:%M %p')}."


def list_calendar_events() -> str:
    events = [e for e in _load_events() if e["start"] >= datetime.now() - timedelta(hours=1)]
    events.sort(key=lambda e: e["start"])
    if not events:
        return "No upcoming calendar events."
    lines = [f"- {e['title']} — {e['start'].strftime('%a %b %d, %I:%M %p')}" for e in events]
    return "Upcoming events:\n" + "\n".join(lines)


def delete_calendar_event(title: str) -> str:
    events = _load_events()
    matching = [e for e in events if title.strip().lower() in e["title"].lower()]
    if not matching:
        return f"No event found matching '{title}'."
    remaining = [e for e in events if e not in matching]
    _save_events(remaining)
    return f"Deleted {len(matching)} event(s) matching '{title}'."

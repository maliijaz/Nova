from datetime import datetime

import dateparser

from assistant.storage import db

ADD_REMINDER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "add_reminder",
        "description": "Set a reminder for the user at a specific future time.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "What to remind the user about."},
                "when": {
                    "type": "string",
                    "description": "When to remind them, in natural language, e.g. 'in 20 minutes', 'tomorrow at 5pm', 'August 31 at 9am'.",
                },
            },
            "required": ["text", "when"],
        },
    },
}

LIST_REMINDERS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "list_reminders",
        "description": "List all pending (not yet fired) reminders.",
        "parameters": {"type": "object", "properties": {}},
    },
}

CANCEL_REMINDER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "cancel_reminder",
        "description": "Cancel a pending reminder by its id (get ids from list_reminders).",
        "parameters": {
            "type": "object",
            "properties": {
                "reminder_id": {"type": "integer", "description": "The id of the reminder to cancel."}
            },
            "required": ["reminder_id"],
        },
    },
}

# set by main.py at startup so this skill can schedule real jobs
_scheduler = None


def bind_scheduler(scheduler) -> None:
    global _scheduler
    _scheduler = scheduler


def add_reminder(text: str, when: str) -> str:
    due = dateparser.parse(
        when, settings={"PREFER_DATES_FROM": "future", "RELATIVE_BASE": datetime.now()}
    )
    if due is None:
        return f"I couldn't understand the time '{when}'. Try something like 'in 20 minutes' or 'tomorrow at 5pm'."
    if due <= datetime.now():
        return f"'{when}' resolved to a time in the past — please give a future time."

    reminder_id = db.add_reminder(text, due)

    if _scheduler is not None:
        from assistant.core.notifier import fire_reminder

        _scheduler.add_job(
            fire_reminder,
            "date",
            run_date=due,
            args=[reminder_id],
            id=f"reminder-{reminder_id}",
        )

    return f"Reminder set for {due.strftime('%a %b %d, %I:%M %p')}: {text}"


def list_reminders() -> str:
    pending = db.get_pending_reminders()
    if not pending:
        return "You have no pending reminders."
    lines = [
        f"- [{r['id']}] {r['text']} at {r['due_at']}" for r in pending
    ]
    return "Pending reminders:\n" + "\n".join(lines)


def cancel_reminder(reminder_id: int) -> str:
    if _scheduler is not None:
        job_id = f"reminder-{reminder_id}"
        try:
            _scheduler.remove_job(job_id)
        except Exception:
            pass
    db.mark_reminder_fired(reminder_id)
    return f"Cancelled reminder {reminder_id}."

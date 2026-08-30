from assistant.storage import db


def fire_reminder(reminder_id: int) -> None:
    pending = {r["id"]: r["text"] for r in db.get_pending_reminders()}
    text = pending.get(reminder_id)
    if text is None:
        return

    db.mark_reminder_fired(reminder_id)

    try:
        import winsound

        winsound.Beep(880, 200)
        winsound.Beep(1046, 250)
    except Exception:
        pass

    try:
        from win11toast import notify

        notify("Nova Reminder", text, duration="long")
    except Exception:
        print(f"[REMINDER] {text}")

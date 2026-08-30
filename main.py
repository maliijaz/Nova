from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from assistant.core.notifier import fire_reminder
from assistant.gui import app
from assistant.skills import reminder_skill
from assistant.storage import db


def _start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.start()
    reminder_skill.bind_scheduler(scheduler)

    for r in db.get_pending_reminders():
        due = datetime.fromisoformat(r["due_at"])
        if due <= datetime.now():
            fire_reminder(r["id"])
            continue
        scheduler.add_job(
            fire_reminder, "date", run_date=due, args=[r["id"]], id=f"reminder-{r['id']}"
        )

    return scheduler


if __name__ == "__main__":
    db.init_db()
    _start_scheduler()
    app.run()

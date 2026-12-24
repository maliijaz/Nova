from datetime import datetime, timedelta

import pytest

from assistant.core import confirm
from assistant.skills import utility_skill
from assistant.storage import db


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "assistant.db")
    db.init_db()


@pytest.mark.parametrize("expression,result", [
    ("(12 + 8) * 3 / 2", "30.0"),
    ("2 ** 10", "1024"),
    ("-7 // 2", "-4"),
])
def test_calculator(expression, result):
    assert utility_skill.calculate(expression).endswith(f"= {result}")


@pytest.mark.parametrize("expression", ["__import__('os').getcwd()", "open('x')", "1 / 0", "hello"])
def test_calculator_refuses_anything_but_arithmetic(expression):
    assert utility_skill.calculate(expression).startswith("Couldn't evaluate")


def test_hash_text():
    assert utility_skill.hash_text("abc", "md5") == "md5: 900150983cd24fb0d6963f7d28e17f72"
    assert "Unsupported" in utility_skill.hash_text("abc", "sha3")


def test_password_length_is_bounded():
    assert len(utility_skill.generate_password(1).split(": ", 1)[1]) == 4
    assert len(utility_skill.generate_password(999).split(": ", 1)[1]) == 128


@pytest.mark.parametrize("reply,runs", [("yes", True), ("Go ahead!", True), ("no", False), ("", False)])
def test_destructive_actions_run_only_after_a_yes(reply, runs):
    calls = []
    confirm.request("Shut down?", lambda: calls.append(1) or "done")
    assert confirm.has_pending()
    confirm.resolve(reply)
    assert bool(calls) is runs
    assert not confirm.has_pending()


def test_notes_can_be_searched(temp_db):
    db.add_note("Parking spot is B12")
    db.add_note("Buy milk")
    assert [n for n in db.search_notes("parking") if "B12" in n]
    assert len(db.get_all_notes()) == 2


def test_reminders_stop_pending_once_fired(temp_db):
    reminder_id = db.add_reminder("Stretch", datetime.now() + timedelta(hours=1))
    assert [r["text"] for r in db.get_pending_reminders()] == ["Stretch"]
    db.mark_reminder_fired(reminder_id)
    assert db.get_pending_reminders() == []


def test_chat_history_is_kept_per_session(temp_db):
    first, second = db.create_session(), db.create_session("Other")
    db.add_message(first, "user", "hello")
    assert [m["content"] for m in db.get_session_messages(first)] == ["hello"]
    assert db.get_session_messages(second) == []

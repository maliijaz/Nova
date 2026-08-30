_pending = None

_AFFIRMATIVE = {"yes", "y", "yeah", "yep", "confirm", "do it", "yes please", "go ahead", "sure"}


def request(prompt: str, action) -> str:
    global _pending
    _pending = {"action": action}
    return f"{prompt} (reply 'yes' to confirm, or anything else to cancel)"


def has_pending() -> bool:
    return _pending is not None


def resolve(user_text: str) -> str:
    global _pending
    pending = _pending
    _pending = None

    normalized = user_text.strip().lower().rstrip("!.")
    if normalized in _AFFIRMATIVE:
        return pending["action"]()
    return "Okay, cancelled."

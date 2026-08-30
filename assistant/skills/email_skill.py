import json
import smtplib
from email.mime.text import MIMEText
from pathlib import Path

SEND_EMAIL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "send_email",
        "description": "Send an email on the user's behalf.",
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address."},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    },
}

_CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "email_config.json"

_TEMPLATE = {
    "sender_email": "",
    "app_password": "",
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
}


def _ensure_template() -> None:
    if not _CONFIG_PATH.exists():
        _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        _CONFIG_PATH.write_text(json.dumps(_TEMPLATE, indent=2), encoding="utf-8")


def send_email(to: str, subject: str, body: str) -> str:
    _ensure_template()

    try:
        config = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        config = {}

    sender = config.get("sender_email", "").strip()
    password = config.get("app_password", "").strip()

    if not sender or not password:
        return (
            "Email isn't set up yet. Open "
            f"{_CONFIG_PATH} and fill in your sender_email and app_password "
            "(for Gmail: Google Account → Security → 2-Step Verification → App passwords), then try again."
        )

    smtp_server = config.get("smtp_server", "smtp.gmail.com")
    smtp_port = int(config.get("smtp_port", 587))

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to

    try:
        with smtplib.SMTP(smtp_server, smtp_port, timeout=15) as server:
            server.starttls()
            server.login(sender, password)
            server.sendmail(sender, [to], msg.as_string())
    except Exception as exc:
        return f"Couldn't send email: {exc}"

    return f"Email sent to {to}."

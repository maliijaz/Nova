import ast
import operator
from datetime import datetime
from pathlib import Path

import requests

CALCULATE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "Evaluate a plain arithmetic expression, e.g. '(12 + 8) * 3 / 2'.",
        "parameters": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    },
}

CONVERT_CURRENCY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "convert_currency",
        "description": "Convert an amount from one currency to another using live exchange rates.",
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "from_currency": {"type": "string", "description": "3-letter currency code, e.g. USD."},
                "to_currency": {"type": "string", "description": "3-letter currency code, e.g. PKR."},
            },
            "required": ["amount", "from_currency", "to_currency"],
        },
    },
}

CLIPBOARD_READ_SCHEMA = {
    "type": "function",
    "function": {
        "name": "clipboard_read",
        "description": "Read the current text content of the system clipboard.",
        "parameters": {"type": "object", "properties": {}},
    },
}

CLIPBOARD_WRITE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "clipboard_write",
        "description": "Copy text to the system clipboard.",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    },
}

TAKE_SCREENSHOT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "take_screenshot",
        "description": "Take a screenshot of the current screen and save it to disk.",
        "parameters": {"type": "object", "properties": {}},
    },
}

GENERATE_PASSWORD_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_password",
        "description": "Generate a random secure password.",
        "parameters": {
            "type": "object",
            "properties": {
                "length": {"type": "integer", "description": "Password length, default 16."},
                "symbols": {"type": "boolean", "description": "Include symbols, default true."},
            },
        },
    },
}

GENERATE_UUID_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_uuid",
        "description": "Generate a random UUID (unique identifier).",
        "parameters": {"type": "object", "properties": {}},
    },
}

HASH_TEXT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "hash_text",
        "description": "Compute a hash (md5, sha1, or sha256) of the given text.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "algorithm": {"type": "string", "enum": ["md5", "sha1", "sha256"]},
            },
            "required": ["text"],
        },
    },
}

ROLL_DICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "roll_dice",
        "description": "Roll one or more dice.",
        "parameters": {
            "type": "object",
            "properties": {
                "sides": {"type": "integer", "description": "Sides per die, default 6."},
                "count": {"type": "integer", "description": "Number of dice, default 1."},
            },
        },
    },
}

FLIP_COIN_SCHEMA = {
    "type": "function",
    "function": {
        "name": "flip_coin",
        "description": "Flip a coin, returns heads or tails.",
        "parameters": {"type": "object", "properties": {}},
    },
}

RANDOM_NUMBER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "random_number",
        "description": "Generate a random integer between min and max (inclusive).",
        "parameters": {
            "type": "object",
            "properties": {
                "minimum": {"type": "integer"},
                "maximum": {"type": "integer"},
            },
            "required": ["minimum", "maximum"],
        },
    },
}

GENERATE_QR_CODE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_qr_code",
        "description": "Generate a QR code image for text or a URL, saved to disk.",
        "parameters": {
            "type": "object",
            "properties": {"data": {"type": "string", "description": "Text or URL to encode."}},
            "required": ["data"],
        },
    },
}

WORLD_CLOCK_SCHEMA = {
    "type": "function",
    "function": {
        "name": "world_clock",
        "description": "Get the current date/time in a city or IANA timezone, e.g. 'Tokyo' or 'Asia/Tokyo'.",
        "parameters": {
            "type": "object",
            "properties": {"location": {"type": "string"}},
            "required": ["location"],
        },
    },
}

DISTANCE_BETWEEN_CITIES_SCHEMA = {
    "type": "function",
    "function": {
        "name": "distance_between_cities",
        "description": "Get the straight-line distance in kilometers between two cities.",
        "parameters": {
            "type": "object",
            "properties": {
                "city1": {"type": "string"},
                "city2": {"type": "string"},
            },
            "required": ["city1", "city2"],
        },
    },
}

_CITY_TIMEZONE_HINTS = {
    "tokyo": "Asia/Tokyo", "london": "Europe/London", "new york": "America/New_York",
    "los angeles": "America/Los_Angeles", "paris": "Europe/Paris", "berlin": "Europe/Berlin",
    "dubai": "Asia/Dubai", "karachi": "Asia/Karachi", "lahore": "Asia/Karachi",
    "islamabad": "Asia/Karachi", "delhi": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
    "beijing": "Asia/Shanghai", "shanghai": "Asia/Shanghai", "sydney": "Australia/Sydney",
    "moscow": "Europe/Moscow", "singapore": "Asia/Singapore", "toronto": "America/Toronto",
    "chicago": "America/Chicago", "san francisco": "America/Los_Angeles",
}

WIKIPEDIA_SUMMARY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "wikipedia_summary",
        "description": "Get a short factual summary of a topic from Wikipedia.",
        "parameters": {
            "type": "object",
            "properties": {"topic": {"type": "string"}},
            "required": ["topic"],
        },
    },
}

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_SCREENSHOT_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "screenshots"


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculate(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree.body)
        return f"{expression} = {result}"
    except Exception:
        return f"Couldn't evaluate '{expression}' — please give a plain arithmetic expression."


def convert_currency(amount: float, from_currency: str, to_currency: str) -> str:
    from_code = from_currency.upper()
    to_code = to_currency.upper()
    try:
        resp = requests.get(f"https://open.er-api.com/v6/latest/{from_code}", timeout=10).json()
        if resp.get("result") != "success":
            return f"Currency conversion failed: unknown currency code."
        rate = resp["rates"].get(to_code)
        if rate is None:
            return f"Currency conversion failed: unknown currency code '{to_code}'."
        result = round(amount * rate, 4)
        return f"{amount} {from_code} = {result} {to_code}"
    except Exception as exc:
        return f"Currency conversion failed: {exc}"


def clipboard_read() -> str:
    try:
        import pyperclip

        content = pyperclip.paste()
        return content if content else "Clipboard is empty."
    except Exception as exc:
        return f"Couldn't read clipboard: {exc}"


def clipboard_write(text: str) -> str:
    try:
        import pyperclip

        pyperclip.copy(text)
        return "Copied to clipboard."
    except Exception as exc:
        return f"Couldn't write to clipboard: {exc}"


def take_screenshot() -> str:
    try:
        from PIL import ImageGrab

        _SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = _SCREENSHOT_DIR / f"screenshot_{datetime.now():%Y%m%d_%H%M%S}.png"
        ImageGrab.grab().save(path)
        return f"Screenshot saved to {path}"
    except Exception as exc:
        return f"Couldn't take screenshot: {exc}"


def wikipedia_summary(topic: str) -> str:
    try:
        import wikipedia

        return wikipedia.summary(topic, sentences=3, auto_suggest=True)
    except Exception as exc:
        exc_name = type(exc).__name__
        if exc_name == "DisambiguationError":
            options = ", ".join(getattr(exc, "options", [])[:5])
            return f"'{topic}' is ambiguous. Did you mean: {options}?"
        if exc_name == "PageError":
            return f"No Wikipedia page found for '{topic}'."
        return f"Wikipedia lookup failed: {exc}"


def generate_password(length: int = 16, symbols: bool = True) -> str:
    import secrets
    import string

    length = max(4, min(int(length or 16), 128))
    alphabet = string.ascii_letters + string.digits
    if symbols:
        alphabet += "!@#$%^&*()-_=+"
    password = "".join(secrets.choice(alphabet) for _ in range(length))
    return f"Generated password: {password}"


def generate_uuid() -> str:
    import uuid

    return str(uuid.uuid4())


def hash_text(text: str, algorithm: str = "sha256") -> str:
    import hashlib

    algorithm = (algorithm or "sha256").lower()
    if algorithm not in ("md5", "sha1", "sha256"):
        return f"Unsupported algorithm '{algorithm}'. Use md5, sha1, or sha256."
    digest = hashlib.new(algorithm, text.encode("utf-8")).hexdigest()
    return f"{algorithm}: {digest}"


def roll_dice(sides: int = 6, count: int = 1) -> str:
    import random

    sides = max(2, min(int(sides or 6), 1000))
    count = max(1, min(int(count or 1), 20))
    rolls = [random.randint(1, sides) for _ in range(count)]
    total = sum(rolls)
    if count == 1:
        return f"Rolled a d{sides}: {rolls[0]}"
    return f"Rolled {count}d{sides}: {rolls} (total {total})"


def flip_coin() -> str:
    import random

    return random.choice(["Heads", "Tails"])


def random_number(minimum: int, maximum: int) -> str:
    import random

    lo, hi = int(minimum), int(maximum)
    if lo > hi:
        lo, hi = hi, lo
    return str(random.randint(lo, hi))


def generate_qr_code(data: str) -> str:
    try:
        import qrcode

        from datetime import datetime as _dt

        img = qrcode.make(data)
        out_dir = Path.home() / "Desktop"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"qrcode_{_dt.now():%Y%m%d_%H%M%S}.png"
        img.save(path)
        return f"QR code saved to {path}"
    except Exception as exc:
        return f"Couldn't generate QR code: {exc}"


def world_clock(location: str) -> str:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    key = location.strip().lower()
    tz_name = _CITY_TIMEZONE_HINTS.get(key, location.strip())

    try:
        now = datetime.now(ZoneInfo(tz_name))
    except ZoneInfoNotFoundError:
        return f"Unknown location/timezone '{location}'. Try a major city name or an IANA zone like 'Asia/Tokyo'."
    return f"Current time in {tz_name}: {now.strftime('%A, %B %d, %Y %I:%M %p')}"


def distance_between_cities(city1: str, city2: str) -> str:
    from math import asin, cos, radians, sin, sqrt

    from assistant.skills.weather_skill import geocode_city

    place1 = geocode_city(city1)
    place2 = geocode_city(city2)
    if place1 is None:
        return f"Couldn't find '{city1}'."
    if place2 is None:
        return f"Couldn't find '{city2}'."

    lat1, lon1 = radians(place1["latitude"]), radians(place1["longitude"])
    lat2, lon2 = radians(place2["latitude"]), radians(place2["longitude"])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    km = 2 * 6371 * asin(sqrt(a))

    name1 = place1.get("name", city1)
    name2 = place2.get("name", city2)
    return f"Distance between {name1} and {name2}: {km:.0f} km"

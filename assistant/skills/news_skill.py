import xml.etree.ElementTree as ET

import requests

GET_NEWS_HEADLINES_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_news_headlines",
        "description": "Get current top news headlines, optionally about a specific topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Optional topic/search term, e.g. 'technology' or 'Pakistan'. Leave empty for general top stories.",
                }
            },
        },
    },
}

GET_PUBLIC_HOLIDAYS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_public_holidays",
        "description": "Get public holidays for a country and year.",
        "parameters": {
            "type": "object",
            "properties": {
                "country_code": {
                    "type": "string",
                    "description": "2-letter ISO country code, e.g. 'US', 'PK', 'GB'.",
                },
                "year": {"type": "integer", "description": "Year, e.g. 2026. Defaults to current year."},
            },
            "required": ["country_code"],
        },
    },
}

TRANSLATE_TEXT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "translate_text",
        "description": "Translate text into another language.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "target_language": {
                    "type": "string",
                    "description": "Target language name or 2-letter code, e.g. 'Spanish' or 'es'.",
                },
                "source_language": {
                    "type": "string",
                    "description": "Source language code, default 'en' (auto-detect not guaranteed).",
                },
            },
            "required": ["text", "target_language"],
        },
    },
}

_LANG_CODES = {
    "english": "en", "spanish": "es", "french": "fr", "german": "de", "italian": "it",
    "portuguese": "pt", "urdu": "ur", "hindi": "hi", "arabic": "ar", "chinese": "zh",
    "japanese": "ja", "korean": "ko", "russian": "ru", "turkish": "tr", "dutch": "nl",
}


def get_news_headlines(topic: str = "") -> str:
    topic = (topic or "").strip()
    if topic:
        url = f"https://news.google.com/rss/search?q={requests.utils.quote(topic)}&hl=en-US&gl=US&ceid=US:en"
    else:
        url = "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"

    try:
        resp = requests.get(url, timeout=10)
        root = ET.fromstring(resp.content)
        titles = [item.find("title").text for item in root.findall(".//item")[:8]]
    except Exception as exc:
        return f"Couldn't fetch news: {exc}"

    if not titles:
        return "No headlines found."
    label = f"Top headlines for '{topic}'" if topic else "Top headlines"
    return f"{label}:\n" + "\n".join(f"- {t}" for t in titles)


def get_public_holidays(country_code: str, year: int = None) -> str:
    from datetime import datetime

    year = year or datetime.now().year
    code = country_code.strip().upper()
    try:
        resp = requests.get(
            f"https://date.nager.at/api/v3/publicholidays/{year}/{code}", timeout=10
        )
        if resp.status_code == 204 or not resp.content:
            return f"No holiday data available for country code '{code}' (not covered by this data source)."
        r = resp.json()
    except Exception as exc:
        return f"Couldn't fetch holidays: {exc}"

    if not r:
        return f"No holiday data found for '{code}' in {year}."
    lines = [f"- {h['date']}: {h['localName']}" for h in r[:15]]
    return f"Public holidays in {code} ({year}):\n" + "\n".join(lines)


def translate_text(text: str, target_language: str, source_language: str = "en") -> str:
    target_code = _LANG_CODES.get(target_language.strip().lower(), target_language.strip()[:2])
    source_code = _LANG_CODES.get((source_language or "en").strip().lower(), (source_language or "en")[:2])

    try:
        r = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text, "langpair": f"{source_code}|{target_code}"},
            timeout=10,
        ).json()
        translated = r["responseData"]["translatedText"]
        return translated
    except Exception as exc:
        return f"Translation failed: {exc}"

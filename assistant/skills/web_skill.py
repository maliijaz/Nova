import requests

FETCH_WEBPAGE_TEXT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "fetch_webpage_text",
        "description": "Fetch the readable text content of a web page, e.g. to summarize an article.",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
}

_HEADERS = {"User-Agent": "Mozilla/5.0"}


def fetch_webpage_text(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    try:
        resp = requests.get(url, headers=_HEADERS, timeout=15)
    except requests.RequestException as exc:
        return f"Couldn't fetch {url}: {exc}"

    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(resp.content, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = " ".join(soup.get_text(separator=" ").split())
    except Exception as exc:
        return f"Couldn't parse page content: {exc}"

    if len(text) > 6000:
        text = text[:6000] + "... (truncated)"
    return text or "The page had no readable text content."

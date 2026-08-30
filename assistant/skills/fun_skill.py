import requests

TELL_JOKE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "tell_joke",
        "description": "Tell a random, safe-for-work joke.",
        "parameters": {"type": "object", "properties": {}},
    },
}

GET_QUOTE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_quote",
        "description": "Get a random inspirational/famous quote.",
        "parameters": {"type": "object", "properties": {}},
    },
}

GET_ADVICE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_advice",
        "description": "Get a random short piece of life advice.",
        "parameters": {"type": "object", "properties": {}},
    },
}

TRIVIA_QUESTION_SCHEMA = {
    "type": "function",
    "function": {
        "name": "trivia_question",
        "description": "Get a random trivia question (with its answer) to quiz the user.",
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Optional topic hint, e.g. 'science', 'history', 'sports'.",
                }
            },
        },
    },
}

WORD_SYNONYMS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "word_synonyms",
        "description": "Get synonyms / closely related words for a given word.",
        "parameters": {
            "type": "object",
            "properties": {"word": {"type": "string"}},
            "required": ["word"],
        },
    },
}

_TRIVIA_CATEGORIES = {
    "general": 9, "books": 10, "film": 11, "music": 12, "science": 17,
    "computers": 18, "math": 19, "sports": 21, "geography": 22, "history": 23,
    "animals": 27,
}


def tell_joke() -> str:
    try:
        r = requests.get("https://v2.jokeapi.dev/joke/Any?safe-mode", timeout=10).json()
    except requests.RequestException as exc:
        return f"Couldn't fetch a joke: {exc}"

    if r.get("type") == "twopart":
        return f"{r['setup']} ... {r['delivery']}"
    return r.get("joke", "Couldn't find a joke right now.")


def get_quote() -> str:
    try:
        r = requests.get("https://zenquotes.io/api/random", timeout=10).json()
        item = r[0]
        return f'"{item["q"]}" — {item["a"]}'
    except Exception as exc:
        return f"Couldn't fetch a quote: {exc}"


def get_advice() -> str:
    try:
        r = requests.get("https://api.adviceslip.com/advice", timeout=10).json()
        return r["slip"]["advice"]
    except Exception as exc:
        return f"Couldn't fetch advice: {exc}"


def trivia_question(category: str = "") -> str:
    params = {"amount": 1}
    cat_id = _TRIVIA_CATEGORIES.get(category.strip().lower())
    if cat_id:
        params["category"] = cat_id

    try:
        r = requests.get("https://opentdb.com/api.php", params=params, timeout=10).json()
        q = r["results"][0]
    except Exception as exc:
        return f"Couldn't fetch a trivia question: {exc}"

    import html

    question = html.unescape(q["question"])
    answer = html.unescape(q["correct_answer"])
    return f"{question} (Answer: {answer})"


def word_synonyms(word: str) -> str:
    try:
        r = requests.get(
            "https://api.datamuse.com/words", params={"ml": word, "max": 8}, timeout=10
        ).json()
    except requests.RequestException as exc:
        return f"Couldn't fetch synonyms: {exc}"

    if not r:
        return f"No related words found for '{word}'."
    words = ", ".join(item["word"] for item in r)
    return f"Words related to '{word}': {words}"

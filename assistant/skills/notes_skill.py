from assistant.storage import db

REMEMBER_FACT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "remember_fact",
        "description": "Save a fact or preference about the user to long-term memory, to be recalled in future conversations.",
        "parameters": {
            "type": "object",
            "properties": {
                "fact": {
                    "type": "string",
                    "description": "The fact to remember, stated plainly, e.g. 'favorite color is blue'.",
                }
            },
            "required": ["fact"],
        },
    },
}

RECALL_FACTS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "recall_facts",
        "description": "List all facts/notes currently remembered about the user.",
        "parameters": {"type": "object", "properties": {}},
    },
}


def remember_fact(fact: str) -> str:
    fact = fact.strip().rstrip(".")
    existing = {n.lower() for n in db.get_all_notes()}
    if fact.lower() not in existing:
        db.add_note(fact)
    return f"Remembered: {fact}"


def recall_facts() -> str:
    notes = db.get_all_notes()
    if not notes:
        return "No facts remembered yet."
    return "\n".join(f"- {n}" for n in notes)

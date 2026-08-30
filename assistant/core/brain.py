import json
import time

from ollama import Client

from assistant.core import confirm
from assistant.core.tools import TOOL_FUNCTIONS, TOOLS
from assistant.storage import db

MODEL = "qwen3:8b"

SYSTEM_PROMPT = (
    "You are Nova, a helpful personal virtual assistant running locally on the user's PC. "
    "Be concise, friendly, and direct. Use the available tools whenever a request needs "
    "real information (weather, web search, files) or a real action on the PC (opening apps, "
    "remembering facts, writing/saving text to a file) rather than guessing or claiming you'll "
    "do it later — call the tool now. To put specific text into a new file, document, or "
    "notepad, you must call create_text_file with that exact content — never claim you wrote, "
    "saved, copied, or pasted something without actually calling the tool that does it. "
    "If a message contains multiple requests or chained steps (e.g. 'remember X and tell me Y', "
    "or 'create a file with X then open it'), call every tool needed to satisfy each part in "
    "order — e.g. after create_text_file, call open_app with the exact path it returned if the "
    "user asked to open/view the result. Never describe manual steps for the user to do "
    "something you have a tool for — just call the tool. Never say you did something without "
    "actually calling its tool. "
    "You may call multiple tools in one turn if the request needs it. If the user has shared "
    "personal notes/facts about themselves below, use them naturally when relevant."
)

MAX_TOOL_ROUNDS = 4
CALL_TIMEOUT = 120
OVERALL_DEADLINE = 240
NUM_CTX = 8192

_client = Client(timeout=CALL_TIMEOUT)


def _build_messages(session_id: int, user_text: str) -> list[dict]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    notes = db.get_all_notes()
    if notes:
        notes_block = "\n".join(f"- {n}" for n in notes)
        messages.append(
            {
                "role": "system",
                "content": f"Known facts/notes about the user:\n{notes_block}",
            }
        )

    messages.extend(db.get_session_messages(session_id, limit=12))
    messages.append({"role": "user", "content": user_text})
    return messages


def _run_tool_call(tool_call) -> dict:
    fn = tool_call["function"]
    name = fn["name"]
    args = fn.get("arguments") or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = {}

    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        result = f"Unknown tool: {name}"
    else:
        try:
            result = func(**args)
        except Exception as exc:
            result = f"Tool '{name}' failed: {exc}"

    return {"role": "tool", "content": str(result), "name": name}


def handle(session_id: int, user_text: str) -> str:
    if confirm.has_pending():
        reply = confirm.resolve(user_text)
        db.add_message(session_id, "user", user_text)
        db.add_message(session_id, "assistant", reply)
        return reply

    messages = _build_messages(session_id, user_text)
    start = time.monotonic()

    reply = ""
    try:
        for _ in range(MAX_TOOL_ROUNDS):
            if time.monotonic() - start > OVERALL_DEADLINE:
                reply = "That's taking too long — try breaking it into a simpler request."
                break

            response = _client.chat(
                model=MODEL, messages=messages, tools=TOOLS, options={"num_ctx": NUM_CTX}
            )
            message = response["message"]
            messages.append(message)

            tool_calls = message.get("tool_calls")
            if not tool_calls:
                reply = (message.get("content") or "").strip()
                break

            for tool_call in tool_calls:
                messages.append(_run_tool_call(tool_call))
        else:
            reply = "I'm having trouble finishing that request — too many steps needed."
    except Exception as exc:
        reply = f"(the local model didn't respond in time: {exc})"

    db.add_message(session_id, "user", user_text)
    db.add_message(session_id, "assistant", reply)
    return reply

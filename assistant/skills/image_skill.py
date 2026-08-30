from datetime import datetime
from pathlib import Path

import requests

GENERATE_IMAGE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "generate_image",
        "description": "Generate an image from a text description and save it to disk.",
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Description of the image to generate."}
            },
            "required": ["prompt"],
        },
    },
}


def generate_image(prompt: str) -> str:
    prompt = prompt.strip()
    try:
        url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(prompt)}"
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return f"Couldn't generate image: {exc}"

    out_dir = Path.home() / "Desktop"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"nova_image_{datetime.now():%Y%m%d_%H%M%S}.jpg"
    path.write_bytes(resp.content)
    return f"Image saved to {path}"

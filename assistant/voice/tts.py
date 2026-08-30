import asyncio
import tempfile
import threading
from pathlib import Path

VOICE = "en-US-AriaNeural"

_lock = threading.Lock()


def speak(text: str) -> None:
    if not text:
        return
    threading.Thread(target=_speak_sync, args=(text,), daemon=True).start()


async def _synthesize(text: str, path: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(path)


def _speak_sync(text: str) -> None:
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            tmp_path = f.name

        asyncio.run(_synthesize(text, tmp_path))

        import pygame

        with _lock:
            pygame.mixer.init()
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.wait(100)
            pygame.mixer.music.unload()
            pygame.mixer.quit()
    except Exception as exc:
        print(f"[TTS error] {exc}")
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)

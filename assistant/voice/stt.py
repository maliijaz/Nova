import numpy as np
import sounddevice as sd

_SAMPLE_RATE = 16000

_model = None
_device_used = None


def _load_model():
    global _model, _device_used
    if _model is not None:
        return _model

    from faster_whisper import WhisperModel

    try:
        _model = WhisperModel("small", device="cuda", compute_type="float16")
        _device_used = "cuda"
    except Exception:
        _model = WhisperModel("small", device="cpu", compute_type="int8")
        _device_used = "cpu"
    return _model


def device_used() -> str:
    return _device_used or "not loaded yet"


class Recorder:
    def __init__(self):
        self._frames = []
        self._stream = None

    def start(self) -> None:
        self._frames = []

        def _callback(indata, _frames, _time_info, _status):
            self._frames.append(indata.copy())

        self._stream = sd.InputStream(
            samplerate=_SAMPLE_RATE, channels=1, dtype="float32", callback=_callback
        )
        self._stream.start()

    def stop(self) -> np.ndarray:
        if self._stream is None:
            return np.zeros(0, dtype=np.float32)
        self._stream.stop()
        self._stream.close()
        self._stream = None
        if not self._frames:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(self._frames, axis=0).flatten()


def transcribe(audio: np.ndarray) -> str:
    if audio.size == 0:
        return ""
    model = _load_model()
    segments, _info = model.transcribe(audio, language="en")
    return " ".join(seg.text.strip() for seg in segments).strip()

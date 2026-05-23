# tts.py
import os
import re
import queue
import threading
import numpy as np
import sounddevice as sd
import soundfile as sf
import onnxruntime as rt
from kokoro_onnx import Kokoro

MODEL_DIR   = os.path.dirname(__file__)
MODEL_FILE  = os.path.join(MODEL_DIR, "kokoro-v1.0.onnx")
VOICES_FILE = os.path.join(MODEL_DIR, "voices-v1.0.bin")

DEFAULT_VOICE = "af_heart"
DEFAULT_SPEED = 0.92
SAMPLE_RATE   = 24000

# Filler phrases played immediately while the first sentence synthesises.
# Rotate through them so it doesn't feel repetitive.
_FILLERS = [
    "Let me think...",
    "One moment...",
    "Sure...",
    "Alright...",
]
_filler_index = 0

_kokoro: Kokoro | None = None
_filler_cache: dict[str, np.ndarray] = {}   # pre-synthesised filler audio

_SENTINEL = object()


def _make_session() -> rt.InferenceSession:
    """Create an ONNX session with CPU thread tuning."""
    opts = rt.SessionOptions()
    # Use all available cores for inference
    cpu_count = os.cpu_count() or 4
    opts.intra_op_num_threads = cpu_count
    opts.inter_op_num_threads = cpu_count
    opts.graph_optimization_level = rt.GraphOptimizationLevel.ORT_ENABLE_ALL
    return rt.InferenceSession(
        MODEL_FILE,
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )


def _get_kokoro() -> Kokoro:
    global _kokoro
    if _kokoro is None:
        print("Loading Kokoro TTS model...")
        session = _make_session()
        _kokoro = Kokoro.from_session(session, VOICES_FILE)
        print("TTS ready.")
    return _kokoro


def _synthesise(text: str, voice: str, speed: float) -> np.ndarray:
    samples, _ = _get_kokoro().create(text, voice=voice, speed=speed, lang="en-us")
    return samples.astype(np.float32)


def preload(voice: str = DEFAULT_VOICE, speed: float = DEFAULT_SPEED) -> None:
    """
    Load the model and warm it up with a silent synthesis pass.
    Also pre-synthesises all filler phrases so they play instantly.
    """
    kokoro = _get_kokoro()

    # Warm-up: the first ONNX inference is always slower due to kernel
    # compilation. Run it now at startup so the user never feels it.
    print("Warming up TTS engine...")
    _synthesise("Hello.", voice, speed)

    # Pre-synthesise fillers so they're ready instantly
    print("Pre-synthesising filler phrases...")
    for phrase in _FILLERS:
        _filler_cache[phrase] = _synthesise(phrase, voice, speed)

    print("TTS fully ready.\n")


def _play_array(stream: sd.OutputStream, audio: np.ndarray, block: int = 2048) -> None:
    """Write a float32 array into an open OutputStream in fixed-size blocks."""
    remaining = audio
    while len(remaining) > 0:
        chunk = remaining[:block].reshape(-1, 1)
        stream.write(chunk)
        remaining = remaining[block:]


def speak(text: str, voice: str = DEFAULT_VOICE, speed: float = DEFAULT_SPEED) -> None:
    """Synthesise and play a complete string. Used for short error messages."""
    if not text or not text.strip():
        return
    audio = _synthesise(text, voice, speed)
    sd.play(audio, samplerate=SAMPLE_RATE)
    sd.wait()


def speak_streaming(
    sentence_iterator,
    voice: str = DEFAULT_VOICE,
    speed: float = DEFAULT_SPEED,
) -> None:
    """
    Play a filler phrase immediately, then synthesise and play sentences
    from the iterator gaplessly as they arrive.

    Timeline:
      t=0       filler starts playing (~0.5s of audio)
      t=0       synthesis thread starts on sentence 1
      t~1.5s    sentence 1 synthesis done, queued
      t~0.5s    filler finishes, sentence 1 starts playing immediately
                (it's already in the queue)
      t~ongoing sentences play gaplessly, next always synthesising ahead
    """
    global _filler_index
    audio_q: queue.Queue = queue.Queue(maxsize=3)

    # ── Synthesis thread ───────────────────────────────────────────────────────
    def synthesise():
        for sentence in sentence_iterator:
            if not sentence.strip():
                continue
            audio_q.put(_synthesise(sentence, voice, speed))
        audio_q.put(_SENTINEL)

    threading.Thread(target=synthesise, daemon=True).start()

    # ── Gapless playback ───────────────────────────────────────────────────────
    with sd.OutputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:

        # Play filler immediately — buys time for sentence 1 to synthesise
        filler_text = _FILLERS[_filler_index % len(_FILLERS)]
        _filler_index += 1
        filler_audio = _filler_cache.get(filler_text)
        if filler_audio is not None:
            _play_array(stream, filler_audio)

        # Now drain the synthesis queue gaplessly
        pending = np.array([], dtype=np.float32)
        while True:
            if len(pending) == 0:
                item = audio_q.get()
                if item is _SENTINEL:
                    break
                pending = item
                continue

            chunk   = pending[:2048]
            pending = pending[2048:]
            stream.write(chunk.reshape(-1, 1))

            # Check for next chunk without blocking while we still have audio
            if len(pending) == 0:
                try:
                    item = audio_q.get_nowait()
                    if item is _SENTINEL:
                        break
                    pending = item
                except queue.Empty:
                    pass  # keep playing what we have, loop will block next iter

        if len(pending) > 0:
            _play_array(stream, pending)
# recorder.py
# Captures audio from the microphone, stopping automatically when the
# user pauses. Uses Silero VAD — no C++ build tools required.
#
# Returns a float32 numpy array at 16 kHz, ready for faster-whisper.

import numpy as np
import sounddevice as sd
from pysilero_vad import SileroVoiceActivityDetector

# ── Constants ──────────────────────────────────────────────────────────────────

SAMPLE_RATE = 16000  # Hz — required by Silero VAD and faster-whisper

# Silero VAD dictates its own chunk size; we query it rather than hardcode it
_vad = SileroVoiceActivityDetector()
CHUNK_SAMPLES = _vad.chunk_samples()   # typically 512 samples = 32 ms at 16 kHz
CHUNK_BYTES   = _vad.chunk_bytes()     # CHUNK_SAMPLES * 2 (16-bit)


# ── Public API ─────────────────────────────────────────────────────────────────

def record_until_pause(
    speech_threshold: float = 0.5,
    silence_duration_s: float = 1.2,
    max_duration_s: float = 60.0,
    pre_speech_buffer_s: float = 0.3,
) -> np.ndarray:
    """
    Record from the default microphone until the user stops speaking.

    Parameters
    ----------
    speech_threshold    : Silero confidence score (0–1) above which a chunk
                          is considered speech. 0.5 is a good default.
    silence_duration_s  : Seconds of silence after speech before stopping.
    max_duration_s      : Hard cut-off to avoid runaway recordings.
    pre_speech_buffer_s : Seconds of audio kept before speech begins,
                          so the first word isn't clipped.

    Returns
    -------
    float32 numpy array at SAMPLE_RATE Hz, or empty array if no speech found.
    """
    silence_chunks_needed = int(silence_duration_s * SAMPLE_RATE / CHUNK_SAMPLES)
    max_chunks            = int(max_duration_s     * SAMPLE_RATE / CHUNK_SAMPLES)
    pre_buffer_chunks     = int(pre_speech_buffer_s * SAMPLE_RATE / CHUNK_SAMPLES)

    print("🎙  Listening... (speak now, I'll stop when you pause)")

    all_chunks    = []
    speech_started = False
    silence_count  = 0

    with sd.RawInputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
        blocksize=CHUNK_SAMPLES,
    ) as stream:
        while len(all_chunks) < max_chunks:
            raw, _ = stream.read(CHUNK_SAMPLES)
            chunk_bytes = bytes(raw)
            all_chunks.append(chunk_bytes)

            confidence = _vad(chunk_bytes)
            is_speech  = confidence >= speech_threshold

            if is_speech:
                if not speech_started:
                    print("  ◉ Recording...")
                speech_started = True
                silence_count  = 0
            elif speech_started:
                silence_count += 1
                if silence_count >= silence_chunks_needed:
                    duration = len(all_chunks) * CHUNK_SAMPLES / SAMPLE_RATE
                    print(f"  ✓ Pause detected — {duration:.1f}s recorded")
                    break

    if not speech_started:
        print("  ⚠  No speech detected.")
        return np.array([], dtype=np.float32)

    # Find where speech first started and keep a short buffer before it
    speech_start = _find_speech_start(all_chunks, speech_threshold)
    start_idx    = max(0, speech_start - pre_buffer_chunks)
    trimmed      = all_chunks[start_idx:]

    # Convert int16 bytes → float32
    pcm = np.frombuffer(b"".join(trimmed), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


# ── Internal helpers ───────────────────────────────────────────────────────────

def _find_speech_start(chunks: list[bytes], threshold: float) -> int:
    """Return the index of the first chunk classified as speech."""
    for i, chunk in enumerate(chunks):
        if _vad(chunk) >= threshold:
            return i
    return 0
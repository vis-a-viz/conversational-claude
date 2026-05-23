# test_audio_pipeline.py
# Tests: local STT with faster-whisper → Claude Haiku → printed response
#
# Setup (run once):
#   pip install faster-whisper anthropic sounddevice numpy scipy
#
# Usage:
#   python test_audio_pipeline.py path\to\your_audio.wav
#   python test_audio_pipeline.py          (records 5 seconds from mic)

import sys
import time
import numpy as np
import anthropic
import json
from pathlib import Path
from faster_whisper import WhisperModel

# ── Configuration ──────────────────────────────────────────────────────────────

WHISPER_MODEL_SIZE = "small"   # Options: tiny, base, small, medium
                               # 'base' is a good starting point: fast, accurate enough
                               # Download happens once on first run (~150 MB for base)

SYSTEM_PROMPT = (
    "You are a warm, patient assistant helping an elderly woman who has limited vision. "
    "Keep your answers clear, concise, and spoken in plain language. "
    "Avoid bullet points, markdown, or lists — speak as you would in conversation."
)

# ── Load models ────────────────────────────────────────────────────────────────

print(f"Loading Whisper '{WHISPER_MODEL_SIZE}' model (downloads on first run)...")
whisper = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
print("Whisper ready.\n")

anthropic_key = json.loads((Path(__file__).parent / "secrets.json").read_text())["anthropic-api-key"]
claude = anthropic.Anthropic(api_key=anthropic_key)  # reads ANTHROPIC_API_KEY from environment

# ── Audio helpers ──────────────────────────────────────────────────────────────

def record_from_mic(duration_seconds=5, sample_rate=16000):
    """Record from the default microphone and return a float32 numpy array."""
    import sounddevice as sd
    print(f"🎙  Recording for {duration_seconds} seconds... speak now!")
    audio = sd.rec(
        int(duration_seconds * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
    )
    sd.wait()
    print("Recording complete.\n")
    return audio.flatten(), sample_rate


def load_wav(path):
    """Load a WAV file and return (float32 numpy array, sample_rate)."""
    from scipy.io import wavfile
    rate, data = wavfile.read(path)
    if data.dtype == np.int16:
        data = data.astype(np.float32) / 32768.0
    elif data.dtype == np.int32:
        data = data.astype(np.float32) / 2147483648.0
    if data.ndim > 1:
        data = data.mean(axis=1)  # stereo → mono
    return data, rate


# ── Core pipeline ──────────────────────────────────────────────────────────────

def transcribe(audio_array, sample_rate):
    """Run faster-whisper on a float32 numpy array."""
    print("Transcribing...")
    t0 = time.time()

    # faster-whisper accepts numpy arrays directly
    segments, info = whisper.transcribe(
        audio_array,
        language="en",
        beam_size=5,
        vad_filter=True,           # skips silent gaps automatically
        vad_parameters=dict(min_silence_duration_ms=500),
    )
    transcript = " ".join(seg.text.strip() for seg in segments)
    elapsed = time.time() - t0

    print(f"Transcription ({elapsed:.1f}s): \"{transcript}\"\n")
    return transcript


def ask_claude(transcript):
    """Send transcript to Claude Haiku and return the response text."""
    if not transcript.strip():
        return "I didn't catch any speech in that recording."

    print("Sending to Claude Haiku...")
    t0 = time.time()

    response = claude.messages.create(
        model="claude-haiku-4-5",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": transcript}],
    )
    text = response.content[0].text
    elapsed = time.time() - t0

    print(f"Claude responded ({elapsed:.1f}s):\n")
    print(f"  {text}\n")
    return text


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Load from file
        wav_path = sys.argv[1]
        print(f"Loading audio from: {wav_path}\n")
        audio, rate = load_wav(wav_path)
    else:
        # Record from mic
        audio, rate = record_from_mic(duration_seconds=5)

    transcript = transcribe(audio, rate)
    response   = ask_claude(transcript)

    print("─" * 60)
    print("Pipeline test complete.")
    print(f"  You said : {transcript}")
    print(f"  Claude   : {response}")
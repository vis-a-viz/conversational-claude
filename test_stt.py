# test_kokoro.py
# Auditions several Kokoro voices so you can pick the best one.
#
# Requirements in same directory:
#   kokoro-v1.0.onnx
#   voices-v1.0.bin
#
# pip install kokoro-onnx sounddevice soundfile numpy
#
# Usage:
#   python test_kokoro.py                   (plays all voices)
#   python test_kokoro.py --voice af_heart  (single voice)
#   python test_kokoro.py --speed 0.85      (slower, clearer)

import argparse
import time
import numpy as np
import sounddevice as sd
import soundfile as sf
from kokoro_onnx import Kokoro

# ── Config ─────────────────────────────────────────────────────────────────────

MODEL_FILE  = "kokoro-v1.0.onnx"
VOICES_FILE = "voices-v1.0.bin"

TEST_TEXT = (
    "Hello! I'm your assistant. I'm here to help you with anything you need. "
    "Just speak to me and I'll do my best to answer your questions clearly."
)

# (voice_id, friendly label)
VOICES = [
    ("af_heart",   "American female – Heart (warm)"),
    ("af_sarah",   "American female – Sarah (natural)"),
    ("af_nicole",  "American female – Nicole (soft)"),
    ("am_michael", "American male   – Michael"),
    ("bf_emma",    "British female  – Emma"),
    ("bm_george",  "British male    – George"),
]

SAMPLE_RATE = 24000  # Kokoro always outputs 24 kHz

# ── Core ───────────────────────────────────────────────────────────────────────

def speak(kokoro, text, voice, speed=0.95):
    """Synthesise text, play it, and save a WAV file."""
    t0 = time.time()
    samples, rate = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
    elapsed = time.time() - t0
    duration = len(samples) / rate

    filename = f"kokoro_{voice}.wav"
    sf.write(filename, samples, rate)

    print(f"  Generated {duration:.1f}s of audio in {elapsed:.1f}s → {filename}")
    print("  Playing...")
    sd.play(samples, samplerate=rate)
    sd.wait()

# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default=None,
                        help="Single voice ID to test, e.g. af_heart")
    parser.add_argument("--speed", type=float, default=0.95,
                        help="Speed multiplier. Try 0.85 for clearer, slower speech.")
    args = parser.parse_args()

    print(f"Loading Kokoro ONNX model...")
    kokoro = Kokoro(MODEL_FILE, VOICES_FILE)
    print(f"Model ready. Speed: {args.speed}x\n")

    voices_to_test = (
        [(args.voice, next((l for v, l in VOICES if v == args.voice), args.voice))]
        if args.voice else VOICES
    )

    for voice_id, label in voices_to_test:
        print(f"{'─'*55}")
        print(f"Voice: {label}")
        speak(kokoro, TEST_TEXT, voice=voice_id, speed=args.speed)
        print()
        time.sleep(0.3)

    print("─" * 55)
    print("Done. WAV files saved in current directory.")
    print("\nTip — replay any saved file:")
    print("  python -c \"import sounddevice as sd, soundfile as sf; "
          "d,r=sf.read('kokoro_af_heart.wav'); sd.play(d,r); sd.wait()\"")

if __name__ == "__main__":
    main()
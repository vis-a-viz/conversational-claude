# test_voice_pipeline.py
import re
import numpy as np
import anthropic
from faster_whisper import WhisperModel

from recorder import record_until_pause
from tts import speak, speak_streaming, preload
from secret_loader import get as get_secret

# ── Config ─────────────────────────────────────────────────────────────────────

WHISPER_MODEL_SIZE = "small"

SYSTEM_PROMPT = (
    "You are a warm, patient assistant helping an elderly woman who has limited vision. "
    "Keep answers concise and conversational — two or three sentences at most unless "
    "more detail is clearly needed. Avoid markdown, bullet points, and lists. "
    "Speak as you would in a friendly phone call."
)

# ── Startup ────────────────────────────────────────────────────────────────────

print(f"Loading Whisper '{WHISPER_MODEL_SIZE}' model...")
whisper = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
print("Whisper ready.\n")

preload()

claude = anthropic.Anthropic(api_key=get_secret("anthropic-api-key"))

# ── Pipeline steps ─────────────────────────────────────────────────────────────

def transcribe(audio: np.ndarray) -> str:
    if audio.size == 0:
        return ""
    segments, _ = whisper.transcribe(
        audio,
        language="en",
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(
            min_silence_duration_ms=300,
            threshold=0.3,
            min_speech_duration_ms=100,
        ),
    )
    return " ".join(seg.text.strip() for seg in segments).strip()


_SENTENCE_END = re.compile(r'(?<=[.!?])\s+')

def stream_sentences(transcript: str):
    """
    Stream Claude's response and yield complete sentences as they arrive.
    Buffers the incoming token stream and emits a sentence each time a
    sentence-ending punctuation mark is followed by whitespace.
    """
    buffer = ""

    with claude.messages.stream(
        model="claude-haiku-4-5",
        max_tokens=512,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": transcript}],
    ) as stream:
        for token in stream.text_stream:
            buffer += token
            # Emit any complete sentences sitting in the buffer
            parts = _SENTENCE_END.split(buffer)
            # Everything except the last element is a complete sentence
            for sentence in parts[:-1]:
                if sentence.strip():
                    print(f"  ▸ {sentence.strip()}")
                    yield sentence.strip()
            buffer = parts[-1]   # keep the incomplete tail

    # Emit whatever is left (response didn't end with punctuation)
    if buffer.strip():
        print(f"  ▸ {buffer.strip()}")
        yield buffer.strip()


# ── Main loop ──────────────────────────────────────────────────────────────────

def run():
    print("=" * 55)
    print("Voice pipeline ready. Speak after the prompt.")
    print("Press Ctrl+C to exit.\n")

    turn = 0
    while True:
        turn += 1
        print(f"── Turn {turn} " + "─" * 40)

        audio = record_until_pause(speech_threshold=0.5, silence_duration_s=1.2)
        if audio.size == 0:
            speak("Sorry, I didn't hear anything. Please try again.")
            continue

        transcript = transcribe(audio)
        if not transcript:
            speak("I'm sorry, I couldn't make out what you said. Could you try again?")
            continue

        print(f"  You said : \"{transcript}\"")
        print("  Claude   :")

        speak_streaming(stream_sentences(transcript))
        print()


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("\nGoodbye!")
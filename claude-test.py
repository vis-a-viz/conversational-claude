import anthropic
import json
from pathlib import Path

anthropic_key = json.loads((Path(__file__).parent / "secrets.json").read_text())["anthropic-api-key"]

client = anthropic.Anthropic(api_key=anthropic_key)  # picks up ANTHROPIC_API_KEY automatically

response = client.messages.create(
    model="claude-haiku-4-5",
    max_tokens=256,
    system="You are a helpful assistant for an elderly woman. Speak clearly and warmly.",
    messages=[
        {"role": "user", "content": "What's a good breakfast for a cold morning?"}
    ]
)

print(response.content[0].text)
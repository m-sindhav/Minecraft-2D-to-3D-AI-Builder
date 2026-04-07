import os
import json
import re
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """
Improve a Minecraft structure.

- Keep same block types
- Remove floating blocks
- Smooth structure
- Make walls/roofs coherent
- Return ONLY valid JSON
"""


def extract_json(text):
    text = text.replace("```", "")
    match = re.search(r'\{[\s\S]*\}', text)

    if not match:
        return None

    try:
        return json.loads(match.group(0))
    except:
        return None


def call_analyzer(data):
    try:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=3000,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": json.dumps(data)
            }]
        )

        text = response.content[0].text
        parsed = extract_json(text)

        if parsed and "blocks" in parsed:
            return {"type": "complete", "data": parsed}

        return {"type": "error", "data": text}

    except Exception as e:
        return {"type": "error", "data": str(e)}
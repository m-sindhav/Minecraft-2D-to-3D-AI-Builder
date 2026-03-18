import base64
import os

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """
You are a Minecraft building assistant.

Analyze the image and convert it into a Minecraft block schematic.

Return ONLY valid JSON in this format:

{
  "schematic_name": "name_of_structure",
  "blocks": [
    {"block_type": "oak_planks", "x": 0, "y": 0, "z": 0},
    {"block_type": "glass", "x": 1, "y": 1, "z": 0}
  ]
}

Rules:
- Only output JSON
- Use valid Minecraft block names
- Coordinates should start near (0,0,0)
"""


def call_analyzer(uploaded_file, resized_bytes):

    image_base64 = base64.b64encode(resized_bytes.read()).decode("utf-8")

    prompt = "Generate a Minecraft build plan for this image."

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/webp",
                            "data": image_base64,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )

    json_str = response.content[0].text.strip()

    return json_str
import base64
import os
import json

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """
You are a Minecraft building assistant.

Analyze the image and convert it into a detailed Minecraft block schematic.

IMPORTANT:
- Treat the image as a pixel grid.
- Preserve the overall structure of the subject.
- Use consistent block types for similar colors.
- Avoid random block noise.
- Keep surfaces coherent when possible.

DEPTH USAGE:
- You may receive a 16x16 depth grid and a natural-language depth-zone summary.
- Use this depth information to reason about structure in the z-axis.
- Lower z values should be used for closer/front features.
- Higher z values should be used for farther/back features.
- Use depth to make the build more 3D, not flat.

Examples of good depth use:
- Front steps at lower z
- Front wall at medium z
- Recessed windows slightly deeper than the wall
- Back wall at higher z
- Roof overhangs protruding appropriately

Return ONLY valid JSON in this format:

{
  "schematic_name": "name_of_structure",
  "blocks": [
    {"block_type": "oak_planks", "x": 0, "y": 0, "z": 0}
  ]
}

Rules:
- Only output valid JSON
- Use valid Minecraft block names
- x = horizontal position
- y = vertical position
- z = depth from camera
- Coordinates should start near (0,0,0)
"""


def call_analyzer(uploaded_file, resized_bytes, depth_str=None, depth_zones=None, max_z=10):
    resized_bytes.seek(0)
    image_base64 = base64.b64encode(resized_bytes.read()).decode("utf-8")

    prompt = (
        "Generate a detailed Minecraft build plan from the image. "
        "Use coherent surfaces and meaningful structure."
    )

    if depth_str:
        prompt += f"""

Depth Grid (16x16):
{depth_str}

Use this depth grid to reason about vertical structure, height changes,
and relative block placement as distance from the camera.
The higher the value, the more blocks away that block should be placed.
Keep z values within 0 to {max_z}.
"""

    if depth_zones:
        prompt += f"""

Depth Zones:
{depth_zones}
"""

    message = ""
    buffer = ""

    with client.messages.stream(
        model="claude-sonnet-4-5",
        max_tokens=7000,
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
    ) as stream:
        for event in stream:
            if event.type == "content_block_delta" and event.delta.type == "text_delta":
                text = event.delta.text
                message += text
                buffer += text

                while True:
                    start = buffer.find('{"block_type"')
                    if start == -1:
                        break

                    end = buffer.find("}", start)
                    if end == -1:
                        break

                    candidate = buffer[start:end + 1]

                    try:
                        block = json.loads(candidate)
                        if all(k in block for k in ["block_type", "x", "y", "z"]):
                            yield {"type": "block", "data": block}
                        buffer = buffer[end + 1:]
                    except json.JSONDecodeError:
                        buffer = buffer[start + 1:]

            elif event.type == "content_block_stop":
                break

    print("FULL PROMPT SENT TO CLAUDE:")
    print(prompt)

    print("FULL CLAUDE OUTPUT:")
    print(message)

    clean = message.strip().replace("```json", "").replace("```", "")

    try:
        data = json.loads(clean)
        yield {"type": "complete", "data": data}
    except json.JSONDecodeError:
        yield {"type": "error", "data": clean}
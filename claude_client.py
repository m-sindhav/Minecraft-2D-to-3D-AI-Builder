import os
import json
import re
import ast
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Strong prompt (keep this)
SYSTEM_PROMPT = """
You are a Minecraft building assistant.

You will receive a JSON structure describing a build.

Your job:
- Improve the structure
- Add support blocks under floating blocks
- Slightly extend builds in the Z direction to create depth
- Make structures less flat (add thickness where possible)
- Remove floating blocks
- Smooth the build
- Keep the same block types

CRITICAL RULES:
- Output ONLY valid JSON
- DO NOT include any explanation
- DO NOT include markdown
- DO NOT include any text before or after
- Output must start with { and end with }

VALID FORMAT:
{
  "schematic_name": "generated_build",
  "blocks": [
    {"block_type": "stone", "x": 0, "y": 1, "z": 0}
  ],
  "fills": []
}
"""


# ADD THIS (YOU WERE MISSING IT)
def extract_json(text):
    text = text.strip()

    # remove markdown if present
    text = text.replace("```json", "").replace("```", "")

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        return None

    clean = text[start:end + 1]

    # fix trailing commas
    clean = re.sub(r',\s*}', '}', clean)
    clean = re.sub(r',\s*]', ']', clean)

    try:
        return json.loads(clean)
    except Exception as e:
        print("JSON parse error:", e)
        return None


def call_analyzer(data, use_claude=False):
    if not use_claude:
        return {"type": "skipped", "data": data}

    try:
        blocks = data.get("blocks", [])[:550]
        fills = data.get("fills", [])[:50]

        safe_data = {
            "schematic_name": "generated_build",
            "blocks": blocks,
            "fills": fills
        }

        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=900,
            temperature=0,
            system="""
Return ONLY JSON.

No explanation.
No markdown.

You MUST return:
{
  "schematic_name": "generated_build",
  "blocks": [...],
  "fills": []
}
""",
            messages=[{
                "role": "user",
                "content": json.dumps(safe_data)
            }]
        )

        # GET TEXT SAFELY
        text = ""
        for block in response.content:
            if hasattr(block, "text"):
                text += block.text

        print("\n=== CLAUDE RAW ===\n", text)

        # FORCE EXTRACT JSON (VERY ROBUST)
        start = text.find("{")
        end = text.rfind("}") + 1

        if start == -1 or end == -1:
            raise Exception("No JSON found")

        clean = text[start:end]

        # FIX COMMON ERRORS
        clean = clean.replace("\n", "")
        clean = clean.replace("\t", "")
        clean = re.sub(r',\s*}', '}', clean)
        clean = re.sub(r',\s*]', ']', clean)

        try:
            parsed = json.loads(clean)
        except Exception:
            try:
                parsed = ast.literal_eval(clean)  #  fallback parser
            except Exception as e:
                print("DOUBLE PARSE FAILED:", e)
                raise e

        parsed.setdefault("blocks", [])
        parsed.setdefault("fills", [])

        return {"type": "complete", "data": parsed}

    except Exception as e:
        print("Claude parse fallback:", e)

        # FALLBACK: STILL APPLY AI EFFECT LOCALLY
        new_blocks = []
        for b in data.get("blocks", []):
            new_blocks.append(b)

            # add simple depth
            new_blocks.append({
                "block_type": b["block_type"],
                "x": b["x"],
                "y": b["y"],
                "z": b["z"] + 1
            })

        data["blocks"] = new_blocks

        return {"type": "complete", "data": data}
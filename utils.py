import json
import requests
import streamlit as st
from PIL import Image, ImageFilter, ImageOps
import numpy as np
import os

BOT_URL = os.environ.get("BOT_URL", "http://localhost:5000")

# -------------------
# IMAGE PROCESSING
# -------------------

def resize_image(img, max_size=64, sharpen=True):
    img = img.convert("RGB")

    # Preserve aspect ratio
    img = ImageOps.contain(img, (max_size, max_size), Image.Resampling.LANCZOS)

    # Sharpen to avoid blur
    if sharpen:
        img = img.filter(ImageFilter.SHARPEN)
        img = img.filter(ImageFilter.SHARPEN)

    return img

def complete_schematic(data):
    if not isinstance(data, dict):
        last_brace = data.rfind("}")
        if last_brace == -1:
            return None

        trimmed = data[: last_brace + 1].rstrip()

        if not trimmed.endswith("]}"):
            trimmed += "]}"

        try:
            return json.loads(trimmed)
        except Exception:
            return None

    return data

def quantize_image(img, colors=16):
    return img.convert("P", palette=Image.Palette.ADAPTIVE, colors=colors).convert("RGB")


# -------------------
# COLOR PALETTE
# -------------------

BLOCK_PALETTE = {
    "white_concrete": (207, 213, 214),
    "light_gray_concrete": (125, 125, 115),
    "gray_concrete": (54, 57, 61),
    "black_concrete": (8, 10, 15),

    "red_concrete": (142, 33, 33),
    "orange_concrete": (224, 97, 0),
    "yellow_concrete": (241, 175, 21),
    "lime_concrete": (94, 168, 24),
    "green_concrete": (73, 91, 36),

    "cyan_concrete": (21, 119, 136),
    "light_blue_concrete": (36, 137, 199),
    "blue_concrete": (44, 46, 143),

    "purple_concrete": (100, 32, 156),
    "magenta_concrete": (169, 48, 159),
    "pink_concrete": (214, 101, 143),

    "brown_concrete": (96, 59, 31),

    # Wool variants (adds better gradients)
    "white_wool": (234, 236, 237),
    "light_gray_wool": (142, 142, 134),
    "gray_wool": (62, 68, 71),
    "black_wool": (22, 22, 26),

    "red_wool": (161, 39, 34),
    "orange_wool": (240, 118, 19),
    "yellow_wool": (249, 198, 39),
    "lime_wool": (112, 185, 25),
    "green_wool": (84, 109, 27),

    "cyan_wool": (21, 137, 145),
    "light_blue_wool": (58, 179, 218),
    "blue_wool": (53, 57, 157),

    "purple_wool": (121, 42, 172),
    "magenta_wool": (189, 68, 179),
    "pink_wool": (237, 141, 172),

    "brown_wool": (114, 71, 40),
}


def color_distance(c1, c2):
    dr = c1[0] - c2[0]
    dg = c1[1] - c2[1]
    db = c1[2] - c2[2]
    return (0.3 * dr * dr) + (0.59 * dg * dg) + (0.11 * db * db)


def rgb_to_block(r, g, b):
    pixel = (int(r), int(g), int(b))

    best_block = None
    best_distance = float("inf")

    for block_name, block_rgb in BLOCK_PALETTE.items():
        dist = color_distance(pixel, block_rgb)

        if dist < best_distance:
            best_distance = dist
            best_block = block_name

    return best_block


def block_preview_image(img):
    pixels = np.array(img)
    h, w, _ = pixels.shape

    preview = np.zeros((h, w, 3), dtype=np.uint8)

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[y, x]
            block = rgb_to_block(r, g, b)
            preview[y, x] = BLOCK_PALETTE.get(block, (200, 200, 200))

    return Image.fromarray(preview)


# -------------------
# BUILD API
# -------------------

def call_build(button=True):
    url = f"{BOT_URL}/build"

    data = st.session_state.get("build_data")

    if not data:
        st.error("No build data available")
        return

    try:
        response = requests.post(url, json=data)

        if response.status_code == 200:
            num_blocks = response.json().get("blocks", 0)

            if button:
                st.success(f"Build successful! Blocks placed: {num_blocks}")
        else:
            st.error(f"Build failed: {response.status_code}")

    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")
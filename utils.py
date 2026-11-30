import json
import os
from collections import Counter

import numpy as np
import requests
import streamlit as st
from PIL import Image, ImageFilter, ImageOps

BOT_URL = os.environ.get("BOT_URL", "http://localhost:5000")


def resize_image(img, max_size=72, sharpen=True):
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")

    img = ImageOps.contain(img, (max_size, max_size), Image.Resampling.LANCZOS)

    if sharpen:
        img = img.filter(ImageFilter.SHARPEN)
        img = img.filter(ImageFilter.SHARPEN)

    return img


def quantize_image(img, colors=20):
    has_alpha = img.mode == "RGBA"
    alpha = None

    if has_alpha:
        alpha = img.getchannel("A")
        rgb = img.convert("RGB")
    else:
        rgb = img.convert("RGB")

    rgb = rgb.convert(
        "P",
        palette=Image.Palette.ADAPTIVE,
        colors=colors
    ).convert("RGB")

    if has_alpha and alpha is not None:
        return Image.merge("RGBA", (*rgb.split(), alpha))

    return rgb


def normalize_depth(grid):
    grid = grid.astype("float32")
    min_val = float(grid.min())
    max_val = float(grid.max())

    if max_val > min_val:
        return (grid - min_val) / (max_val - min_val)

    return np.zeros_like(grid)


def scale_to_minecraft(normalized, max_z=8):
    if max_z <= 0:
        return np.zeros_like(normalized, dtype=int)
    return np.rint(normalized * max_z).astype(int)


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

    "white_terracotta": (209, 178, 161),
    "light_gray_terracotta": (135, 107, 98),
    "gray_terracotta": (57, 42, 35),
    "black_terracotta": (37, 23, 16),

    "red_terracotta": (143, 61, 47),
    "orange_terracotta": (161, 83, 37),
    "yellow_terracotta": (186, 133, 35),
    "lime_terracotta": (103, 117, 53),
    "green_terracotta": (76, 83, 42),

    "cyan_terracotta": (86, 91, 91),
    "light_blue_terracotta": (113, 108, 137),
    "blue_terracotta": (74, 59, 91),

    "purple_terracotta": (118, 70, 86),
    "magenta_terracotta": (149, 88, 108),
    "pink_terracotta": (161, 78, 78),

    "brown_terracotta": (78, 51, 36),
}


def rgb_to_block(r, g, b):
    r, g, b = int(r), int(g), int(b)

    best_block = None
    best_score = float("inf")

    for name, (br, bg, bb) in BLOCK_PALETTE.items():
        dr = r - br
        dg = g - bg
        db = b - bb

        color_dist = (0.30 * dr * dr) + (0.59 * dg * dg) + (0.11 * db * db)

        brightness_pixel = (r + g + b) / 3
        brightness_block = (br + bg + bb) / 3
        brightness_diff = abs(brightness_pixel - brightness_block)

        score = color_dist + (brightness_diff * 1.2)

        if score < best_score:
            best_score = score
            best_block = name

    return best_block


def estimate_background_color(img):
    rgba = np.array(img.convert("RGBA"))
    h, w, _ = rgba.shape

    sample_points = [
        rgba[0, 0],
        rgba[0, w - 1],
        rgba[h - 1, 0],
        rgba[h - 1, w - 1],
    ]

    rgb_samples = [tuple(map(int, px[:3])) for px in sample_points if px[3] > 10]
    if not rgb_samples:
        return (255, 255, 255)

    avg = np.mean(np.array(rgb_samples), axis=0)
    return tuple(map(int, avg))


def build_block_grid(img, background_rgb, bg_threshold=26):
    rgba = np.array(img.convert("RGBA"))
    h, w, _ = rgba.shape

    grid = [[None for _ in range(w)] for _ in range(h)]

    for y in range(h):
        for x in range(w):
            r, g, b, a = [int(v) for v in rgba[y][x]]

            if a < 20:
                continue

            grid[y][x] = rgb_to_block(r, g, b)

    return grid


def smooth_block_grid(grid):
    h = len(grid)
    w = len(grid[0]) if h else 0

    new_grid = [[grid[y][x] for x in range(w)] for y in range(h)]

    for y in range(h):
        for x in range(w):
            neighbors = []

            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny = y + dy
                    nx = x + dx
                    if 0 <= ny < h and 0 <= nx < w:
                        val = grid[ny][nx]
                        if val is not None:
                            neighbors.append(val)

            if not neighbors:
                continue

            most_common, count = Counter(neighbors).most_common(1)[0]

            if grid[y][x] is None and count >= 4:
                new_grid[y][x] = most_common

    return new_grid


def block_preview_image(grid):
    h = len(grid)
    w = len(grid[0]) if h else 0
    preview = np.zeros((h, w, 3), dtype=np.uint8)

    for y in range(h):
        for x in range(w):
            block = grid[y][x]
            if block is None:
                preview[y, x] = (245, 245, 245)
            else:
                preview[y, x] = BLOCK_PALETTE.get(block, (200, 200, 200))

    return Image.fromarray(preview)


def compress_grid_to_schematic(block_grid, depth_map):
    h = len(block_grid)
    w = len(block_grid[0]) if h else 0

    blocks = []

    for y in range(h):
        for x in range(w):
            block = block_grid[y][x]
            if block is None:
                continue

            blocks.append({
                "block_type": block,
                "x": int(x),
                "y": int(h - y),
                "z": int(depth_map[y][x]),
            })

    return {
        "schematic_name": "generated_build",
        "blocks": blocks,
        "fills": []
    }


def call_build(button=True):
    url = f"{BOT_URL}/build"
    data = st.session_state.get("build_data")

    if not data:
        st.error("No build data")
        return

    try:
        response = requests.post(url, json=data, timeout=60)

        if response.status_code == 200:
            if button:
                st.success("Build successful!")
        else:
            st.error(f"Build failed: {response.status_code}")

    except Exception as e:
        st.error(f"Error: {e}")


def complete_schematic(data):
    if isinstance(data, dict):
        data.setdefault("blocks", [])
        data.setdefault("fills", [])
        return data

    return None
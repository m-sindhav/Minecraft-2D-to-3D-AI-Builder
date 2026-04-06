import json
import requests
import streamlit as st
from PIL import Image
import numpy as np


def resize_image(img):
    """
    Resize image to a fixed grid for Minecraft generation.
    Smaller size = fewer blocks and faster generation.
    """
    img = img.convert("RGB")
    img = img.resize((24, 24), Image.NEAREST)
    return img


def describe_depth_zones(scaled_depth: np.ndarray) -> str:
    """
    Convert a scaled depth array into a natural-language zone description.
    """
    flat = scaled_depth.flatten()

    foreground = int(np.percentile(flat, 25))
    midground = int(np.percentile(flat, 50))
    background = int(np.percentile(flat, 75))

    return (
        f"Foreground (closest objects): z = 0–{foreground} blocks\n"
        f"Midground: z = {foreground}–{midground} blocks\n"
        f"Background (farthest objects): z = {midground}–{background} blocks"
    )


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


def call_build(button=True):
    url = "http://localhost:5000/build"
    data = st.session_state.get("build_data")

    if not data:
        st.error("No build data available")
        return

    if not isinstance(data, dict) or "blocks" not in data:
        st.error("Invalid build format")
        return

    try:
        response = requests.post(url, json=data)

        if response.status_code == 200:
            api_response = response.json()
            st.session_state["api_data"] = api_response

            num_blocks = api_response.get("blocks", 0)
            if button:
                st.success(f"Build successful! Blocks placed: {num_blocks}")
        else:
            st.error(f"Build failed: {response.status_code}")

    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")
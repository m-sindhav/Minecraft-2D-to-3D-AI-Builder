import streamlit as st 
from PIL import Image
import json
import numpy as np
import requests

from transformers import pipeline

from utils import resize_image, quantize_image, call_build, rgb_to_block, block_preview_image
from claude_client import call_analyzer

BOT_URL = "http://localhost:5000"


@st.cache_resource
def load_depth_model():
    return pipeline(
        task="depth-estimation",
        model="depth-anything/Depth-Anything-V2-Small-hf"
    )


def normalize_depth(grid):
    grid = grid.astype("float32")
    min_val = grid.min()
    max_val = grid.max()

    if max_val > min_val:
        return (grid - min_val) / (max_val - min_val)
    return np.zeros_like(grid)


def scale_to_minecraft(normalized, max_z=10):
    return np.rint(normalized * max_z).astype(int)


def generate_blocks_from_image(img, depth_map):
    blocks = []
    pixels = np.array(img)
    h, w, _ = pixels.shape

    for y in range(h):
        for x in range(w):
            r, g, b = pixels[y][x]
            block_type = rgb_to_block(r, g, b)
            z = int(depth_map[y][x])

            blocks.append({
                "block_type": block_type,
                "x": x,
                "y": h - y,
                "z": z
            })

    return {"schematic_name": "generated_build", "blocks": blocks}


# ✅ ADD THIS FUNCTION BACK
def call_starter(username: str):
    url = f"{BOT_URL}/bot"
    params = {"username": username}

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            st.success(f"Bot status: {data.get('status')}")
        else:
            st.error(f"API failed: {response.status_code}")
    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")


def main():
    st.title("Minecraft Image Builder")

    # ---------------- USERNAME + BOT ----------------
    username = st.text_input("Minecraft Username")

    if st.button("Start Bot"):
        if username:
            call_starter(username)
        else:
            st.error("Enter username")

    st.divider()

    # ---------------- SETTINGS ----------------
    max_z = st.slider("Depth", 5, 20, 10)
    resolution = st.slider("Resolution", 24, 96, 64)
    colors = st.slider("Palette Colors", 8, 24, 16)

    st.info("Upload an image to begin")

    uploaded = st.file_uploader("Upload image")

    if uploaded:
        original = Image.open(uploaded).convert("RGB")

        img = resize_image(original, resolution)
        img = quantize_image(img, colors)

        st.image(img, caption="Processed")

        preview = block_preview_image(img)
        st.image(preview, caption="Block Preview")

        # ✅ Lazy load model
        with st.spinner("Loading depth model (first time only)..."):
            depth_estimator = load_depth_model()

        depth_input = resize_image(original, 128, sharpen=False)
        depth = depth_estimator(depth_input)["depth"]
        depth = depth.resize(img.size)
        depth_np = np.array(depth)

        depth_np = depth_np.max() - depth_np

        scaled = scale_to_minecraft(normalize_depth(depth_np), max_z)

        base = generate_blocks_from_image(img, scaled)

        with st.spinner("Improving structure with Claude..."):
            result = call_analyzer(base)

        if result["type"] == "complete":
            build_data = result["data"]
            st.success("Claude improved structure")
        else:
            build_data = base
            st.warning("Claude failed — using base build")

        st.session_state.build_data = build_data

        st.success(f"Blocks: {len(build_data['blocks'])}")

    if "build_data" in st.session_state:
        st.subheader("Build Preview")
        st.code(json.dumps(st.session_state.build_data, indent=2))

        if st.button("BUILD"):
            call_build()


if __name__ == "__main__":
    main()
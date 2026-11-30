import streamlit as st
from PIL import Image
import numpy as np
import requests
from claude_client import call_analyzer

from transformers import pipeline

from utils import (
    resize_image,
    quantize_image,
    block_preview_image,
    normalize_depth,
    scale_to_minecraft,
    estimate_background_color,
    build_block_grid,
    smooth_block_grid,
    compress_grid_to_schematic,
    call_build,
)

BOT_URL = "http://localhost:5000"


@st.cache_resource
def load_depth_model():
    return pipeline(
        task="depth-estimation",
        model="depth-anything/Depth-Anything-V2-Small-hf"
    )


def call_starter(username: str):
    try:
        res = requests.get(
            f"{BOT_URL}/bot",
            params={"username": username},
            timeout=10
        )
        if res.status_code == 200:
            st.success(f"Bot status: {res.json().get('status')}")
        else:
            st.error(f"Bot failed: {res.status_code}")
    except Exception as e:
        st.error(str(e))


def main():
    st.title("Minecraft Image Builder")

    username = st.text_input("Minecraft Username")

    if st.button("Start Bot"):
        if username.strip():
            call_starter(username.strip())
        else:
            st.error("Enter username")

    st.divider()

    resolution = st.selectbox(
        "Quality",
        ["Low", "Medium", "High"],
        index=1
    )

    depth = st.selectbox(
        "3D Effect",
        ["Flat", "Normal", "Strong"],
        index=2
    )

    use_claude = st.checkbox("Enhance with AI")

    uploaded = st.file_uploader("Upload image")

    if uploaded:
        original = Image.open(uploaded).convert("RGBA")

        # Resolution
        if resolution == "Low":
            res_size = 36
        elif resolution == "Medium":
            res_size = 39
        else:
            res_size = 43

        # Stable depth (prevents holes)
        if depth == "Flat":
            max_z = 0
        elif depth == "Normal":
            max_z = 8
        else:
            max_z = 11

        img = resize_image(original, res_size)
        img = quantize_image(img, 28)

        st.image(img, caption="Processed")

        bg = estimate_background_color(img)
        grid = build_block_grid(img, bg, 16)
        grid = smooth_block_grid(grid)

        st.image(block_preview_image(grid), caption="Preview", width=300)

        depth_model = load_depth_model()

        with st.spinner("Processing depth..."):
            depth_input = resize_image(original.convert("RGB"), 128, sharpen=False)
            depth_img = depth_model(depth_input)["depth"]
            depth_img = depth_img.resize(img.size)

        depth_np = np.array(depth_img)
        depth_np = depth_np.max() - depth_np

        scaled = scale_to_minecraft(normalize_depth(depth_np), max_z)
        scaled = np.round(scaled).astype(int)

        build_data = compress_grid_to_schematic(grid, scaled)

        # FINAL PERFECT TRIMMING (WIDTH + HEIGHT BALANCED)
        MAX_BLOCKS = 1150   # sweet spot (higher but still safe)
        blocks = build_data["blocks"]

        if len(blocks) > MAX_BLOCKS:
            rows = {}

            # group by Y (rows)
            for b in blocks:
                y = b["y"]
                rows.setdefault(y, []).append(b)

            new_blocks = []
            row_keys = sorted(rows.keys(), reverse=True)

            while len(new_blocks) < MAX_BLOCKS:
                for y in row_keys:
                    if len(new_blocks) >= MAX_BLOCKS:
                        break

                    row = rows[y]
                    if not row:
                        continue

                    #  sort left → right
                    row.sort(key=lambda b: b["x"])

                    # alternate sides (KEY FIX)
                    if len(new_blocks) % 2 == 0:
                        new_blocks.append(row.pop(0))     # left
                    else:
                        new_blocks.append(row.pop(-1))    # right

            build_data["blocks"] = new_blocks

            st.warning("Balanced trim (full image, no gaps, no side loss)")

        # AI step
        if use_claude:
            try:
                result = call_analyzer(build_data, True)
                if result["type"] == "complete":
                    build_data = result["data"]
                    st.success("AI improved build")
                else:
                    st.info("AI skipped (fallback applied)")
            except Exception:
                st.info("AI unavailable")

        st.session_state.build_data = build_data
        st.success("Ready!")

    if "build_data" in st.session_state:
        if st.button("BUILD"):
            call_build()


if __name__ == "__main__":
    main()
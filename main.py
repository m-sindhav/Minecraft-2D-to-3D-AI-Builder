import streamlit as st
from PIL import Image
import requests
from io import BytesIO
import json
import numpy as np
import matplotlib.pyplot as plt
import io

from transformers import pipeline

from utils import resize_image, call_build, describe_depth_zones
from claude_client import call_analyzer


@st.cache_resource
def load_depth_model():
    return pipeline(
        task="depth-estimation",
        model="depth-anything/Depth-Anything-V2-Small-hf"
    )


def normalize_depth(grid: np.ndarray) -> np.ndarray:
    """Normalize raw depth values into [0, 1]."""
    grid = grid.astype("float32")
    min_val = grid.min()
    max_val = grid.max()

    if max_val > min_val:
        return (grid - min_val) / (max_val - min_val)
    return np.zeros_like(grid)


def scale_to_minecraft(normalized: np.ndarray, max_z: int = 10) -> np.ndarray:
    """Scale normalized depth values into integer Minecraft z coordinates."""
    return (normalized * max_z).astype(int)


def call_starter(username: str):
    url = "http://localhost:5000/spawn_bot"
    params = {"username": username}

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            st.success("Bot started!")
        else:
            st.error(f"API failed: {response.status_code}")
    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")


def main():
    if "build_data" not in st.session_state:
        st.session_state.build_data = None

    st.title("Minecraft Image Builder")

    username = st.text_input("Minecraft Username")
    if st.button("Start Bot"):
        call_starter(username)

    build_mode = st.radio(
        "Build Mode",
        ["Preview Only", "Auto Build"],
        horizontal=True
    )

    max_z = st.slider("Max Minecraft Depth (z)", min_value=5, max_value=20, value=10)

    uploaded_img = st.file_uploader("Choose an image")

    if uploaded_img is not None:
        try:
            depth_estimator = load_depth_model()

            img_bytes = BytesIO(uploaded_img.read())
            img = Image.open(img_bytes).convert("RGB")
            img = resize_image(img)

            st.image(img, caption="Uploaded Image", use_container_width=True)

            # Depth estimation
            depth = depth_estimator(img)["depth"]
            depth = depth.resize((16, 16), Image.BILINEAR)
            depth_np = np.array(depth)

            # Flip if needed so lower z = closer/front
            depth_np = depth_np.max() - depth_np

            normalized_depth = normalize_depth(depth_np)
            scaled_depth = scale_to_minecraft(normalized_depth, max_z=max_z)

            # Raw depth grid string for Claude
            depth_str = json.dumps(scaled_depth.tolist())

            # Bonus: depth zones description
            depth_zones = describe_depth_zones(scaled_depth)

            st.subheader("Depth Grid (for debugging)")
            depth_lines = [" ".join(map(str, row)) for row in scaled_depth]
            st.text("\n".join(depth_lines))

            if st.checkbox("Show depth map"):
                fig, ax = plt.subplots()
                ax.imshow(scaled_depth, cmap="plasma")
                ax.set_title("Depth Map (darker = farther)")
                ax.axis("off")

                buf = io.BytesIO()
                plt.savefig(buf, format="png", bbox_inches="tight")
                plt.close(fig)
                buf.seek(0)
                st.image(buf)

            resized_bytes = BytesIO()
            img.save(resized_bytes, format="WEBP")
            resized_bytes.seek(0)

            status_placeholder = st.empty()
            error_placeholder = st.empty()

            blocks_built = []
            batch = []
            BATCH_SIZE = 25

            for result in call_analyzer(
                uploaded_file=uploaded_img,
                resized_bytes=resized_bytes,
                depth_str=depth_str,
                depth_zones=depth_zones,
                max_z=max_z,
            ):
                if result["type"] == "block":
                    block = result["data"]
                    blocks_built.append(block)
                    batch.append(block)

                    if len(batch) >= BATCH_SIZE and build_mode == "Auto Build":
                        build_payload = {
                            "schematic_name": "streaming_build",
                            "blocks": batch,
                        }
                        st.session_state.build_data = build_payload
                        call_build(button=False)
                        batch = []

                    status_placeholder.text(f"Generated {len(blocks_built)} blocks...")

                elif result["type"] == "complete":
                    if batch and build_mode == "Auto Build":
                        build_payload = {
                            "schematic_name": "streaming_build",
                            "blocks": batch,
                        }
                        st.session_state.build_data = build_payload
                        call_build(button=False)

                    st.session_state.build_data = result["data"]
                    status_placeholder.success(
                        f"Complete! {len(result['data'].get('blocks', []))} blocks"
                    )

                elif result["type"] == "error":
                    error_placeholder.error("Parsing error occurred. Build may be incomplete.")
                    st.code(result["data"])

        except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.build_data is not None:
        st.subheader("Build Preview")
        st.code(json.dumps(st.session_state.build_data, indent=2), language="json")

        if st.button("BUILD NOW"):
            call_build()


if __name__ == "__main__":
    main()
import streamlit as st
from PIL import Image
import requests
from io import BytesIO
import json

from utils import resize_image, call_build, complete_schematic
from claude_client import call_analyzer


def call_starter(username):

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

    uploaded_img = st.file_uploader("Choose an image")

    if uploaded_img is not None:

        try:
            # Convert uploaded file to PIL image
            img_bytes = BytesIO(uploaded_img.read())
            img = Image.open(img_bytes)

            # Resize image
            img = resize_image(img)

            # Display image
            st.image(img, caption="Uploaded Image", use_container_width=True)

            # Convert to bytes for Claude
            resized_bytes = BytesIO()
            img.save(resized_bytes, format="WEBP")
            resized_bytes.seek(0)

            # Call Claude
            json_str = call_analyzer(uploaded_img, resized_bytes)

            # 🔧 CLEAN CLAUDE OUTPUT
            json_str = json_str.strip()

            if json_str.startswith("```"):
                json_str = json_str.replace("```json", "").replace("```", "").strip()

            # 🔥 TRY PARSE → THEN FIX IF NEEDED
            try:
                parsed = json.loads(json_str)
                st.session_state.build_data = parsed

            except:
                repaired = complete_schematic(json_str)

                if repaired is not None:
                    st.session_state.build_data = repaired
                    st.warning("Claude JSON was incomplete — auto-fixed ✅")
                else:
                    st.session_state.build_data = None
                    st.error("Invalid JSON from Claude ❌")

        except Exception as e:
            st.error(f"Claude failed: {e}")

    # OUTSIDE upload block
    if st.session_state.build_data is not None:

        st.subheader("Claude Build Plan")

        # Show nicely formatted JSON
        st.code(json.dumps(st.session_state.build_data, indent=2), language="json")

        if st.button("BUILD"):
            call_build()


if __name__ == "__main__":
    main()
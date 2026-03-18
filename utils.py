import json
import requests
import streamlit as st
from PIL import Image


# -------------------
# Resize image (Week 2)
# -------------------
def resize_image(img):
    w, h = img.size
    longer_edge = max(w, h)

    if longer_edge > 1568:
        img.thumbnail((1568, 1568), Image.LANCZOS)

    return img


# -------------------
# FIX BROKEN CLAUDE JSON (Week 3)
# -------------------
def complete_schematic(data):

    if not isinstance(data, dict):

        last_brace = data.rfind("}")
        if last_brace == -1:
            return None

        trimmed = data[: last_brace + 1]
        trimmed = trimmed.rstrip()

        if not trimmed.endswith("]}"):
            trimmed += "]}"

        try:
            return json.loads(trimmed)
        except:
            return None

    return data


# -------------------
# CALL BUILD API
# -------------------
def call_build(button=True):

    url = "http://localhost:5000/build"

    data = st.session_state.get("build_data")

    try:
        response = requests.post(url, json=data)

        if response.status_code == 200:
            data = response.json()
            st.session_state["api_data"] = data

            num_blocks = data.get("blocks")

            if button:
                st.success(f"Build successful! Blocks placed: {num_blocks}")

        else:
            st.error(f"Build failed: {response.status_code}")

    except requests.exceptions.RequestException as e:
        st.error(f"Error: {e}")
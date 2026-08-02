import streamlit as st
import os
import base64


@st.cache_data
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


@st.cache_data
def load_images():
    static = os.path.join(os.getcwd(), "static")
    return {
        "entrance": get_base64_image(os.path.join(static, "enterance.png")),
    }


images = load_images()


def go_to_password():
    st.session_state.ep = 2


def show_entrance():

    bg_img = images["entrance"]

    st.markdown(f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{bg_img}");
        background-size: 91% auto;
        background-position: center 70%;
        background-repeat: no-repeat;
        width: 100%;
        height: 100vh;
    }}

    div.stButton > button {{
        position: fixed !important;

        left: 45vw !important;
        top: 47vh !important;
        width: 10vw !important;
        height: 20vh !important;

        background: transparent !important;
        border: none !important;
        color: transparent !important;
        box-shadow: none !important;
        cursor: pointer !important;
        z-index: 99999 !important;
        transition: all .2s ease;
    }}

    div.stButton > button:hover {{
        background:
            radial-gradient(circle,
                rgba(255,230,150,.18) 0%,
                rgba(255,230,150,.06) 35%,
                transparent 75%) !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    st.button("", on_click=go_to_password)
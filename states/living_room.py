import streamlit as st
import os
import base64
from command_reg import predict_command
from streamlit_mic_recorder import mic_recorder
from arduino_conn import send_command

if "listening" not in st.session_state:
    st.session_state.listening = False

if "music" not in st.session_state:

    st.session_state.music = 0



if "light_on" not in st.session_state:

    st.session_state.light_on = True


@st.cache_data
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


@st.cache_data
def load_images():
    static = os.path.join(os.getcwd(), "static")
    return {
        "on": get_base64_image(os.path.join(static, "onEn.png")),
        "off": get_base64_image(os.path.join(static, "offEn.png")),
    }


@st.cache_data
def load_audio():
    with open("static/art.mp3", "rb") as f:
        return f.read()


music_bytes = load_audio()
images = load_images()


def apply_command(label):
    if label == "light_on":
        st.session_state.light_on = True
        send_command("L")

    elif label == "light_off":
        st.session_state.light_on = False
        send_command("l")

    elif label == "music_on":
        st.session_state.music = 1
        send_command("M")


    elif label == "music_off":
        st.session_state.music = 0
        send_command("m")



def music():
    st.session_state.music = 1 - st.session_state.music
    if st.session_state.music:
        send_command("M")   # Music ON
    else:
        send_command("m")   # Music OFF

def light():
    st.session_state.light_on = not st.session_state.light_on
    if st.session_state.light_on:
        send_command("L")
    else:
        send_command("l")


def start_listening():
    st.session_state.listening = True


def show_living_room():
    if "listening" not in st.session_state:
        st.session_state.listening = False
    bg_img = images["on"] if st.session_state.light_on else images["off"]

    if st.session_state.music:
        st.audio(music_bytes, format="audio/mp3", autoplay=True)
        st.markdown("""
        <style>
        audio { display: none !important; }
        </style>
        """, unsafe_allow_html=True)

    st.markdown(f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{bg_img}");
        background-size: 91% auto;
        background-position: center 70%;
        background-repeat: no-repeat;
        width: 100% !important;
        height: 100vh !important;
        overflow: hidden !important;
    }}

    div.stButton > button {{
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: transparent !important;
        transition: all .25s ease;
    }}
    div.stButton > button:hover {{
        background: radial-gradient(circle,
            rgba(255,230,150,.18) 0%,
            rgba(255,230,150,.06) 35%,
            transparent 75%) !important;
    }}

    /* MUSIC */
    [data-testid="stColumn"]:nth-of-type(1) button {{
        position:absolute !important;
        top:55vh !important; left:14vw !important;
        width:40vw !important; height:50vh !important;
        z-index:99999 !important;
    }}

    /* LIGHT */
    [data-testid="stColumn"]:nth-of-type(2) button {{
        position:fixed !important;
        top:0 !important; left:64vw !important;
        width:25vw !important; height:60vh !important;
        z-index:99999 !important;
    }}

    /* ALEXA trigger button */
    [data-testid="stColumn"]:nth-of-type(3) button {{
        position:fixed !important;
        left:59vw !important; top:80vh !important;
        width:7vw !important; height:9vh !important;
        opacity:0 !important; border:none !important;
        z-index:99999 !important;
    }}

    /* MIC WIDGET — small, floating right next to the speaker */
    .st-key-mic_wrapper {{
        position: fixed !important;
        left: 53vw !important;
        top: 76vh !important;
        width: 11vw !important;
        height: auto !important;
        z-index: 999999 !important;
        transform: scale(0.75);
        transform-origin: top left;
        border-radius: 50% !important;
        transition: all .25s ease !important;
    }}
    .st-key-mic_wrapper:hover {{
    background:
        radial-gradient(circle,
            rgba(255,230,150,.18) 0%,
            rgba(255,230,150,.06) 35%,
            transparent 75%) !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.button("Music Toggle", on_click=music)
    with col2:
        st.button("Light Toggle", on_click=light)
    with col3:
        st.button("Alexa", key="alexa_btn", on_click=start_listening)

    audio = None

    if st.session_state.listening:
        with st.container(key="mic_wrapper"):
            audio = mic_recorder(
                start_prompt="🎙",
                stop_prompt="⏹",
                just_once=True,
                use_container_width=True,
                key="command_mic",
            )

    if audio:
        with open("command_temp.wav", "wb") as f:
            f.write(audio["bytes"])

        label = predict_command("command_temp.wav")
        apply_command(label)
        st.session_state.listening = False
        st.toast(f"Heard: {label}")
        st.rerun()
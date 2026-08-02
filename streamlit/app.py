import streamlit as st
from states.entrance import show_entrance
from states.living_room import show_living_room
from states.password import show_password

st.set_page_config(
    page_title="Smart Home Voice Control", page_icon="🎙️", layout="wide"
)

if "music" not in st.session_state:
    st.session_state.music = 0
if "light_on" not in st.session_state:
    st.session_state.light_on = True
if "ep" not in st.session_state:
    st.session_state.ep = 1


def music():
    st.session_state.music = 1 - st.session_state.music


def light():
    st.session_state.light_on = not st.session_state.light_on


def nextEp():
    st.session_state.ep = 2


st.markdown(
    """
    <style>
        [data-testid="stHeader"] { 
            display: none !important; 
        }
        .block-container {
            padding: 0rem !important;
            max-width: 100% !important;
        }
    </style>
""",
    unsafe_allow_html=True,
)

if st.session_state.ep == 1:
    show_entrance()
elif st.session_state.ep == 2:
    show_password()
elif st.session_state.ep == 3:
    show_living_room()
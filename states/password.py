import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import base64
import io
import time
import av
import joblib
import librosa
import numpy as np
import streamlit as st
from streamlit_mic_recorder import mic_recorder
from faster_whisper import WhisperModel

from arduino_conn import send_command

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@st.cache_data
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


@st.cache_data
def load_image():
    static_dir = os.path.join(BASE_DIR, "static")
    image_path = os.path.join(static_dir, "enterance.png")
    return get_base64_image(image_path)


@st.cache_resource
def load_speaker_pipeline():
    model_path = os.path.join(BASE_DIR, "speaker_model.pkl")
    scaler_path = os.path.join(BASE_DIR, "speaker_feature_scaler.pkl")
    encoder_path = os.path.join(BASE_DIR, "speaker_label_encoder.pkl")

    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    encoder = joblib.load(encoder_path)
    return model, scaler, encoder


@st.cache_resource
def load_whisper_model():
    return WhisperModel("tiny.en", device="cpu", compute_type="int8")


def extract_features_from_bytes(audio_bytes):
    audio_buffer = io.BytesIO(audio_bytes)

    container = av.open(audio_buffer)
    stream = container.streams.audio[0]

    resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
    audio_frames = []

    for frame in container.decode(stream):
        resampled_frames = resampler.resample(frame)
        for r_frame in resampled_frames:
            audio_frames.append(r_frame.to_ndarray())

    if audio_frames:
        y = np.concatenate(audio_frames, axis=1).squeeze()
    else:
        raise ValueError("Audio stream is empty")

    y = y.astype(np.float32)

    y_trimmed, _ = librosa.effects.trim(y, top_db=20)
    if len(y_trimmed) > 0:
        y = y_trimmed

    target_len = 16000
    if len(y) > target_len:
        y = y[:target_len]
    else:
        y = np.pad(y, (0, max(0, target_len - len(y))), mode="constant")

    if np.max(np.abs(y)) > 0:
        y = y / np.max(np.abs(y))

    mfccs = librosa.feature.mfcc(y=y, sr=16000, n_mfcc=26)
    return np.mean(mfccs.T, axis=0).reshape(1, -1)


def show_password():
    bg_img = load_image()

    st.markdown(
        f"""
    <style>
    .stApp {{
        background: linear-gradient(rgba(0,0,0,.5), rgba(0,0,0,.5)), url("data:image/png;base64,{bg_img}");
        background-size: cover;
        background-position: center;
    }}
    .main-card {{
        background: rgba(0, 0, 0, 0.65);
        padding: 40px;
        border-radius: 20px;
        text-align: center;
        backdrop-filter: blur(10px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        border: 1px solid rgba(255, 255, 255, 0.18);
        margin-top: 50px;
    }}
    .lock-icon {{ font-size: 70px; margin-bottom: 10px; }}
    .title-text {{ color: white; font-size: 42px; font-weight: bold; margin-bottom: 5px; }}
    .sub-text {{ color: #cccccc; font-size: 20px; margin-bottom: 25px; }}
    </style>
    """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown(
            """
            <div class="main-card">
                <div class="lock-icon">🔒</div>
                <div class="title-text">Voice Authentication</div>
                <div class="sub-text">Say <b>"open gate"</b> or <b>"gate open"</b> to enter</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

        st.write("")

        audio = mic_recorder(
            start_prompt="🎙️ Click to Speak",
            stop_prompt="⏹️ Stop & Verify",
            just_once=True,
            use_container_width=True,
            key="password_mic",
        )

        if audio:
            with st.spinner("Analyzing Voice & Command..."):
                try:
                    raw_features = extract_features_from_bytes(audio["bytes"])
                    spk_model, spk_scaler, spk_encoder = (
                        load_speaker_pipeline()
                    )
                    scaled_spk_feat = spk_scaler.transform(raw_features)
                    pred_spk_num = spk_model.predict(scaled_spk_feat)
                    speaker_name = str(
                        spk_encoder.inverse_transform(pred_spk_num)[0]
                    ).strip()

                    whisper_model = load_whisper_model()

                    temp_audio_path = "temp_voice.wav"
                    with open(temp_audio_path, "wb") as f:
                        f.write(audio["bytes"])

                    segments, _ = whisper_model.transcribe(
                        temp_audio_path,
                        language="en",
                        beam_size=1,
                        best_of=1,
                    )
                    detected_text = (
                        " ".join([seg.text for seg in segments])
                        .strip()
                        .lower()
                    )

                    if os.path.exists(temp_audio_path):
                        os.remove(temp_audio_path)

                    cleaned_text = "".join(
                        c for c in detected_text if c.isalnum() or c.isspace()
                    )

                    st.caption(
                        f"🗣️ Heard Text: `{cleaned_text}` | Speaker: `{speaker_name}`"
                    )

                    valid_commands = ["open gate", "gate open", "gate"]
                    is_password_correct = any(
                        cmd in cleaned_text for cmd in valid_commands
                    )

                    authorized_users = [
                        "Abd_Elrahman_Sameh",
                        "Nour_Eldin",
                        "Abd_Elrahman_Mohamed",
                        "User1",
                    ]

                    def normalize_name(name):
                        return (
                            str(name)
                            .replace("_", "")
                            .replace(" ", "")
                            .strip()
                            .lower()
                        )

                    clean_speaker = normalize_name(speaker_name)
                    clean_authorized_list = [
                        normalize_name(user) for user in authorized_users
                    ]

                    is_authorized_user = (
                        clean_speaker in clean_authorized_list
                    )

                    if is_password_correct and is_authorized_user:
                        st.success(f"Access Granted! Welcome {speaker_name}")

                        try:
                            send_command("P")
                        except Exception as ex:
                            st.warning(f"Arduino Error: {ex}")

                        time.sleep(0.8)
                        st.session_state.ep = 3
                        st.rerun()

                    elif not is_password_correct:
                        try:
                            send_command("X")
                        except Exception as ex:
                            st.warning(f"Arduino Error: {ex}")

                        st.error(
                            f"Wrong command! Heard: '{cleaned_text}' (Speaker: {speaker_name})"
                        )

                    else:
                        try:
                            send_command("X")
                        except Exception as ex:
                            st.warning(f"Arduino Error: {ex}")

                        st.error(
                            f"Access denied! Unrecognized speaker: {speaker_name}"
                        )

                except Exception as e:
                    st.error(f"Error processing audio: {e}")
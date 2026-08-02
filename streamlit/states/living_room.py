import base64
import io
import os
import av
import joblib
import librosa
import numpy as np
import streamlit as st
from streamlit_mic_recorder import mic_recorder

# 1. تحديد مسار المجلد الرئيسي
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# 2. تحويل الصور لـ Base64
@st.cache_data
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


@st.cache_data
def load_living_room_image(is_light_on=False):
    static_dir = os.path.join(BASE_DIR, "static")
    image_name = "onEn.png" if is_light_on else "offEn.png"
    image_path = os.path.join(static_dir, image_name)

    if not os.path.exists(image_path):
        image_path = os.path.join(static_dir, "enterance.png")

    return get_base64_image(image_path)


# 3. تحميل موديل الأوامر
@st.cache_resource
def load_command_pipeline():
    model_path = os.path.join(BASE_DIR, "command_model.pkl")
    scaler_path = os.path.join(BASE_DIR, "command_feature_scaler.pkl")
    encoder_path = os.path.join(BASE_DIR, "command_label_encoder.pkl")

    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)
    encoder = joblib.load(encoder_path)
    return model, scaler, encoder


# 4. استخراج الخصائص بـ PyAV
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

    # قص السكوت وتثبيت الطول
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


# 5. الواجهة الرئيسية
def show_living_room():
    if "living_light" not in st.session_state:
        st.session_state.living_light = False

    # 1. تطبيق الخلفية
    try:
        bg_img = load_living_room_image(st.session_state.living_light)
        st.markdown(
            f"""
            <style>
            .stApp {{
                background: linear-gradient(rgba(0,0,0,.3), rgba(0,0,0,.3)), url("data:image/png;base64,{bg_img}");
                background-size: cover;
                background-position: center;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )
    except Exception as e:
        st.warning(f"Background image issue: {e}")

    # 2. رسم الكارت بالـ UI
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.subheader("🛋️ Living Room Control")
        st.caption("Record your voice command to control the room")

        # إظهار حالة النور الحالية
        light_status_text = "💡 ON" if st.session_state.living_light else "🌑 OFF"
        st.info(f"Current Light Status: **{light_status_text}**")

        audio = mic_recorder(
            start_prompt="🎙️ Record Command",
            stop_prompt="⏹️ Stop & Process",
            just_once=True,
            use_container_width=True,
            key="living_room_mic",
        )

        if audio:
            with st.spinner("Processing your command..."):
                try:
                    # 1. استخراج الخصائص
                    features = extract_features_from_bytes(audio["bytes"])
                    cmd_model, cmd_scaler, cmd_encoder = load_command_pipeline()
                    scaled_features = cmd_scaler.transform(features)

                    # 2. التنبؤ بالأمر
                    pred_cmd_num = cmd_model.predict(scaled_features)
                    raw_command = str(
                        cmd_encoder.inverse_transform(pred_cmd_num)[0]
                    ).strip()
                    detected_command = raw_command.lower()

                    # 3. عرض نسبة الثقة إن وجدت
                    if hasattr(cmd_model, "predict_proba"):
                        probs = cmd_model.predict_proba(scaled_features)[0]
                        confidence = np.max(probs) * 100
                        st.caption(
                            f"📊 Confidence: **{confidence:.1f}%** | Raw Output: `{raw_command}`"
                        )

                    st.success(f"🎯 Command Detected: **{raw_command}**")

                    # 4. مرونة في المقارنة مع الكلمات المحتملة للإضاءة
                    # بيتحقق من كل الاحتمالات الممكّنة (on, light_on, open, turn_on)
                    is_on_cmd = any(word in detected_command for word in ["on", "open"])
                    is_off_cmd = any(word in detected_command for word in ["off", "close"])

                    if is_on_cmd:
                        st.session_state.living_light = True
                        st.rerun()
                    elif is_off_cmd:
                        st.session_state.living_light = False
                        st.rerun()
                    else:
                        st.warning(
                            f"⚠️ Unrecognized light action for: '{raw_command}'"
                        )

                except Exception as e:
                    st.error(f"⚠️ Error: {e}")
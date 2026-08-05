import os
import subprocess
import tempfile

import joblib
import librosa
import numpy as np

_MODEL = None
_ENCODER = None
_SCALER = None


def _load():
    """Load model artifacts once and cache them at module level."""
    global _MODEL, _ENCODER, _SCALER
    if _MODEL is None:
        _MODEL = joblib.load("command_model.pkl")
        _ENCODER = joblib.load("command_label_encoder.pkl")
        _SCALER = joblib.load("command_feature_scaler.pkl")
    return _MODEL, _ENCODER, _SCALER


def normalize_to_wav(input_path, target_sr=16000):
    """
    Converts arbitrary audio (webm, ogg, or anything mislabeled as .wav)
    into a proper mono PCM WAV file at target_sr, using ffmpeg directly.

    Browser mic recordings (e.g. from streamlit_mic_recorder) are often
    WebM/Opus under the hood even when saved with a .wav extension, so
    librosa/soundfile can fail to read them directly. This step makes the
    format explicit instead of relying on soundfile/audioread to guess it.

    Returns the path to a new temp WAV file. Caller is responsible for
    deleting it after use.
    """
    out_fd, out_path = tempfile.mkstemp(suffix=".wav")
    os.close(out_fd)

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-ar", str(target_sr),
        "-ac", "1",
        out_path,
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except FileNotFoundError as e:
        raise RuntimeError(
            "ffmpeg not found on PATH. Install ffmpeg and make sure it's "
            "accessible from the terminal (`ffmpeg -version` should work)."
        ) from e
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"ffmpeg failed to convert '{input_path}':\n"
            f"{e.stderr.decode(errors='ignore')}"
        ) from e

    return out_path


def extract_features(file_path, n_mfcc=13):
    #must match in the features
    y, sr = librosa.load(file_path, sr=None)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc)
    return np.concatenate([
        np.mean(mfcc.T, axis=0),
        np.std(mfcc.T, axis=0),
    ])


def predict_command(file_path, target_sr=16000):
    """
    Takes a path to an audio file (any format ffmpeg can read), returns a
    predicted command string, e.g. "light_on", "light_off", "music_on",
    "music_off".
    """
    model, encoder, scaler = _load()

    wav_path = normalize_to_wav(file_path, target_sr=target_sr)
    try:
        features = extract_features(wav_path).reshape(1, -1)
    finally:
        os.remove(wav_path)

    features_scaled = scaler.transform(features)
    pred = model.predict(features_scaled)
    label = encoder.inverse_transform(pred)[0]

    return label


if __name__ == "__main__":
    import sys

    test_path = sys.argv[1] if len(sys.argv) > 1 else "password.wav"
    result = predict_command(test_path)
    print(result)  # -> "light_on" / "light_off" / "music_on" / "music_off"
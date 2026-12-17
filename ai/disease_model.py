"""Crop disease detection.

MODE 1 - REAL MODEL (transfer learning, MobileNetV2):
    Needs  models/disease_model.keras  +  models/class_names.json  +  tensorflow.
    Create them with:  python -m ai.train_disease --data path/to/dataset

MODE 2 - DEMO MODE (used automatically when the files above are missing):
    A very simple colour heuristic.  It is NOT AI and NOT a diagnosis.
    Results are always flagged is_demo=True and is_uncertain=True.
"""
import json
import os

import numpy as np
from PIL import Image

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
MODEL_PATH = os.path.join(BASE, "disease_model.keras")
LABELS_PATH = os.path.join(BASE, "class_names.json")
CONFIDENCE_THRESHOLD = 0.70  # below this the result is marked "uncertain"
IMG_SIZE = (224, 224)

_cache = {}


def _load_real():
    if "model" in _cache:
        return _cache["model"], _cache["labels"]
    if not (os.path.exists(MODEL_PATH) and os.path.exists(LABELS_PATH)):
        return None, None
    try:
        import tensorflow as tf  # imported lazily: optional dependency
        model = tf.keras.models.load_model(MODEL_PATH)
        with open(LABELS_PATH, encoding="utf-8") as f:
            labels = json.load(f)
    except Exception:
        return None, None
    _cache["model"], _cache["labels"] = model, labels
    return model, labels


def is_real_model_available():
    return _load_real()[0] is not None


def _open_image(path):
    img = Image.open(path)
    img.load()  # raises if corrupt / not an image
    return img.convert("RGB")


def _predict_real(model, labels, img):
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
    arr = preprocess_input(np.asarray(img.resize(IMG_SIZE), dtype="float32"))
    probs = model.predict(arr[None, ...], verbose=0)[0]
    order = np.argsort(probs)[::-1][:3]
    top = [{"label": labels[i], "confidence": round(float(probs[i]) * 100, 2)} for i in order]
    best = top[0]
    return {
        "label": best["label"],
        "confidence": best["confidence"],
        "top": top,
        "is_demo": False,
        "is_uncertain": best["confidence"] / 100 < CONFIDENCE_THRESHOLD,
    }


def _predict_demo(img):
    arr = np.asarray(img.resize((128, 128)), dtype=float)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    green = float(((g > r * 1.05) & (g > b * 1.05)).mean())
    brown = float(((r > g) & (g > b) & (r > 80) & (r - b > 30)).mean())
    if green > 0.55 and brown < 0.10:
        label, conf = "Tomato___healthy", 42.0
    elif brown > 0.25:
        label, conf = "Tomato___Early_blight", 38.0
    else:
        label, conf = "Tomato___Late_blight", 35.0
    return {
        "label": label,
        "confidence": conf,
        "top": [{"label": label, "confidence": conf}],
        "is_demo": True,
        "is_uncertain": True,
    }


def predict(image_path):
    img = _open_image(image_path)
    model, labels = _load_real()
    if model is not None:
        return _predict_real(model, labels, img)
    return _predict_demo(img)

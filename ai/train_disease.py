"""Train the crop-disease classifier with transfer learning (MobileNetV2).

Dataset layout (e.g. the public PlantVillage dataset from Kaggle):
    dataset/
        Tomato___Early_blight/  img1.jpg ...
        Tomato___Late_blight/   ...
        Tomato___healthy/       ...
        Potato___Late_blight/   ...

Run:   python -m ai.train_disease --data dataset --epochs 5
Needs: pip install tensorflow
Output: models/disease_model.keras and models/class_names.json
"""
import argparse
import json
import os

import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args()

    train = tf.keras.utils.image_dataset_from_directory(
        a.data, validation_split=0.2, subset="training", seed=42, image_size=(224, 224), batch_size=a.batch)
    val = tf.keras.utils.image_dataset_from_directory(
        a.data, validation_split=0.2, subset="validation", seed=42, image_size=(224, 224), batch_size=a.batch)
    class_names = train.class_names
    prep = lambda x, y: (preprocess_input(x), y)
    train = train.map(prep).prefetch(tf.data.AUTOTUNE)
    val = val.map(prep).prefetch(tf.data.AUTOTUNE)

    base = MobileNetV2(input_shape=(224, 224, 3), include_top=False, weights="imagenet")
    base.trainable = False  # transfer learning: keep ImageNet features
    model = models.Sequential([
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dropout(0.3),
        layers.Dense(len(class_names), activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=a.epochs)
    loss, acc = model.evaluate(val)
    print(f"Validation accuracy: {acc:.3f}")

    os.makedirs(BASE, exist_ok=True)
    model.save(os.path.join(BASE, "disease_model.keras"))
    with open(os.path.join(BASE, "class_names.json"), "w", encoding="utf-8") as f:
        json.dump(class_names, f, ensure_ascii=False)
    print("Saved model and class_names.json in models/")


if __name__ == "__main__":
    main()

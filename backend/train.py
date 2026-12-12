"""Generate starter data, train, evaluate, and persist the crop model."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler


BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = BACKEND_DIR / "data"
MODEL_DIR = BACKEND_DIR / "models"
DATA_PATH = DATA_DIR / "crop_data.csv"
MODEL_PATH = MODEL_DIR / "crop_pipeline.joblib"
ENCODER_PATH = MODEL_DIR / "label_encoder.joblib"
IDEALS_PATH = MODEL_DIR / "crop_ideals.json"

CROP_PARAMETERS = {
    "Rice": (90, 45, 40, 26, 82, 6.3, 220, "West Bengal"),
    "Wheat": (80, 40, 45, 22, 58, 6.8, 95, "Punjab"),
    "Maize": (85, 50, 50, 25, 66, 6.5, 145, "Karnataka"),
    "Cotton": (110, 50, 55, 29, 62, 6.8, 92, "Maharashtra"),
    "Jute": (75, 35, 40, 27, 80, 6.7, 180, "West Bengal"),
    "Chickpea": (25, 55, 45, 23, 55, 6.8, 65, "Madhya Pradesh"),
    "Lentil": (20, 50, 40, 22, 57, 6.8, 70, "Uttar Pradesh"),
    "Mango": (90, 65, 80, 28, 72, 6.5, 160, "Andhra Pradesh"),
    "Banana": (160, 75, 170, 27, 83, 6.2, 230, "Tamil Nadu"),
    "Coffee": (100, 60, 110, 24, 78, 6.0, 190, "Karnataka"),
    "Potato": (130, 80, 130, 20, 75, 5.8, 110, "Punjab"),
    "Onion": (100, 55, 90, 26, 65, 6.8, 80, "Maharashtra"),
    "Mustard": (75, 45, 45, 23, 55, 7.0, 65, "Rajasthan"),
    "Sugarcane": (150, 65, 100, 27, 79, 6.8, 240, "Uttar Pradesh"),
    "Tomato": (120, 65, 110, 26, 70, 6.5, 120, "Karnataka"),
}


def generate_synthetic_data(rows: int = 2200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    records = []
    crops = list(CROP_PARAMETERS)
    per_crop = rows // len(crops)
    remainder = rows % len(crops)

    for crop_index, crop in enumerate(crops):
        count = per_crop + (1 if crop_index < remainder else 0)
        N, P, K, temp, humidity, ph, rain, region = CROP_PARAMETERS[crop]
        for _ in range(count):
            records.append(
                {
                    "N": round(max(0, rng.normal(N, 18))),
                    "P": round(max(0, rng.normal(P, 14))),
                    "K": round(max(0, rng.normal(K, 16))),
                    "temperature": round(rng.normal(temp, 3.2), 1),
                    "humidity": round(np.clip(rng.normal(humidity, 8), 20, 100), 1),
                    "ph": round(np.clip(rng.normal(ph, 0.45), 4.0, 9.0), 2),
                    "rainfall": round(max(0, rng.normal(rain, rain * 0.22)), 1),
                    "region": region,
                    "crop": crop,
                }
            )

    return pd.DataFrame(records).sample(frac=1, random_state=seed).reset_index(drop=True)


def load_or_generate_data(rows: int = 2200) -> pd.DataFrame:
    if DATA_PATH.exists():
        data = pd.read_csv(DATA_PATH)
        required = {"N", "P", "K", "temperature", "humidity", "ph", "rainfall", "region", "crop"}
        if required.issubset(data.columns) and len(data) >= 100:
            return data
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    data = generate_synthetic_data(rows)
    data.to_csv(DATA_PATH, index=False)
    return data


def train_model(data: pd.DataFrame) -> tuple[Pipeline, LabelEncoder, dict]:
    features = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    X = data[features]
    encoder = LabelEncoder()
    y = encoder.fit_transform(data["crop"])

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )
    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=300,
                    max_depth=18,
                    min_samples_leaf=2,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "test_rows": len(y_test),
        "classification_report": classification_report(
            y_test,
            predictions,
            target_names=encoder.classes_,
            output_dict=True,
            zero_division=0,
        ),
    }
    return pipeline, encoder, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the Smart Crop Advisor model")
    parser.add_argument("--rows", type=int, default=2200)
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    data = load_or_generate_data(args.rows)

    pipeline, encoder, metrics = train_model(data)
    joblib.dump(pipeline, MODEL_PATH)
    joblib.dump(encoder, ENCODER_PATH)
    IDEALS_PATH.write_text(
        json.dumps(
            {
                "Rice": {"N": 90, "P": 45, "K": 40, "ph_min": 5.5, "ph_max": 7.0},
                "Wheat": {"N": 80, "P": 40, "K": 45, "ph_min": 6.0, "ph_max": 7.5},
                "Maize": {"N": 85, "P": 50, "K": 50, "ph_min": 5.8, "ph_max": 7.2},
                "Cotton": {"N": 110, "P": 50, "K": 55, "ph_min": 5.8, "ph_max": 8.0},
                "Jute": {"N": 75, "P": 35, "K": 40, "ph_min": 6.0, "ph_max": 7.5},
                "Chickpea": {"N": 25, "P": 55, "K": 45, "ph_min": 6.0, "ph_max": 7.5},
                "Lentil": {"N": 20, "P": 50, "K": 40, "ph_min": 6.0, "ph_max": 7.5},
                "Mango": {"N": 90, "P": 65, "K": 80, "ph_min": 5.5, "ph_max": 7.5},
                "Banana": {"N": 160, "P": 75, "K": 170, "ph_min": 5.5, "ph_max": 7.0},
                "Coffee": {"N": 100, "P": 60, "K": 110, "ph_min": 5.5, "ph_max": 6.5},
                "Potato": {"N": 130, "P": 80, "K": 130, "ph_min": 5.0, "ph_max": 6.5},
                "Onion": {"N": 100, "P": 55, "K": 90, "ph_min": 6.0, "ph_max": 7.5},
                "Mustard": {"N": 75, "P": 45, "K": 45, "ph_min": 6.0, "ph_max": 7.5},
                "Sugarcane": {"N": 150, "P": 65, "K": 100, "ph_min": 6.0, "ph_max": 7.5},
                "Tomato": {"N": 120, "P": 65, "K": 110, "ph_min": 6.0, "ph_max": 7.0},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Training complete: accuracy={metrics['accuracy']:.4f}")
    print(f"Saved pipeline to {MODEL_PATH}")
    print(f"Saved label encoder to {ENCODER_PATH}")
    print(f"Dataset rows: {len(data)}")


if __name__ == "__main__":
    main()

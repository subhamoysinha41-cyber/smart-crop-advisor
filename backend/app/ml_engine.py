"""Model loading, top-3 inference, and fertilizer explainability."""

import json
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BACKEND_DIR / "models" / "crop_pipeline.joblib"
ENCODER_PATH = BACKEND_DIR / "models" / "label_encoder.joblib"
IDEALS_PATH = BACKEND_DIR / "models" / "crop_ideals.json"

IDEAL_REQUIREMENTS = {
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
}


class ModelEngine:
    def __init__(self) -> None:
        self.pipeline = None
        self.label_encoder = None
        self.ideals = IDEAL_REQUIREMENTS
        self.model_loaded = False
        self.load()

    def load(self) -> None:
        if not MODEL_PATH.exists() or not ENCODER_PATH.exists():
            return
        self.pipeline = joblib.load(MODEL_PATH)
        self.label_encoder = joblib.load(ENCODER_PATH)
        if IDEALS_PATH.exists():
            self.ideals = json.loads(IDEALS_PATH.read_text(encoding="utf-8"))
        self.model_loaded = True

    def predict_top_three(self, features: List[float]) -> List[Tuple[str, float]]:
        if not self.model_loaded or self.pipeline is None or self.label_encoder is None:
            raise RuntimeError("ML model is not loaded. Run python train.py from backend.")
        probabilities = self.pipeline.predict_proba(np.asarray([features]))
        encoded_labels = self.pipeline.classes_
        crop_labels = self.label_encoder.inverse_transform(encoded_labels)
        ranked = sorted(
            zip(crop_labels, probabilities[0]),
            key=lambda item: item[1],
            reverse=True,
        )
        return [(str(crop), float(probability)) for crop, probability in ranked[:3]]

    def fertilizer_advice(
        self,
        crop: str,
        N: float,
        P: float,
        K: float,
        ph: float,
    ) -> Tuple[List[str], List[Dict[str, float | str]]]:
        ideal = self.ideals[crop]
        advice: List[str] = []
        gaps: List[Dict[str, float | str]] = []

        for nutrient, current in (("N", N), ("P", P), ("K", K)):
            target = float(ideal[nutrient])
            gap = round(target - current, 1)
            gaps.append(
                {
                    "nutrient": nutrient,
                    "current": round(current, 1),
                    "ideal": target,
                    "gap": gap,
                }
            )
            if gap > 5:
                if nutrient == "N":
                    advice.append(
                        f"Nitrogen is low by {gap:.1f} kg/ha; apply Urea or well-rotted organic compost."
                    )
                elif nutrient == "P":
                    advice.append(
                        f"Phosphorus is low by {gap:.1f} kg/ha; apply DAP or SSP before sowing."
                    )
                else:
                    advice.append(
                        f"Potassium is low by {gap:.1f} kg/ha; apply Muriate of Potash or wood ash."
                    )
            elif gap < -5:
                advice.append(
                    f"{nutrient} is high by {-gap:.1f} kg/ha; avoid additional {nutrient} fertilizer."
                )

        if ph < float(ideal["ph_min"]):
            advice.append(
                f"Soil pH is low ({ph:.1f}); apply agricultural lime to reach "
                f"{ideal['ph_min']:.1f}-{ideal['ph_max']:.1f}."
            )
        elif ph > float(ideal["ph_max"]):
            advice.append(
                f"Soil pH is high ({ph:.1f}); apply elemental sulfur or organic matter "
                f"to reach {ideal['ph_min']:.1f}-{ideal['ph_max']:.1f}."
            )
        else:
            advice.append(
                f"Soil pH {ph:.1f} is within the ideal range for {crop}."
            )

        if not advice:
            advice.append("Soil nutrients are balanced for this crop.")
        return advice, gaps


engine = ModelEngine()

"""Lightweight visual plant-disease screening from uploaded leaf photos."""

import io
from dataclasses import dataclass
from typing import Dict, List

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_DIMENSION = 1600
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


@dataclass(frozen=True)
class DiseaseProfile:
    label: str
    severity: str
    description: str
    treatment: List[str]
    prevention: List[str]


DISEASE_PROFILES: Dict[str, DiseaseProfile] = {
    "Healthy Leaf": DiseaseProfile(
        "Healthy Leaf",
        "None",
        "The leaf shows strong green coverage with minimal discoloration or spot patterns.",
        ["Continue routine monitoring and avoid unnecessary pesticide use."],
        ["Maintain balanced irrigation and fertilization.", "Inspect leaves weekly."],
    ),
    "Leaf Blight": DiseaseProfile(
        "Leaf Blight",
        "High",
        "Large brown or scorched areas and strong contrast suggest a blight-like infection.",
        [
            "Remove heavily infected leaves and destroy them away from the field.",
            "Apply a registered copper-based fungicide or the locally recommended blight treatment.",
        ],
        ["Avoid overhead irrigation.", "Improve air circulation and rotate crops."],
    ),
    "Leaf Spot": DiseaseProfile(
        "Leaf Spot",
        "Moderate",
        "Dark or brown localized spots with uneven texture suggest a fungal or bacterial leaf spot.",
        [
            "Prune affected leaves and sanitize tools after use.",
            "Use a locally approved fungicide if spots continue to spread.",
        ],
        ["Keep foliage dry.", "Remove crop debris after harvest."],
    ),
    "Powdery Mildew": DiseaseProfile(
        "Powdery Mildew",
        "Moderate",
        "Bright white or gray powder-like areas suggest powdery mildew.",
        [
            "Remove severely affected leaves.",
            "Apply sulfur-based or locally approved mildew treatment according to its label.",
        ],
        ["Improve airflow.", "Avoid excess nitrogen and sudden humidity changes."],
    ),
    "Rust": DiseaseProfile(
        "Rust",
        "Moderate",
        "Orange, reddish-brown, or yellow pustule-like regions suggest rust.",
        [
            "Remove infected plant parts and apply a locally approved rust fungicide.",
            "Monitor neighboring plants daily for two weeks.",
        ],
        ["Use resistant varieties.", "Avoid dense planting and prolonged leaf wetness."],
    ),
    "Nutrient Stress": DiseaseProfile(
        "Nutrient Stress",
        "Low",
        "Wide yellowing without strong localized lesions suggests nutrient deficiency or water stress.",
        [
            "Check soil pH and NPK values before adding fertilizer.",
            "Apply a balanced fertilizer or micronutrient treatment only after confirming the deficiency.",
        ],
        ["Use soil testing.", "Maintain consistent irrigation and balanced nutrition."],
    ),
}


def _decode_image(image_bytes: bytes) -> np.ndarray:
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Image exceeds the 8 MB upload limit.")
    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as source:
            source.verify()
        with Image.open(io.BytesIO(image_bytes)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION))
            return np.asarray(image, dtype=np.float32) / 255.0
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The file is not a readable JPEG, PNG, or WebP image.") from exc


def _rgb_to_hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = np.moveaxis(rgb, -1, 0)
    maximum = np.maximum(np.maximum(r, g), b)
    minimum = np.minimum(np.minimum(r, g), b)
    delta = maximum - minimum

    hue = np.zeros_like(maximum)
    mask = delta > 1e-6
    red_mask = mask & (maximum == r)
    green_mask = mask & (maximum == g)
    blue_mask = mask & (maximum == b)
    hue[red_mask] = ((g[red_mask] - b[red_mask]) / delta[red_mask]) % 6
    hue[green_mask] = ((b[green_mask] - r[green_mask]) / delta[green_mask]) + 2
    hue[blue_mask] = ((r[blue_mask] - g[blue_mask]) / delta[blue_mask]) + 4
    hue = hue * 60.0

    saturation = np.zeros_like(maximum)
    np.divide(delta, maximum, out=saturation, where=maximum > 1e-6)
    return hue, saturation, maximum


def _feature_scores(rgb: np.ndarray) -> Dict[str, float]:
    hue, saturation, value = _rgb_to_hsv(rgb)
    total = float(rgb.shape[0] * rgb.shape[1])

    green = ((hue >= 55) & (hue <= 155) & (saturation > 0.25) & (value > 0.18))
    yellow = ((hue >= 38) & (hue <= 72) & (saturation > 0.32) & (value > 0.25))
    orange = ((hue >= 8) & (hue <= 38) & (saturation > 0.28) & (value > 0.22))
    dark = (value < 0.28) & (saturation > 0.15)
    bright = (value > 0.82) & (saturation < 0.20)
    lesion = (orange | dark | yellow)

    gray = rgb.std(axis=2)
    texture = float(np.clip(gray.mean() * 3.2, 0.0, 1.0))
    green_ratio = float(green.sum() / total)
    yellow_ratio = float(yellow.sum() / total)
    orange_ratio = float(orange.sum() / total)
    dark_ratio = float(dark.sum() / total)
    bright_ratio = float(bright.sum() / total)
    lesion_ratio = float(lesion.sum() / total)

    return {
        "green": green_ratio,
        "yellow": yellow_ratio,
        "orange": orange_ratio,
        "dark": dark_ratio,
        "bright": bright_ratio,
        "lesion": lesion_ratio,
        "texture": texture,
    }


def _confidence_for(label: str, features: Dict[str, float]) -> float:
    green = features["green"]
    yellow = features["yellow"]
    orange = features["orange"]
    dark = features["dark"]
    bright = features["bright"]
    lesion = features["lesion"]
    texture = features["texture"]

    raw = {
        "Healthy Leaf": 0.45 * green + 0.30 * (1 - lesion) + 0.25 * (1 - texture),
        "Leaf Blight": 0.45 * orange + 0.25 * dark + 0.30 * texture,
        "Leaf Spot": 0.40 * dark + 0.25 * lesion + 0.35 * texture,
        "Powdery Mildew": 0.55 * bright + 0.25 * texture + 0.20 * (1 - green),
        "Rust": 0.55 * orange + 0.25 * yellow + 0.20 * texture,
        "Nutrient Stress": 0.60 * yellow + 0.20 * (1 - dark) + 0.20 * (1 - lesion),
    }[label]
    if label != "Healthy Leaf" and lesion >= 0.05:
        raw = max(raw, 0.64 + lesion * 0.40)
    return round(float(np.clip(raw * 100, 42.0, 96.0)), 1)


def analyze_plant_image(image_bytes: bytes, crop: str | None = None) -> dict:
    rgb = _decode_image(image_bytes)
    features = _feature_scores(rgb)

    if features["green"] < 0.08:
        return {
            "diagnosis": "Unable to identify plant leaf",
            "confidence": 35.0,
            "severity": "Unknown",
            "analysis_status": "Uncertain",
            "crop": crop or "General",
            "description": "The image does not contain enough visible green leaf tissue for reliable screening.",
            "treatment": ["Upload a clear close-up photo of a single leaf in daylight."],
            "prevention": ["Avoid blurred, distant, or heavily shaded photos."],
            "visual_features": features,
            "disclaimer": "This is a visual screening aid, not a laboratory diagnosis.",
        }

    scores = {
        "Healthy Leaf": 0.45 * features["green"] + 0.30 * (1 - features["lesion"]) + 0.25 * (1 - features["texture"]),
        "Leaf Blight": 0.45 * features["orange"] + 0.25 * features["dark"] + 0.30 * features["texture"],
        "Leaf Spot": 0.40 * features["dark"] + 0.25 * features["lesion"] + 0.35 * features["texture"],
        "Powdery Mildew": 0.55 * features["bright"] + 0.25 * features["texture"] + 0.20 * (1 - features["green"]),
        "Rust": 0.55 * features["orange"] + 0.25 * features["yellow"] + 0.20 * features["texture"],
        "Nutrient Stress": 0.60 * features["yellow"] + 0.20 * (1 - features["dark"]) + 0.20 * (1 - features["lesion"]),
    }

    label = max(scores, key=scores.get)
    if features["lesion"] >= 0.05:
        if features["orange"] >= 0.05 and features["texture"] >= 0.25:
            label = "Leaf Blight"
        elif features["dark"] >= 0.03:
            label = "Leaf Spot"
        elif features["bright"] >= 0.05:
            label = "Powdery Mildew"
        elif features["yellow"] >= 0.05:
            label = "Nutrient Stress"
        elif features["orange"] >= 0.03:
            label = "Rust"
    profile = DISEASE_PROFILES[label]
    confidence = _confidence_for(label, features)
    status = "Analyzed" if confidence >= 55 else "Uncertain"
    if status == "Uncertain":
        label = "Unable to identify plant leaf"
        profile = DiseaseProfile(
            label,
            "Unknown",
            "The visible patterns are not distinct enough for a reliable diagnosis.",
            ["Take a clearer close-up photo with daylight and a plain background."],
            ["Capture the upper and underside of the affected leaf."],
        )

    return {
        "diagnosis": label,
        "confidence": confidence,
        "severity": profile.severity,
        "analysis_status": status,
        "crop": crop or "General",
        "description": profile.description,
        "treatment": profile.treatment,
        "prevention": profile.prevention,
        "visual_features": features,
        "disclaimer": "This is a visual screening aid, not a laboratory diagnosis.",
    }

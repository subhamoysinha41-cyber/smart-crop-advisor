"""FastAPI application for Smart Crop Advisor."""

import os

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .market_service import (
    MARKET_PROFILES,
    crop_economics,
    market_viability,
    risk_classification,
    smart_score,
)
from .disease_service import ALLOWED_TYPES, MAX_IMAGE_BYTES, analyze_plant_image
from .ml_engine import MODEL_PATH, engine
from .schemas import (
    HealthResponse,
    DiseaseResponse,
    RecommendationRequest,
    RecommendationResponse,
    WeatherResponse,
)
from .weather_service import get_weather


app = FastAPI(
    title="Smart Crop Advisor API",
    description="Hybrid agronomy and market intelligence for crop recommendations",
    version="1.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "https://subhamoysinha41-cyber.github.io,"
        "http://127.0.0.1:5500,"
        "http://localhost:5500,"
        "null",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if engine.model_loaded:
        return HealthResponse(
            status="healthy",
            model_loaded=True,
            model_path=str(MODEL_PATH),
            message="ML model and label encoder loaded successfully.",
        )
    return HealthResponse(
        status="degraded",
        model_loaded=False,
        model_path=str(MODEL_PATH),
        message="Model missing. Run python train.py from the backend directory.",
    )


@app.post("/api/recommend", response_model=RecommendationResponse)
def recommend(payload: RecommendationRequest) -> RecommendationResponse:
    if not engine.model_loaded:
        raise HTTPException(status_code=503, detail="ML model is not loaded. Run python train.py.")

    features = [
        payload.N,
        payload.P,
        payload.K,
        payload.temperature,
        payload.humidity,
        payload.ph,
        payload.rainfall,
    ]
    try:
        ranked = engine.predict_top_three(features)
    except (RuntimeError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=f"Inference failed: {exc}") from exc

    recommendations = []
    for rank, (crop, probability) in enumerate(ranked, start=1):
        score = smart_score(probability, crop)
        gross, net = crop_economics(crop, payload.land_area_acres)
        advice, gaps = engine.fertilizer_advice(
            crop,
            payload.N,
            payload.P,
            payload.K,
            payload.ph,
        )
        recommendations.append(
            {
                "rank": rank,
                "crop": crop,
                "agronomy_probability": round(probability * 100, 2),
                "market_viability": market_viability(crop),
                "smart_score": score,
                "risk_classification": risk_classification(score),
                "demand_trend": MARKET_PROFILES[crop].demand,
                "mandi_price_per_quintal": MARKET_PROFILES[crop].price_per_quintal,
                "estimated_gross_revenue": gross,
                "estimated_net_profit": net,
                "fertilizer_advice": advice,
                "nutrient_gaps": gaps,
            }
        )

    return RecommendationResponse(
        recommendations=recommendations,
        best_crop=recommendations[0]["crop"],
        smart_score=recommendations[0]["smart_score"],
        land_area_acres=payload.land_area_acres,
        region=payload.region,
        model_status="loaded",
    )


@app.get("/api/weather", response_model=WeatherResponse)
def weather(
    city: str | None = Query(default=None, min_length=2),
    lat: float | None = Query(default=None, ge=-90, le=90),
    lon: float | None = Query(default=None, ge=-180, le=180),
) -> WeatherResponse:
    if city is None and (lat is None or lon is None):
        raise HTTPException(
            status_code=400,
            detail="Provide a city/district name or both latitude and longitude.",
        )
    if (lat is None) != (lon is None):
        raise HTTPException(
            status_code=400,
            detail="Latitude and longitude must be provided together.",
        )
    return WeatherResponse(**get_weather(city=city, lat=lat, lon=lon))


@app.post("/api/disease/analyze", response_model=DiseaseResponse)
async def analyze_disease(
    image: UploadFile = File(...),
    crop: str | None = Form(default=None, max_length=80),
) -> DiseaseResponse:
    if image.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPEG, PNG, or WebP plant photo.",
        )

    image_bytes = await image.read(MAX_IMAGE_BYTES + 1)
    await image.close()
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 8 MB upload limit.")

    try:
        result = analyze_plant_image(image_bytes, crop=crop)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return DiseaseResponse(**result)

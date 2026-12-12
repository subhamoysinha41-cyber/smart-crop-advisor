from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class RecommendationRequest(BaseModel):
    N: float = Field(..., ge=0, le=300, description="Nitrogen in kg/ha")
    P: float = Field(..., ge=0, le=300, description="Phosphorus in kg/ha")
    K: float = Field(..., ge=0, le=300, description="Potassium in kg/ha")
    ph: float = Field(..., ge=3.5, le=10.0)
    temperature: float = Field(..., ge=-10, le=60)
    humidity: float = Field(..., ge=0, le=100)
    rainfall: float = Field(..., ge=0, le=5000)
    region: str = Field(..., min_length=2, max_length=80)
    land_area_acres: float = Field(..., gt=0, le=10000)


class NutrientGap(BaseModel):
    nutrient: str
    current: float
    ideal: float
    gap: float


class CropRecommendation(BaseModel):
    rank: int
    crop: str
    agronomy_probability: float
    market_viability: float
    smart_score: float
    risk_classification: Literal["Recommended", "Moderately Suitable", "High Risk"]
    demand_trend: Literal["High", "Moderate", "Volatile"]
    mandi_price_per_quintal: float
    estimated_gross_revenue: float
    estimated_net_profit: float
    fertilizer_advice: List[str]
    nutrient_gaps: List[NutrientGap]


class RecommendationResponse(BaseModel):
    recommendations: List[CropRecommendation]
    best_crop: str
    smart_score: float
    land_area_acres: float
    region: str
    model_status: str


class WeatherResponse(BaseModel):
    city: str
    latitude: float
    longitude: float
    temperature: float
    humidity: float
    rainfall: float
    source: Literal["openweathermap", "regional_fallback"]
    season: str


class HealthResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    model_loaded: bool
    model_path: str
    message: str


class DiseaseResponse(BaseModel):
    diagnosis: str
    confidence: float
    severity: Literal["None", "Low", "Moderate", "High", "Unknown"]
    analysis_status: Literal["Analyzed", "Uncertain"]
    crop: str
    description: str
    treatment: List[str]
    prevention: List[str]
    visual_features: Dict[str, float]
    disclaimer: str


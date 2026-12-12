"""Market intelligence and hybrid smart-score calculations."""

from dataclasses import dataclass
from typing import Dict, Literal


DemandTrend = Literal["High", "Moderate", "Volatile"]


@dataclass(frozen=True)
class MarketProfile:
    price_per_quintal: float
    demand: DemandTrend
    demand_index: float
    yield_per_acre_quintal: float
    production_cost_per_acre: float
    profit_margin_percent: float


MARKET_PROFILES: Dict[str, MarketProfile] = {
    "Rice": MarketProfile(2450, "High", 92, 22, 25000, 27),
    "Wheat": MarketProfile(2275, "High", 90, 18, 22000, 25),
    "Maize": MarketProfile(2090, "Moderate", 78, 20, 19000, 24),
    "Cotton": MarketProfile(7100, "Moderate", 76, 9, 30000, 29),
    "Jute": MarketProfile(5050, "Moderate", 72, 15, 24000, 22),
    "Chickpea": MarketProfile(5440, "High", 88, 10, 18000, 32),
    "Lentil": MarketProfile(6500, "High", 87, 8, 17500, 34),
    "Mango": MarketProfile(6200, "High", 84, 35, 45000, 38),
    "Banana": MarketProfile(3100, "High", 91, 55, 50000, 33),
    "Coffee": MarketProfile(12500, "Moderate", 75, 12, 55000, 36),
    "Potato": MarketProfile(2100, "Volatile", 68, 80, 42000, 31),
    "Onion": MarketProfile(2800, "Volatile", 64, 90, 38000, 28),
    "Mustard": MarketProfile(5650, "High", 86, 11, 17000, 30),
    "Sugarcane": MarketProfile(340, "High", 89, 300, 65000, 26),
    "Tomato": MarketProfile(3200, "Volatile", 62, 100, 48000, 30),
}


def market_viability(crop: str) -> float:
    profile = MARKET_PROFILES[crop]
    stability = {"High": 100.0, "Moderate": 82.0, "Volatile": 58.0}[profile.demand]
    price_score = min(100.0, (profile.price_per_quintal / 12500) * 100)
    margin_score = min(100.0, profile.profit_margin_percent * 2.2)
    return round(
        0.55 * profile.demand_index
        + 0.25 * stability
        + 0.10 * price_score
        + 0.10 * margin_score,
        2,
    )


def smart_score(agronomy_probability: float, crop: str) -> float:
    agronomy = agronomy_probability * 100
    return round(0.70 * agronomy + 0.30 * market_viability(crop), 2)


def crop_economics(crop: str, land_area_acres: float) -> tuple[float, float]:
    profile = MARKET_PROFILES[crop]
    gross = profile.price_per_quintal * profile.yield_per_acre_quintal * land_area_acres
    net = gross - profile.production_cost_per_acre * land_area_acres
    return round(gross, 2), round(net, 2)


def risk_classification(score: float) -> Literal["Recommended", "Moderately Suitable", "High Risk"]:
    if score >= 75:
        return "Recommended"
    if score >= 55:
        return "Moderately Suitable"
    return "High Risk"


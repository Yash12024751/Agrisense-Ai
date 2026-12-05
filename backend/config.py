"""Central configuration: paths, feature lists and crop metadata."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
ASSETS_DIR = ROOT / "assets"

CROP_CSV = DATA_DIR / "crop_recommendation.csv"
YIELD_CSV = DATA_DIR / "crop_yield.csv"
DB_PATH = DATA_DIR / "history.db"
CROP_MODEL_PATH = MODEL_DIR / "crop_recommender.joblib"
YIELD_MODEL_PATH = MODEL_DIR / "yield_predictor.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"

APP_NAME = "AgriSense AI"
APP_TAGLINE = "Crop yield prediction and recommendation system"
VERSION = "1.0.0"

# ---- Crop recommendation (classification) ----
CROP_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
CROP_TARGET = "label"
CROP_RANGES = {  # (min, max, default, step, unit, help)
    "N": (0, 200, 60, 1, "kg/ha", "Nitrogen content in the soil"),
    "P": (0, 200, 45, 1, "kg/ha", "Phosphorus content in the soil"),
    "K": (0, 250, 40, 1, "kg/ha", "Potassium content in the soil"),
    "temperature": (5.0, 45.0, 25.0, 0.5, "°C", "Average temperature"),
    "humidity": (10.0, 100.0, 65.0, 1.0, "%", "Relative humidity"),
    "ph": (3.5, 9.9, 6.5, 0.1, "", "Soil pH (below 7 acidic, above 7 alkaline)"),
    "rainfall": (20.0, 300.0, 100.0, 1.0, "mm", "Average monthly rainfall"),
}

# Typical per-crop profile (mean values) used to build the training data.
# Modelled on the statistics of the public Kaggle "Crop Recommendation" dataset.
CROP_PROFILES = {
    "rice": (80, 48, 40, 23.7, 82, 6.4, 236),
    "maize": (77, 48, 20, 22.4, 65, 6.25, 85),
    "chickpea": (40, 68, 80, 18.9, 17, 7.3, 80),
    "kidneybeans": (21, 68, 20, 20.0, 21, 5.7, 106),
    "pigeonpeas": (21, 68, 20, 27.7, 48, 5.8, 149),
    "mothbeans": (21, 48, 20, 28.2, 53, 6.8, 51),
    "mungbean": (21, 47, 20, 28.5, 85, 6.7, 48),
    "blackgram": (40, 67, 19, 30.0, 65, 7.1, 68),
    "lentil": (19, 68, 19, 24.5, 65, 6.9, 46),
    "pomegranate": (19, 19, 40, 21.8, 90, 6.4, 108),
    "banana": (100, 82, 50, 27.4, 80, 6.0, 105),
    "mango": (20, 27, 30, 31.2, 50, 5.8, 95),
    "grapes": (23, 133, 200, 23.8, 82, 6.0, 70),
    "watermelon": (99, 17, 50, 25.6, 85, 6.5, 50),
    "muskmelon": (100, 18, 50, 28.7, 92, 6.4, 25),
    "apple": (21, 134, 200, 22.6, 92, 5.9, 113),
    "orange": (20, 16, 10, 22.8, 92, 7.0, 110),
    "papaya": (50, 59, 50, 33.7, 92, 6.7, 143),
    "coconut": (22, 17, 30, 27.4, 95, 6.0, 175),
    "cotton": (118, 46, 20, 24.0, 80, 6.9, 80),
    "jute": (78, 46, 40, 25.0, 80, 6.7, 175),
    "coffee": (101, 29, 30, 25.5, 59, 6.8, 158),
}

CROP_EMOJI = {
    "rice": "🌾", "maize": "🌽", "chickpea": "🫘", "kidneybeans": "🫘", "pigeonpeas": "🫛",
    "mothbeans": "🫘", "mungbean": "🫛", "blackgram": "🫘", "lentil": "🫘", "pomegranate": "🍎",
    "banana": "🍌", "mango": "🥭", "grapes": "🍇", "watermelon": "🍉", "muskmelon": "🍈",
    "apple": "🍏", "orange": "🍊", "papaya": "🥭", "coconut": "🥥", "cotton": "☁️",
    "jute": "🧵", "coffee": "☕", "wheat": "🌾", "soybean": "🫛", "groundnut": "🥜",
    "bajra": "🌾", "jowar": "🌾", "gram": "🫘", "mustard": "🌼", "barley": "🌾",
}

# ---- Yield prediction (regression) ----
YIELD_CAT = ["crop", "state", "season"]
YIELD_NUM = ["rainfall", "temperature", "fertilizer", "pesticide", "soil_quality"]
YIELD_FEATURES = YIELD_CAT + YIELD_NUM
YIELD_TARGET = "yield_t_ha"

# base yield (t/ha), optimal seasonal rainfall (mm), optimal temp (°C), valid seasons
YIELD_CROPS = {
    "Rice": (3.4, 1100, 26, ["Kharif", "Rabi", "Zaid"]),
    "Wheat": (3.4, 400, 19, ["Rabi"]),
    "Maize": (3.1, 650, 24, ["Kharif", "Rabi", "Zaid"]),
    "Cotton": (1.9, 750, 27, ["Kharif"]),
    "Soybean": (1.4, 700, 25, ["Kharif"]),
    "Groundnut": (1.9, 650, 27, ["Kharif", "Rabi"]),
    "Bajra": (1.5, 450, 28, ["Kharif", "Zaid"]),
    "Jowar": (1.3, 500, 27, ["Kharif", "Rabi"]),
    "Gram": (1.1, 350, 21, ["Rabi"]),
    "Mustard": (1.3, 350, 20, ["Rabi"]),
    "Lentil": (1.0, 350, 21, ["Rabi"]),
    "Barley": (2.6, 400, 18, ["Rabi"]),
}
CROP_SEASONS = {c: v[3] for c, v in YIELD_CROPS.items()}
SEASONS = ["Kharif", "Rabi", "Zaid"]

# state -> (productivity factor, wetness factor, temperature offset °C)
STATES = {
    "Punjab": (1.22, 0.75, -1.0), "Haryana": (1.15, 0.75, -0.5), "Uttar Pradesh": (1.02, 0.95, 0.0),
    "Bihar": (0.92, 1.05, 0.5), "West Bengal": (1.00, 1.30, 1.0), "Odisha": (0.88, 1.20, 1.0),
    "Chhattisgarh": (0.85, 1.10, 0.5), "Madhya Pradesh": (0.90, 0.95, 0.5), "Rajasthan": (0.78, 0.55, 2.0),
    "Gujarat": (0.95, 0.70, 2.0), "Maharashtra": (0.88, 0.90, 1.5), "Karnataka": (0.90, 0.95, 1.0),
    "Telangana": (0.95, 0.85, 2.0), "Andhra Pradesh": (1.00, 0.95, 2.0), "Tamil Nadu": (1.08, 0.90, 2.5),
}

SYNTH_NOTE = ("Bundled data is synthetic: generated from agronomic crop profiles modelled on the public "
              "Kaggle Crop Recommendation dataset. Drop your own real CSVs into data/ and retrain.")

TEAM = [  # EDIT THESE with your own details
    {"name": "Your Name", "role": "ML & Backend", "id": "Roll No. 000"},
    {"name": "Teammate Name", "role": "UI & Visualisation", "id": "Roll No. 000"},
]
GUIDE_NAME = "Guide / Faculty Name"
COLLEGE = "Your College Name"

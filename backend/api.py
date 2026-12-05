"""Optional FastAPI layer (separates backend from the Streamlit frontend).

Run:  uvicorn backend.api:app --reload      then open http://127.0.0.1:8000/docs
"""
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend import config as C
from backend.predict import load_metrics, predict_yield, recommend_crop

app = FastAPI(title="AgriSense AI API", version=C.VERSION)


class CropIn(BaseModel):
    N: float = Field(60, ge=0, le=200)
    P: float = Field(45, ge=0, le=200)
    K: float = Field(40, ge=0, le=250)
    temperature: float = Field(25, ge=5, le=45)
    humidity: float = Field(65, ge=10, le=100)
    ph: float = Field(6.5, ge=3.5, le=9.9)
    rainfall: float = Field(100, ge=20, le=300)
    top_k: int = Field(3, ge=1, le=10)


class YieldIn(BaseModel):
    crop: str = "Rice"
    state: str = "Punjab"
    season: str = "Kharif"
    area: float = 1.0
    rainfall: float = 1000
    temperature: float = 26
    fertilizer: float = 120
    pesticide: float = 2
    soil_quality: float = 6
    # allows an optional alias for clients
    note: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok", "app": C.APP_NAME, "version": C.VERSION}


@app.get("/metrics")
def metrics():
    return load_metrics()


@app.post("/recommend-crop")
def recommend(body: CropIn):
    data = body.model_dump()
    top_k = data.pop("top_k")
    try:
        res = recommend_crop(data, top_k)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return [{"crop": r["name"], "confidence": r["confidence"], "fit_score": r["fit_score"]} for r in res]


@app.post("/predict-yield")
def yield_(body: YieldIn):
    data = body.model_dump()
    data.pop("note", None)
    try:
        res = predict_yield(data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    return {k: res[k] for k in ["yield_t_ha", "low", "high", "production_t", "rating", "vs_avg_pct"]}

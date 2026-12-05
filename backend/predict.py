"""Prediction pipeline: validate -> preprocess -> predict -> post-process.

Framework independent: used by the Streamlit UI and by the FastAPI layer.
"""
import functools
import json
import math

import joblib
import numpy as np
import pandas as pd

from backend import config as C
from backend.preprocess import load_yield_data
from backend.tips import get_crop_tips, soil_advice, yield_advice
from backend.utils import emoji, pretty

LABELS = {"N": "Nitrogen (N)", "P": "Phosphorus (P)", "K": "Potassium (K)", "temperature": "Temperature",
          "humidity": "Humidity", "ph": "Soil pH", "rainfall": "Rainfall"}


# ------------------------------------------------------------------ models
@functools.lru_cache(maxsize=1)
def load_models():
    if not (C.CROP_MODEL_PATH.exists() and C.YIELD_MODEL_PATH.exists()):
        from backend.train import train_all
        train_all(tune=False)
    return joblib.load(C.CROP_MODEL_PATH), joblib.load(C.YIELD_MODEL_PATH)


def reload_models():
    load_models.cache_clear()
    crop_avg_yield.cache_clear()


def load_metrics() -> dict:
    return json.loads(C.METRICS_PATH.read_text()) if C.METRICS_PATH.exists() else {}


@functools.lru_cache(maxsize=1)
def crop_avg_yield() -> dict:
    df = load_yield_data()
    return df.groupby("crop")["yield_t_ha"].mean().round(3).to_dict()


# -------------------------------------------------------------- validation
def _num(v):
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def validate_crop_input(values: dict) -> list:
    errors = []
    for f in C.CROP_FEATURES:
        lo, hi = C.CROP_RANGES[f][0], C.CROP_RANGES[f][1]
        x = _num(values.get(f))
        if x is None:
            errors.append(f"{LABELS[f]} is missing or not a number.")
        elif not lo <= x <= hi:
            errors.append(f"{LABELS[f]} must be between {lo} and {hi} (got {x}).")
    return errors


def validate_yield_input(values: dict) -> list:
    errors = []
    if values.get("crop") not in C.YIELD_CROPS:
        errors.append(f"Crop must be one of: {', '.join(C.YIELD_CROPS)}.")
    elif values.get("season") not in C.CROP_SEASONS[values["crop"]]:
        errors.append(f"{values['crop']} is not normally grown in {values.get('season')} season "
                      f"(valid: {', '.join(C.CROP_SEASONS[values['crop']])}).")
    if values.get("state") not in C.STATES:
        errors.append("Please choose a valid state.")
    limits = {"rainfall": (0, 4000), "temperature": (0, 50), "fertilizer": (0, 500),
              "pesticide": (0, 20), "soil_quality": (1, 10)}
    for f, (lo, hi) in limits.items():
        x = _num(values.get(f))
        if x is None:
            errors.append(f"{f.replace('_', ' ').title()} is missing or not a number.")
        elif not lo <= x <= hi:
            errors.append(f"{f.replace('_', ' ').title()} must be between {lo} and {hi} (got {x}).")
    return errors


# ------------------------------------------------------ crop recommendation
def _explain(crop: str, values: dict, profiles: dict) -> tuple:
    mean, std = profiles["mean"][crop], profiles["std"][crop]
    reasons, scores = [], []
    for f in C.CROP_FEATURES:
        m, s = mean[f], max(std[f], 1e-6)
        z = (values[f] - m) / s
        lo, hi = m - 1.5 * s, m + 1.5 * s
        unit = C.CROP_RANGES[f][4]
        status = "ideal" if abs(z) <= 1.5 else ("low" if z < 0 else "high")
        scores.append(max(0.0, 1 - abs(z) / 4))
        text = {"ideal": f"{LABELS[f]} {values[f]:g} {unit} is in the ideal range ({lo:.0f}-{hi:.0f}).",
                "low": f"{LABELS[f]} {values[f]:g} {unit} is lower than ideal (~{m:.0f}).",
                "high": f"{LABELS[f]} {values[f]:g} {unit} is higher than ideal (~{m:.0f})."}[status]
        reasons.append({"feature": f, "status": status, "text": text.replace("  ", " ")})
    return reasons, round(float(np.mean(scores)) * 100, 1)


def recommend_crop(values: dict, top_k: int = 3) -> list:
    errors = validate_crop_input(values)
    if errors:
        raise ValueError(" ".join(errors))
    bundle, _ = load_models()
    model, classes, profiles = bundle["model"], bundle["classes"], bundle["profiles"]
    X = pd.DataFrame([[float(values[f]) for f in C.CROP_FEATURES]], columns=C.CROP_FEATURES)
    proba = model.predict_proba(X)[0]
    out = []
    for i in np.argsort(proba)[::-1][:top_k]:
        crop = classes[i]
        reasons, fit = _explain(crop, values, profiles)
        out.append({"crop": crop, "name": pretty(crop), "emoji": emoji(crop),
                    "confidence": round(float(proba[i]) * 100, 2), "fit_score": fit,
                    "reasons": reasons, "tips": get_crop_tips(crop)})
    return out


def crop_probabilities(values: dict) -> pd.DataFrame:
    bundle, _ = load_models()
    X = pd.DataFrame([[float(values[f]) for f in C.CROP_FEATURES]], columns=C.CROP_FEATURES)
    p = bundle["model"].predict_proba(X)[0]
    return (pd.DataFrame({"crop": [pretty(c) for c in bundle["classes"]], "probability": p * 100})
            .sort_values("probability", ascending=False).reset_index(drop=True))


def soil_summary(values: dict) -> list:
    return soil_advice(values["N"], values["P"], values["K"], values["ph"], values["temperature"],
                       values["humidity"], values["rainfall"])


# --------------------------------------------------------- yield prediction
def _interval(pipe, resid_std, X):
    prep, rf = pipe.named_steps["prep"], pipe.named_steps["model"]
    Xt = prep.transform(X)
    Xt = Xt.toarray() if hasattr(Xt, "toarray") else Xt
    trees = np.array([t.predict(Xt) for t in rf.estimators_])
    mean = trees.mean(axis=0)
    s = np.sqrt(trees.std(axis=0) ** 2 + resid_std ** 2)
    return mean, np.clip(mean - 1.28 * s, 0, None), mean + 1.28 * s


def _yield_frame(values_list: list) -> pd.DataFrame:
    return pd.DataFrame([{f: v[f] for f in C.YIELD_FEATURES} for v in values_list])


def predict_yield(values: dict) -> dict:
    errors = validate_yield_input(values)
    if errors:
        raise ValueError(" ".join(errors))
    _, ybundle = load_models()
    mean, low, high = _interval(ybundle["pipeline"], ybundle["resid_std"], _yield_frame([values]))
    y, lo, hi = float(mean[0]), float(low[0]), float(high[0])
    avg = crop_avg_yield().get(values["crop"], y)
    vs = (y / avg - 1) * 100 if avg else 0.0
    rating = ("Excellent" if vs >= 15 else "Good" if vs >= 3 else "Average" if vs >= -10
              else "Below average")
    area = float(values.get("area", 1) or 1)
    return {"yield_t_ha": round(y, 3), "low": round(lo, 3), "high": round(hi, 3),
            "production_t": round(y * area, 2), "area": area, "avg_crop_yield": round(avg, 3),
            "vs_avg_pct": round(vs, 1), "rating": rating,
            "advice": yield_advice(values), "tips": get_crop_tips(values["crop"])}


def sweep_yield(values: dict, feature: str, grid) -> pd.DataFrame:
    """What-if analysis: vary one numeric input and predict yield for each value."""
    _, yb = load_models()
    rows = [{**values, feature: float(g)} for g in grid]
    return pd.DataFrame({feature: list(grid), "yield_t_ha": yb["pipeline"].predict(_yield_frame(rows))})


def compare_crops(values: dict) -> pd.DataFrame:
    """Predicted yield of every crop valid for the chosen season under the same conditions."""
    _, yb = load_models()
    crops = [c for c, s in C.CROP_SEASONS.items() if values["season"] in s]
    rows = [{**values, "crop": c} for c in crops]
    pred = yb["pipeline"].predict(_yield_frame(rows))
    avg = crop_avg_yield()
    return (pd.DataFrame({"crop": crops, "predicted_yield": pred.round(3),
                          "typical_yield": [avg.get(c, np.nan) for c in crops]})
            .sort_values("predicted_yield", ascending=False).reset_index(drop=True))


# ------------------------------------------------------------------- batch
def detect_mode(df: pd.DataFrame):
    cols = set(df.columns)
    if set(C.CROP_FEATURES) <= cols:
        return "recommend"
    if set(C.YIELD_FEATURES) <= cols:
        return "yield"
    return None


def batch_recommend(df: pd.DataFrame) -> pd.DataFrame:
    bundle, _ = load_models()
    out = df.copy()
    X = out[C.CROP_FEATURES].apply(pd.to_numeric, errors="coerce")
    ok = X.notna().all(axis=1)
    for f in C.CROP_FEATURES:
        lo, hi = C.CROP_RANGES[f][:2]
        ok &= X[f].between(lo, hi)
    out["status"] = np.where(ok, "ok", "invalid input")
    for c in ["recommended_crop", "confidence_%", "second_choice", "third_choice"]:
        out[c] = np.nan if c == "confidence_%" else ""
    if ok.any():
        proba = bundle["model"].predict_proba(X[ok])
        cls = np.array([pretty(c) for c in bundle["classes"]])
        order = np.argsort(proba, axis=1)[:, ::-1]
        out.loc[ok, "recommended_crop"] = cls[order[:, 0]]
        out.loc[ok, "confidence_%"] = (proba[np.arange(len(proba)), order[:, 0]] * 100).round(1)
        out.loc[ok, "second_choice"] = cls[order[:, 1]]
        out.loc[ok, "third_choice"] = cls[order[:, 2]]
    return out


def batch_yield(df: pd.DataFrame) -> pd.DataFrame:
    _, yb = load_models()
    out = df.copy()
    for c in C.YIELD_CAT:
        out[c] = out[c].astype(str).str.strip().str.title()
    for c in C.YIELD_NUM:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    ok = out[C.YIELD_NUM].notna().all(axis=1) & out["crop"].isin(C.YIELD_CROPS) & out["state"].isin(C.STATES)
    ok &= pd.Series([s in C.CROP_SEASONS.get(c, []) for c, s in zip(out["crop"], out["season"])], index=out.index)
    out["status"] = np.where(ok, "ok", "invalid input")
    out["predicted_yield_t_ha"] = np.nan
    if ok.any():
        mean, low, high = _interval(yb["pipeline"], yb["resid_std"], out.loc[ok, C.YIELD_FEATURES])
        out.loc[ok, "predicted_yield_t_ha"] = mean.round(3)
        out.loc[ok, "low_t_ha"] = low.round(3)
        out.loc[ok, "high_t_ha"] = high.round(3)
        if "area" in out.columns or "area_ha" in out.columns:
            a = pd.to_numeric(out.get("area_ha", out.get("area")), errors="coerce")
            out.loc[ok, "production_t"] = (mean * a[ok]).round(2)
    return out

"""Synthetic dataset generators (used when no real CSV is placed in data/)."""
import numpy as np
import pandas as pd

from backend import config as C


def make_crop_data(n_per_crop: int = 100, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for crop, (n, p, k, t, h, ph, r) in C.CROP_PROFILES.items():
        df = pd.DataFrame({
            "N": rng.normal(n, max(4, 0.12 * n), n_per_crop),
            "P": rng.normal(p, max(4, 0.10 * p), n_per_crop),
            "K": rng.normal(k, max(3, 0.10 * k), n_per_crop),
            "temperature": rng.normal(t, 2.0, n_per_crop),
            "humidity": rng.normal(h, 4.0 if h > 30 else 2.5, n_per_crop),
            "ph": rng.normal(ph, 0.3, n_per_crop),
            "rainfall": rng.normal(r, max(5, 0.15 * r), n_per_crop),
        })
        df["label"] = crop
        rows.append(df)
    out = pd.concat(rows, ignore_index=True)
    out[["N", "P", "K"]] = out[["N", "P", "K"]].clip(0, 250).round(0).astype(int)
    out["temperature"] = out["temperature"].clip(8, 44).round(2)
    out["humidity"] = out["humidity"].clip(14, 100).round(2)
    out["ph"] = out["ph"].clip(3.5, 9.9).round(2)
    out["rainfall"] = out["rainfall"].clip(20, 300).round(2)
    return out.sample(frac=1, random_state=seed).reset_index(drop=True)


def make_yield_data(n: int = 7000, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    crops = list(C.YIELD_CROPS)
    states = list(C.STATES)
    rows = []
    for _ in range(n):
        crop = str(rng.choice(crops))
        base, rain_opt, temp_opt, seasons = C.YIELD_CROPS[crop]
        state = str(rng.choice(states))
        sf, wet, toff = C.STATES[state]
        season = str(rng.choice(seasons))
        year = int(rng.integers(2000, 2024))
        rain = max(40, rng.normal(rain_opt * wet, 0.30 * rain_opt))
        temp = rng.normal(temp_opt + toff * 0.6, 3.0)
        fert = float(np.clip(rng.normal(110, 55), 10, 260))
        pest = float(np.clip(rng.gamma(2.0, 1.0), 0, 8))
        soil = float(np.clip(rng.normal(6.2, 1.7), 1, 10))
        area = float(np.clip(rng.lognormal(3.6, 1.0), 1, 2500))
        r_resp = 0.35 + 0.65 * np.exp(-((rain - rain_opt) / (0.55 * rain_opt)) ** 2)
        t_resp = 0.40 + 0.60 * np.exp(-((temp - temp_opt) / 6.0) ** 2)
        f_resp = 0.70 + 0.40 * (1 - np.exp(-fert / 90)) - 0.10 * np.clip((fert - 180) / 100, 0, 1)
        p_resp = 0.90 + 0.10 * (1 - np.exp(-pest / 1.5))
        s_resp = 0.70 + 0.04 * soil
        season_f = 1.0 if season == seasons[0] else 0.92
        trend = 1 + 0.012 * (year - 2000)
        y = base * sf * r_resp * t_resp * f_resp * p_resp * s_resp * season_f * trend
        y *= rng.lognormal(0, 0.06)
        rows.append((crop, state, season, year, round(area, 1), round(rain, 1), round(temp, 1),
                     round(fert, 1), round(pest, 2), round(soil, 1), round(y, 3)))
    return pd.DataFrame(rows, columns=["crop", "state", "season", "year", "area_ha", "rainfall",
                                       "temperature", "fertilizer", "pesticide", "soil_quality",
                                       "yield_t_ha"])


def ensure_data(force: bool = False):
    C.DATA_DIR.mkdir(exist_ok=True)
    if force or not C.CROP_CSV.exists():
        make_crop_data().to_csv(C.CROP_CSV, index=False)
    if force or not C.YIELD_CSV.exists():
        make_yield_data().to_csv(C.YIELD_CSV, index=False)

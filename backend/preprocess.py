"""Data loading and cleaning: missing values, duplicates, outliers, type fixes."""
import pandas as pd

from backend import config as C
from backend.data_gen import ensure_data


def _winsorize(df: pd.DataFrame, cols, factor: float = 3.0) -> pd.DataFrame:
    """Clip extreme outliers to the IQR fences (keeps rows, limits their influence)."""
    for c in cols:
        q1, q3 = df[c].quantile(0.25), df[c].quantile(0.75)
        iqr = q3 - q1
        df[c] = df[c].clip(q1 - factor * iqr, q3 + factor * iqr)
    return df


def clean_crop_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    missing = [c for c in C.CROP_FEATURES + [C.CROP_TARGET] if c not in df.columns]
    if missing:
        raise ValueError(f"Crop dataset is missing columns: {missing}")
    df = df.dropna(subset=[C.CROP_TARGET]).drop_duplicates()
    for c in C.CROP_FEATURES:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        df[c] = df[c].fillna(df[c].median())
    df[C.CROP_TARGET] = df[C.CROP_TARGET].astype(str).str.strip().str.lower()
    return _winsorize(df, C.CROP_FEATURES).reset_index(drop=True)


def clean_yield_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    need = C.YIELD_FEATURES + [C.YIELD_TARGET]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise ValueError(f"Yield dataset is missing columns: {missing}")
    df = df.dropna(subset=[C.YIELD_TARGET]).drop_duplicates()
    for c in C.YIELD_NUM + [C.YIELD_TARGET]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        df[c] = df[c].fillna(df[c].median())
    for c in C.YIELD_CAT:
        df[c] = df[c].astype(str).str.strip().str.title()
    df = df[df[C.YIELD_TARGET] > 0]
    return _winsorize(df, C.YIELD_NUM).reset_index(drop=True)


def load_crop_data() -> pd.DataFrame:
    ensure_data()
    return clean_crop_df(pd.read_csv(C.CROP_CSV))


def load_yield_data() -> pd.DataFrame:
    ensure_data()
    return clean_yield_df(pd.read_csv(C.YIELD_CSV))

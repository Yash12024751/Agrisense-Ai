"""Model training: crop classifier + yield regressor, with comparison, CV and tuning.

Run:  python -m backend.train
"""
import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
                             mean_squared_error, precision_score, r2_score, recall_score)
from sklearn.model_selection import RandomizedSearchCV, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from backend import config as C
from backend.preprocess import load_crop_data, load_yield_data

SEED = 42


def _log(msg):
    print(f"[train] {msg}", flush=True)


# --------------------------------------------------------------------------
# Crop recommendation (classification)
# --------------------------------------------------------------------------
def train_crop_model(tune: bool = True) -> dict:
    df = load_crop_data()
    X, y = df[C.CROP_FEATURES], df[C.CROP_TARGET]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)

    candidates = {
        "Random Forest": RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=-1),
        "Decision Tree": DecisionTreeClassifier(random_state=SEED),
        "KNN": Pipeline([("s", StandardScaler()), ("m", KNeighborsClassifier(n_neighbors=5))]),
        "Naive Bayes": GaussianNB(),
        "Logistic Regression": Pipeline([("s", StandardScaler()),
                                         ("m", LogisticRegression(max_iter=2000))]),
    }
    comparison = []
    for name, model in candidates.items():
        cv = cross_val_score(model, Xtr, ytr, cv=5, scoring="accuracy", n_jobs=-1)
        model.fit(Xtr, ytr)
        pred = model.predict(Xte)
        comparison.append({"Model": name, "CV Accuracy": round(cv.mean(), 4),
                           "Test Accuracy": round(accuracy_score(yte, pred), 4),
                           "F1 (weighted)": round(f1_score(yte, pred, average="weighted"), 4)})
        _log(f"crop  {name:20s} cv={cv.mean():.4f} test={comparison[-1]['Test Accuracy']:.4f}")

    # Hyper-parameter tuning for the final model (Random Forest)
    rf = RandomForestClassifier(random_state=SEED, n_jobs=-1)
    if tune:
        search = RandomizedSearchCV(
            rf, {"n_estimators": [150, 250, 350], "max_depth": [None, 12, 20],
                 "min_samples_leaf": [1, 2, 3], "max_features": ["sqrt", "log2"]},
            n_iter=8, cv=3, scoring="accuracy", random_state=SEED, n_jobs=-1)
        search.fit(Xtr, ytr)
        best, best_params = search.best_estimator_, search.best_params_
    else:
        best, best_params = rf.fit(Xtr, ytr), {}
    pred = best.predict(Xte)
    classes = list(best.classes_)

    # per-crop statistics -> used for "why this crop" explanations and radar charts
    g = df.groupby(C.CROP_TARGET)[C.CROP_FEATURES]
    profiles = {"mean": g.mean().round(3).to_dict("index"), "std": g.std().round(3).to_dict("index")}

    metrics = {
        "task": "Crop recommendation (classification)",
        "final_model": "Random Forest (tuned)", "best_params": best_params,
        "accuracy": round(accuracy_score(yte, pred), 4),
        "precision": round(precision_score(yte, pred, average="weighted", zero_division=0), 4),
        "recall": round(recall_score(yte, pred, average="weighted", zero_division=0), 4),
        "f1": round(f1_score(yte, pred, average="weighted"), 4),
        "cv_accuracy": round(cross_val_score(best, X, y, cv=5, n_jobs=-1).mean(), 4),
        "n_train": len(Xtr), "n_test": len(Xte), "n_classes": len(classes),
        "classes": classes, "confusion_matrix": confusion_matrix(yte, pred, labels=classes).tolist(),
        "feature_importance": dict(zip(C.CROP_FEATURES, np.round(best.feature_importances_, 4).tolist())),
        "comparison": comparison,
    }
    joblib.dump({"model": best, "classes": classes, "profiles": profiles}, C.CROP_MODEL_PATH, compress=3)
    return metrics


# --------------------------------------------------------------------------
# Yield prediction (regression)
# --------------------------------------------------------------------------
def _prep() -> ColumnTransformer:
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), C.YIELD_CAT),
        ("num", StandardScaler(), C.YIELD_NUM),
    ])


def _aggregate_importance(names, importances) -> dict:
    out = {f: 0.0 for f in C.YIELD_FEATURES}
    for n, imp in zip(names, importances):
        n = n.split("__", 1)[-1]
        for f in C.YIELD_FEATURES:
            if n == f or n.startswith(f + "_"):
                out[f] += float(imp)
                break
    return {k: round(v, 4) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


def train_yield_model(tune: bool = True) -> dict:
    df = load_yield_data()
    X, y = df[C.YIELD_FEATURES], df[C.YIELD_TARGET]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=SEED)

    candidates = {
        "Linear Regression": LinearRegression(),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=250, max_depth=4, random_state=SEED),
        "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=14, min_samples_leaf=4,
                                               random_state=SEED, n_jobs=-1),
    }
    comparison = []
    for name, model in candidates.items():
        pipe = Pipeline([("prep", _prep()), ("model", model)]).fit(Xtr, ytr)
        p = pipe.predict(Xte)
        comparison.append({"Model": name, "R²": round(r2_score(yte, p), 4),
                           "RMSE": round(float(np.sqrt(mean_squared_error(yte, p))), 4),
                           "MAE": round(mean_absolute_error(yte, p), 4)})
        _log(f"yield {name:20s} r2={comparison[-1]['R²']:.4f}")

    # Final model: tuned Random Forest (tree ensemble -> gives a prediction interval)
    pipe = Pipeline([("prep", _prep()), ("model", RandomForestRegressor(random_state=SEED, n_jobs=-1))])
    if tune:
        search = RandomizedSearchCV(
            pipe, {"model__n_estimators": [100, 150], "model__max_depth": [10, 14, 18],
                   "model__min_samples_leaf": [3, 5, 8], "model__max_features": [0.6, 0.8, 1.0]},
            n_iter=6, cv=3, scoring="r2", random_state=SEED, n_jobs=-1)
        search.fit(Xtr, ytr)
        best = search.best_estimator_
        best_params = {k.replace("model__", ""): v for k, v in search.best_params_.items()}
    else:
        pipe.set_params(model__n_estimators=100, model__max_depth=14, model__min_samples_leaf=5)
        best, best_params = pipe.fit(Xtr, ytr), {}
    p = best.predict(Xte)
    resid_std = float(np.std(yte - p))

    rng = np.random.default_rng(SEED)
    idx = rng.choice(len(yte), size=min(400, len(yte)), replace=False)
    prep, rf = best.named_steps["prep"], best.named_steps["model"]
    metrics = {
        "task": "Yield prediction (regression)", "final_model": "Random Forest (tuned)",
        "best_params": best_params,
        "r2": round(r2_score(yte, p), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(yte, p))), 4),
        "mae": round(mean_absolute_error(yte, p), 4),
        "cv_r2": round(float(cross_val_score(best, X, y, cv=3, scoring="r2", n_jobs=-1).mean()), 4),
        "n_train": len(Xtr), "n_test": len(Xte), "resid_std": round(resid_std, 4),
        "feature_importance": _aggregate_importance(prep.get_feature_names_out(), rf.feature_importances_),
        "comparison": comparison,
        "actual_vs_pred": {"actual": np.round(yte.values[idx], 3).tolist(),
                           "predicted": np.round(p[idx], 3).tolist()},
    }
    joblib.dump({"pipeline": best, "resid_std": resid_std}, C.YIELD_MODEL_PATH, compress=3)
    return metrics


def train_all(tune: bool = True) -> dict:
    C.MODEL_DIR.mkdir(exist_ok=True)
    t0 = time.time()
    metrics = {"crop": train_crop_model(tune), "yield": train_yield_model(tune)}
    metrics["trained_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    metrics["seconds"] = round(time.time() - t0, 1)
    C.METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    _log(f"done in {metrics['seconds']}s")
    return metrics


if __name__ == "__main__":
    train_all()

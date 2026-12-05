# 🌱 AgriSense AI: Crop Yield Prediction and Recommendation System

A complete Python / Machine Learning / Streamlit capstone project. It recommends suitable crops from soil and weather data,
predicts crop yield with a likely range, and includes charts, reports, batch predictions, history, Hindi and dark mode.

## Quick start

```bash
# 1. Unzip and open a terminal in the project folder
# 2. (Recommended) create a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows      |   source .venv/bin/activate   # Mac / Linux
# 3. Install and run
pip install -r requirements.txt
streamlit run app.py
```
Or just double-click `run.bat` (Windows) / run `./run.sh` (Mac/Linux). The app opens at http://localhost:8501.
Trained models are included. If `models/` is empty the app trains them automatically on first start (about 30 seconds).

## Features

| Page | What it does |
|---|---|
| Home | Hero, key statistics, feature overview, how it works |
| Crop Recommendation | 7 soil/weather inputs, top 3 crops with confidence and field-fit score, reasons, radar chart, soil health, tips, PDF/CSV report |
| Yield Prediction | Crop, state, season, area, rainfall, temperature, fertiliser, pesticide, soil quality. Gives t/ha, likely range, total production, what-if analysis, crop comparison, advice, PDF/CSV |
| Insights | Yield trends, crop and state comparisons, state x crop heatmap, rainfall and fertiliser response, correlation heatmaps, soil profiles, feature importance |
| Model Performance | Accuracy, precision, recall, F1, R², RMSE, MAE, confusion matrix, model comparison, residuals, retrain and upload your own data |
| Batch Upload | Upload CSV, auto-detect type, validate rows, predict all, chart and download results |
| Weather & Tips | Live 7-day forecast (Open-Meteo, no key needed), send values to the recommender, crop / season / soil advice |
| History | SQLite log of every prediction, filter, export, clear |
| About | Objectives, architecture, stack, data notes, limitations, future scope, team |

Navigation: top navbar (all pages) + sidebar (language, dark mode, quick facts, shortcuts) + footer on every page.
Responsive: cards and grids reflow for phone, tablet and desktop; Streamlit columns stack on small screens.

## Project structure

```
agrisense-ai/
├── app.py                  # entry: navbar, sidebar, theme, footer
├── ui.py                   # shared UI helpers (cards, hero, chart styling)
├── views/                  # one file per page
├── backend/
│   ├── config.py           # paths, features, crop metadata, team details
│   ├── data_gen.py         # synthetic dataset generators
│   ├── preprocess.py       # cleaning: missing values, duplicates, outliers, types
│   ├── train.py            # model comparison, CV, hyper-parameter tuning, saving
│   ├── predict.py          # validate -> predict -> post-process (+ batch, what-if)
│   ├── tips.py             # rule-based farming advice
│   ├── db.py / report.py   # SQLite history / PDF reports
│   ├── i18n.py             # English + Hindi strings
│   └── api.py              # optional FastAPI endpoints
├── assets/                 # style.css, dark.css, logo
├── data/                   # crop_recommendation.csv, crop_yield.csv
├── models/                 # trained .joblib files + metrics.json
├── tests/test_smoke.py     # loads every page and runs the main flows
└── docs/PROJECT_GUIDE.md   # viva Q&A, PPT and report outlines, notebook outline
```

## Datasets (important, read this)
The bundled CSVs are **synthetic**. They are generated from agronomic crop profiles modelled on the public Kaggle
*Crop Recommendation* dataset (22 crops) plus a rule-based yield simulator (12 crops, 15 states, 2000-2023). They let the project run
offline and consistently. For a stronger submission, replace them with real data:

1. Crop recommendation: Kaggle "Crop Recommendation Dataset" (columns N, P, K, temperature, humidity, ph, rainfall, label).
2. Yield: "Crop Production in India" / FAO / data.gov.in, reshaped to the columns `crop, state, season, rainfall, temperature, fertilizer, pesticide, soil_quality, yield_t_ha`.
3. Open **Model Performance → Retrain / your own data**, upload the CSV, save, then retrain. (Or overwrite the files in `data/` and run `python -m backend.train`.)

Say clearly in your report which data you used. Accuracy on synthetic data is higher than you should expect on real data.

## Commands

```bash
streamlit run app.py                 # the app
python -m backend.train              # retrain both models (about 2 minutes)
python tests/test_smoke.py           # test all pages
uvicorn backend.api:app --reload     # optional REST API, docs at /docs
```

## Deploy on Streamlit Community Cloud (free)
1. Push this folder to a GitHub repository (include `models/` and `data/`).
2. Go to https://share.streamlit.io → New app → choose the repo, branch `main`, main file `app.py`.
3. Deploy. Cloud storage is temporary, so history resets on restart.

## Customise
- Team, college and guide names: `backend/config.py` (`TEAM`, `COLLEGE`, `GUIDE_NAME`).
- Colours and fonts: `assets/style.css`. Translations: `backend/i18n.py`. Crop tips: `backend/tips.py`.

## Screenshots
Add screenshots of each page here for your report: `docs/screenshots/home.png`, `recommend.png`, ...

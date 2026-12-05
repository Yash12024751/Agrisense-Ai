import streamlit as st

import ui
from backend import config as C
from backend.predict import load_metrics
from ui import t

ui.page_header(t("about_title"), f"{C.APP_NAME}: {C.APP_TAGLINE}.", "ℹ️")
m = load_metrics()

st.markdown("""AgriSense AI predicts crop yield from environmental factors such as rainfall, temperature, soil quality and nutrients,
and recommends suitable crops for a field using machine learning. It is designed to help farmers make data-driven decisions
and improve productivity.""")

st.subheader("Objectives")
ui.card_grid([("🎯", "Recommend", "Suggest the best crops for given soil nutrients, pH, temperature, humidity and rainfall."),
              ("📈", "Predict", "Estimate yield per hectare with a likely range and total production."),
              ("🧭", "Explain", "Show why a crop fits and what to change when it does not."),
              ("🧰", "Be usable", "Responsive interface, Hindi support, PDF reports, batch uploads and history.")])

st.subheader("Architecture")
st.html("""<ol class="ag-steps"><li><b>Data layer.</b> CSV datasets in <code>data/</code>, cleaned in <code>backend/preprocess.py</code> (missing values, duplicates, outlier clipping, encoding, scaling).</li>
<li><b>Model layer.</b> <code>backend/train.py</code> compares several algorithms with cross-validation, tunes a Random Forest with RandomizedSearchCV and saves it with joblib.</li>
<li><b>Prediction layer.</b> <code>backend/predict.py</code> validates input, runs the pipeline and post-processes results (confidence, reasons, ranges). An optional FastAPI layer exposes it as a REST API.</li>
<li><b>Presentation layer.</b> Streamlit multipage app with navbar, sidebar, Plotly charts, reports and a SQLite history.</li></ol>""")

st.subheader("Technology stack")
ui.card_grid([("🐍", "Python 3.10+", "pandas, NumPy for data handling."), ("🤖", "scikit-learn", "Random Forest, Gradient Boosting, Logistic Regression, KNN, Naive Bayes."),
              ("🖥️", "Streamlit", "Multipage UI with a top navbar, sidebar and custom CSS."), ("📊", "Plotly", "Interactive heatmaps, scatter, box, radar and gauge charts."),
              ("🗄️", "SQLite + FPDF2", "Prediction history and downloadable PDF reports."), ("⚡", "FastAPI (optional)", "REST endpoints /recommend-crop and /predict-yield.")], wide=False)

st.subheader("Data")
st.warning(C.SYNTH_NOTE, icon="⚠️")
st.markdown("""For real results, download the **Crop Recommendation Dataset** (Kaggle, Atharva Ingle) and a **Crop Production in India** or
FAO yield dataset, reshape them to the columns shown on the Model Performance page, then use *Retrain / your own data*.""")
if m:
    st.caption(f"Current models trained on {m['crop']['n_train'] + m['crop']['n_test']:,} crop rows and "
               f"{m['yield']['n_train'] + m['yield']['n_test']:,} yield rows.")

st.subheader("Limitations")
st.markdown("- Predictions come from a statistical model and cannot account for pests, floods, market prices or management skill.\n"
            "- Yield accuracy depends on how close the training data is to your region.\n- Treat results as decision support, not a guarantee.")

st.subheader("Future scope")
ui.card_grid([("🛰️", "Satellite data", "Add NDVI and soil-moisture features."), ("📱", "SMS and WhatsApp", "Deliver advice to farmers without smartphones."),
              ("🌐", "More languages", "Add Marathi, Tamil, Telugu, Punjabi and more."), ("🧪", "Disease detection", "Leaf-image classification for early disease alerts."),
              ("💹", "Market prices", "Combine yield with mandi price forecasts for profit estimates."), ("🧠", "Deep learning", "LSTM models for time-series yield forecasting.")], wide=False)

st.subheader("Team")
cols = st.columns(len(C.TEAM))
for col, p in zip(cols, C.TEAM):
    col.html(f'<div class="ag-card"><span class="ag-icon">🧑‍🎓</span><h4>{ui.esc(p["name"])}</h4><p>{ui.esc(p["role"])}<br>{ui.esc(p["id"])}</p></div>')
st.caption(f"{C.COLLEGE} | Guide: {C.GUIDE_NAME}. Edit these details in backend/config.py.")

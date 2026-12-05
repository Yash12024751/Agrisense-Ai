# AgriSense AI: Project Guide (viva, PPT, report, notebook)

## 1. Ten likely viva questions
1. **Why Random Forest?** It handles non-linear relations and mixed features, needs little scaling, resists overfitting through averaging, gives feature importance and, for regression, the spread of its trees gives a prediction range.
2. **Classification vs regression here?** Crop recommendation is classification (which crop). Yield prediction is regression (how many tons per hectare).
3. **How did you avoid overfitting?** Train/test split, 5-fold cross-validation, limited tree depth and minimum leaf size, and RandomizedSearchCV for tuning.
4. **What metrics did you use and why?** Accuracy, precision, recall, F1 and a confusion matrix for classification (many classes). R², RMSE and MAE for regression. RMSE penalises big errors, MAE is in the same unit as yield.
5. **How do you pre-process data?** Remove duplicates, convert types, fill missing values with the median, clip outliers to IQR fences, one-hot encode state/crop/season, scale numeric features.
6. **How is the yield range computed?** The spread of predictions across all trees is combined with the model's test error: range = prediction ± 1.28 × combined standard deviation (about an 80% interval).
7. **What does the confidence % mean?** The share of trees voting for that crop (predict_proba). It is a model score, not a guarantee.
8. **Which features matter most?** See the Feature Importance charts: for yield, crop type, rainfall and state; for crop recommendation, rainfall, humidity, K and P.
9. **What are the limitations?** Bundled data is synthetic, no pest/disease/market data, regional differences, climate change drift. Retrain with real data to improve.
10. **How would you improve it?** Real multi-year data, satellite NDVI and soil moisture, XGBoost/LightGBM, SHAP explanations, mobile app, more languages.

Extra: *Why a separate backend folder?* Keeps ML logic independent of the UI so the same functions power Streamlit and the FastAPI layer. *Why joblib?* Efficient saving of scikit-learn models with large NumPy arrays.

## 2. PPT outline (12 slides)
Title and team → Problem statement → Objectives → Literature / existing systems → System architecture → Dataset and pre-processing → Models and tuning → Results (metrics, confusion matrix) → Live demo or screenshots → Advantages and limitations → Future scope → Conclusion and Q&A.

## 3. Report outline
1. Introduction (background, problem, objectives, scope)
2. Literature review (crop recommendation and yield prediction papers, gaps)
3. System analysis and design (requirements, architecture, data flow, module list)
4. Methodology (data, pre-processing, algorithms, evaluation, tuning)
5. Implementation (tools, folder structure, key code, UI screenshots)
6. Results and discussion (tables and charts from the Model Performance page, comparison)
7. Testing (smoke tests, validation cases, sample inputs/outputs)
8. Conclusion  9. Future scope  10. References  11. Appendix (code, dataset description)

## 4. Notebook outline (notebooks/eda_and_training.ipynb)
1. Imports and load both CSVs → 2. `df.info()`, `describe()`, missing values → 3. Distributions and boxplots → 4. Correlation heatmap → 5. Crop-wise NPK profiles → 6. Yield by crop, state, year → 7. Cleaning (call `backend.preprocess`) → 8. Train/test split → 9. Compare models → 10. Tune with RandomizedSearchCV → 11. Evaluate (confusion matrix, residuals) → 12. Feature importance → 13. Save model with joblib.

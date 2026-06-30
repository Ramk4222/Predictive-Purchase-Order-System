# Pizza Inventory Management — Sales Forecasting & Ingredient Purchase Planner

An end-to-end ML + Streamlit app that predicts future pizza sales and automatically converts those predictions into an ingredient purchase list — helping a pizzeria plan inventory ahead of demand instead of reacting to it.

> **Demo:** This app connects to a local MySQL database and runs on `localhost`, so it can't be hosted on a public link. A screen recording of the app in action is included instead of a live demo link — see the `demo` section/video attached to this repo.

## Problem

Pizzerias need to know not just *what* will sell, but *how much of each raw ingredient* to buy. Manually translating a sales forecast into a shopping list is slow and error-prone. This project automates that pipeline: forecast → ingredient quantity → purchase order.

## What It Does

1. User selects pizza name(s), category, size, and a date in the Streamlit UI.
2. The app builds a future feature set (weekday, month, season, weekday/weekend, holiday flag) for the next 30 days from the chosen date.
3. A trained classifier predicts expected **quantity sold** for each pizza/day combination.
4. Predicted quantities are aggregated per pizza and joined against an ingredient-per-pizza lookup table to compute **total ingredient demand**.
5. Results are written to a MySQL database (`quantity_need` and `ingredients_purchase` tables, batch-tracked) and made available as downloadable CSVs directly from the app.

## Project Structure

| File | Purpose |
|---|---|
| `project_5.ipynb` | Data cleaning, feature engineering, model training, and the ingredient-aggregation logic (developed and validated here first) |
| `streamd.py` | Streamlit front end that loads the trained model/encoders and runs the same pipeline interactively |
| `encoder_ivers.pkl` | Pickled `LabelEncoder`s for categorical features (season, day type, holiday flag, pizza category/size/name) |
| `Model.pkl` | Trained classifier used for sales prediction |

## ML Pipeline (from `project_5.ipynb`)

**Data prep**
- Merged raw pizza sales and pizza metadata, cleaned nulls, parsed order dates
- Engineered `Weekday`, `Month`, `season` (Winter/Summer/Monsoon/Autumn), `Day_type` (Weekday/Weekend), and `Day_sales` (Holiday/Normalday based on a fixed 2015 holiday calendar)
- Label-encoded categorical columns (`season`, `Day_type`, `Day_sales`, `pizza_category`, `pizza_size`, `pizza_name`) and saved the encoders for reuse at inference time

**Modeling**
- Target: `quantity` (units sold) treated as a classification problem
- Models tried: `RandomForestClassifier`, `DecisionTreeClassifier` (LightGBM/XGBoost imported for experimentation)
- Final model: **RandomForestClassifier** (`n_estimators=75`, `max_depth=30`)

**Results**

| Metric | Score |
|---|---|
| Accuracy | 98.0% |
| MAPE | ~1.05% |

> Note: the class distribution for `quantity` is heavily imbalanced (most orders are quantity = 1), so accuracy alone is optimistic — minority quantity classes (2, 3, 4) currently have 0 recall. See *Improvements* below.

**Ingredient projection**
- Built a future grid (pizza size × category × name × next 30 days) and generated the same engineered features
- Predicted sales per pizza per day, aggregated to total predicted units per pizza
- Pivoted a `pizza_ingredients` table to get grams-per-ingredient per pizza, then multiplied by predicted units to get total ingredient demand

## Streamlit App (`streamd.py`)

- Interactive selectors for pizza name, category, size, and date
- Reuses the saved encoders/model to forecast the next 30 days from the chosen date
- Pushes results into MySQL (`quantity_need`, `ingredients_purchase`) with auto-incrementing batch IDs for traceability
- Lets the user download both the **predicted sales** and **ingredient purchase list** as CSV

## Tech Stack

- Python, pandas, scikit-learn (RandomForest, DecisionTree, LabelEncoder)
- LightGBM / XGBoost (explored)
- Streamlit (UI)
- PyMySQL + MySQL (persistence)
- pickle (model/encoder serialization)

## Running Locally

1. Install dependencies:
   ```bash
   pip install streamlit pandas pymysql scikit-learn
   ```
2. Set up a local MySQL instance named `pizza` with `quantity_need`, `ingredients_purchase`, and `pizza_ingredient` tables, and update the connection credentials in `streamd.py`.
3. Make sure `Model.pkl` and `encoder_ivers.pkl` (produced by `project_5.ipynb`) are in the working directory.
4. Run:
   ```bash
   streamlit run streamd.py
   ```
5. Open `http://localhost:8501` in your browser.

## Improvements

- Address class imbalance in the sales target (e.g. resampling, class weights, or reframe as regression since quantity is numeric)
- Replace hardcoded local file paths and DB credentials with environment variables / a config file for portability
- Parameterize the holiday calendar by year instead of a fixed 2015 list
- Add basic error handling for missing/empty DB results
- Containerize (Docker) so the app and MySQL DB can run anywhere, not just localhost

## License

This project is for educational/portfolio purposes.

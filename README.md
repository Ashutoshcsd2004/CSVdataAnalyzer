
# Pandas + Matplotlib CSV Analyzer (Flask)

## Quickstart
```bash
cd pandas_matplotlib_webapp
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000 in your browser.

## What it does
- Upload a CSV
- Shows preview and summary stats
- Lets you pick columns for:
  - Average (numeric column)
  - Bar chart: mean of numeric by categorical (top 15 categories)
  - Scatter plot: two numeric columns
- Always renders a correlation heatmap across all numeric columns

## Notes
- Uses **Pandas** for data handling.
- Uses **Matplotlib** only (no seaborn).
- Images are saved to `static/plots/` and refreshed with a cache-busting tag.

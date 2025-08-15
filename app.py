import os
import io
import time
import hashlib
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename

import matplotlib
matplotlib.use("Agg")  
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
PLOTS_DIR = BASE_DIR / "static" / "plots"

ALLOWED_EXTENSIONS = {"csv"}

app = Flask(__name__)
app.secret_key = "replace-this-with-a-random-secret"
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def unique_tag():
    return hashlib.md5(str(time.time()).encode()).hexdigest()[:8]

def load_dataframe(file_path):
    try:
        df = pd.read_csv(file_path)
    except Exception:
        try:
            df = pd.read_csv(file_path, encoding="latin-1")
        except Exception as e:
            raise e
    return df

def get_numeric_cols(df):
    return df.select_dtypes(include=["number"]).columns.tolist()

def get_categorical_cols(df):
    return df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()

def plot_bar_mean(df, cat_col, num_col, out_path):
    top_categories = df[cat_col].value_counts().head(15).index
    temp = df[df[cat_col].isin(top_categories)]
    grouped = temp.groupby(cat_col)[num_col].mean().sort_values(ascending=False)
    plt.figure()
    grouped.plot(kind="bar", edgecolor="black")
    plt.title(f"Average of {num_col} by {cat_col}")
    plt.xlabel(cat_col)
    plt.ylabel(f"Average {num_col}")
    plt.tight_layout()
    plt.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close()

def plot_scatter(df, x_col, y_col, out_path):
    plt.figure()
    plt.scatter(df[x_col], df[y_col], alpha=0.6)
    plt.title(f"{x_col} vs {y_col}")
    plt.xlabel(x_col)
    plt.ylabel(y_col)
    plt.tight_layout()
    plt.savefig(out_path, dpi=140, bbox_inches="tight")
    plt.close()

def plot_heatmap_corr(df, out_path):
    num_df = df.select_dtypes(include=["number"])
    if num_df.shape[1] < 2:
        plt.figure()
        plt.text(0.5, 0.5, "Not enough numeric columns for correlation heatmap", ha="center", va="center")
        plt.axis("off")
        plt.savefig(out_path, dpi=140, bbox_inches="tight")
        plt.close()
        return

    corr = num_df.corr(numeric_only=True)

    fig = plt.figure()
    im = plt.imshow(corr.values, aspect="auto")
    plt.title("Correlation Heatmap")
    plt.xticks(range(len(corr.columns)), corr.columns, rotation=45, ha="right")
    plt.yticks(range(len(corr.index)), corr.index)
    plt.colorbar(im, fraction=0.046, pad=0.04)
    for i in range(corr.shape[0]):
        for j in range(corr.shape[1]):
            plt.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center")

    plt.tight_layout()
    plt.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close()

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        flash("No file part in request.")
        return redirect(url_for("index"))
    file = request.files["file"]
    if file.filename == "":
        flash("No file selected.")
        return redirect(url_for("index"))
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = UPLOAD_DIR / filename
        save_path.parent.mkdir(parents=True, exist_ok=True)
        file.save(save_path)
        return redirect(url_for("analyze", file_name=filename))
    else:
        flash("Please upload a CSV file.")
        return redirect(url_for("index"))

@app.route("/analyze", methods=["GET", "POST"])
def analyze():
    file_name = request.args.get("file_name")
    if not file_name:
        flash("Missing file name. Please upload again.")
        return redirect(url_for("index"))

    file_path = UPLOAD_DIR / file_name
    if not file_path.exists():
        flash("Uploaded file not found. Please upload again.")
        return redirect(url_for("index"))
    PLOTS_DIR.mkdir(parents=True, exist_ok=True) 

    df = load_dataframe(file_path)

    numeric_cols = get_numeric_cols(df)
    categorical_cols = get_categorical_cols(df)
    default_num = numeric_cols[0] if numeric_cols else None
    default_num2 = numeric_cols[1] if len(numeric_cols) > 1 else default_num
    default_cat = categorical_cols[0] if categorical_cols else None

    selected_num_for_avg = request.form.get("avg_num_col") or default_num
    bar_cat = request.form.get("bar_cat_col") or default_cat
    bar_num = request.form.get("bar_num_col") or default_num
    scatter_x = request.form.get("scatter_x_col") or default_num
    scatter_y = request.form.get("scatter_y_col") or default_num2

    insights = []
    preview_html = df.head(10).to_html(classes="table table-sm table-striped", index=False, border=0)
    df_copy = df.copy()
    for col in df_copy.select_dtypes(include=["datetime64[ns]"]).columns:
        df_copy[col] = df_copy[col].astype("int64") // 10**9

    describe_html = df_copy.describe(include="all").to_html(
        classes="table table-sm table-bordered",
        border=0
)

    if selected_num_for_avg and selected_num_for_avg in df.columns:
        avg_val = df[selected_num_for_avg].astype(float).mean()
        insights.append(f"Average of '{selected_num_for_avg}' = {avg_val:.3f}")

    if default_num and default_num2 and default_num != default_num2:
        corr_val = df[default_num].corr(df[default_num2])
        if pd.notna(corr_val):
            insights.append(f"Correlation between '{default_num}' and '{default_num2}' = {corr_val:.2f}")

    tag = unique_tag()
    bar_path_rel = None
    scatter_path_rel = None
    heat_path_rel = f"plots/heatmap_{tag}.png"
    plot_heatmap_corr(df, PLOTS_DIR / f"heatmap_{tag}.png")

    if bar_cat and bar_num and bar_cat in df.columns and bar_num in df.columns:
        bar_path_rel = f"plots/bar_{tag}.png"
        plot_bar_mean(df, bar_cat, bar_num, PLOTS_DIR / f"bar_{tag}.png")

    if scatter_x and scatter_y and scatter_x in df.columns and scatter_y in df.columns:
        scatter_path_rel = f"plots/scatter_{tag}.png"
        plot_scatter(df, scatter_x, scatter_y, PLOTS_DIR / f"scatter_{tag}.png")

    return render_template(
        "analyze.html",
        file_name=file_name,
        columns=df.columns.tolist(),
        numeric_cols=numeric_cols,
        categorical_cols=categorical_cols,
        selected_num_for_avg=selected_num_for_avg,
        bar_cat=bar_cat,
        bar_num=bar_num,
        scatter_x=scatter_x,
        scatter_y=scatter_y,
        preview_html=preview_html,
        describe_html=describe_html,
        bar_img=bar_path_rel,
        scatter_img=scatter_path_rel,
        heat_img=heat_path_rel,
        insights=insights
    )

if __name__ == "__main__":
    app.run(debug=True)
"""
workflow_diagram.py — methodology block diagram (Fig. 4.1)
==========================================================
Draws the end-to-end workflow of the project with matplotlib, so the figure
is reproducible and editable without any drawing software.

Run on its own:   python -m src.workflow_diagram
"""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch

from src.utils import ensure_dirs, save_fig, set_plot_style

# (title, detail line, phase)
STEPS = [
    ("Zenodo Dataset", "Indian state electricity demand · record 14983362", "data"),
    ("Data Extraction", "REST API download · MD5 check · layout & column detection", "data"),
    ("Data Cleaning and Preprocessing", "timestamps · duplicates · missing values · outliers · regular grid", "data"),
    ("Exploratory Data Analysis", "load profiles · seasonal patterns · distribution · correlation", "data"),
    ("Feature and Holiday Preparation", "national + regional Indian holidays · lockdown event · seasonalities", "model"),
    ("Chronological Train/Validation/Test Split", "train → validation (tuning) → test (evaluated once)", "model"),
    ("Prophet Model", "y(t) = g(t) + s(t) + h(t) + ε(t)", "model"),
    ("Trend + Seasonality + Holiday Effects + Changepoints",
     "piecewise trend · Fourier daily/weekly/yearly terms · holiday indicators", "model"),
    ("Electricity Demand Forecast", "test-period and operational forecasts", "eval"),
    ("Prediction Intervals", "simulated trend uncertainty + observation noise", "eval"),
    ("Performance Evaluation", "MAE · MSE · RMSE · MAPE · R² · coverage · rolling-origin CV", "eval"),
    ("Results and Visualization", "components · changepoints · residuals · hyperparameter study", "eval"),
]
PHASES = {"data": ("#dbe9f6", "Data acquisition & analysis"),
          "model": ("#fde8cf", "Modelling"),
          "eval": ("#dcefdc", "Forecasting & evaluation")}


def draw_workflow():
    """Draw and save the methodology block diagram; returns the file path."""
    n = len(STEPS)
    box_h, gap, width, x0 = 0.72, 0.42, 8.2, 0.9
    total_h = n * box_h + (n - 1) * gap
    fig, ax = plt.subplots(figsize=(8.0, 0.92 * n + 0.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.3, total_h + 0.3)
    ax.axis("off")

    for i, (title, detail, phase) in enumerate(STEPS):
        top = total_h - i * (box_h + gap)
        ax.add_patch(FancyBboxPatch((x0, top - box_h), width, box_h,
                                    boxstyle="round,pad=0.02,rounding_size=0.14",
                                    facecolor=PHASES[phase][0], edgecolor="#333333", lw=1.2))
        ax.text(x0 + width / 2, top - 0.27, title, ha="center", va="center", fontsize=11, fontweight="bold")
        ax.text(x0 + width / 2, top - 0.53, detail, ha="center", va="center", fontsize=8.3,
                color="#333333", style="italic")
        if i < n - 1:   # arrow to the next block
            ax.annotate("", xy=(x0 + width / 2, top - box_h - gap + 0.02), xytext=(x0 + width / 2, top - box_h - 0.02),
                        arrowprops={"arrowstyle": "-|>", "lw": 1.5, "color": "#333333"})

    ax.legend(handles=[Patch(facecolor=c, edgecolor="#333333", label=lab) for c, lab in PHASES.values()],
              loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=3, fontsize=9, frameon=False)
    ax.set_title("Methodology: Prophet-based electricity load forecasting", fontsize=13, fontweight="bold")
    return save_fig(fig, 4, "methodology_block_diagram",
                    "Block diagram of the proposed Prophet-based electricity load forecasting methodology.")


if __name__ == "__main__":
    ensure_dirs()
    set_plot_style()
    print(draw_workflow())

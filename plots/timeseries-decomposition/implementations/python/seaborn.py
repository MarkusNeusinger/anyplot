""" anyplot.ai
timeseries-decomposition: Time Series Decomposition Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from statsmodels.tsa.seasonal import seasonal_decompose


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per component, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "grid.linewidth": 0.8,
    },
)

# Constants
PERIOD = 12  # observations per seasonal cycle (monthly data, yearly cycle)
COMPONENTS = ["Original", "Trend", "Seasonal", "Residual"]
ZERO_LINE = ["Seasonal", "Residual"]  # components centred on zero get a reference line

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CONSUMPTION = "Consumption (kWh)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("consumption.csv")
np.random.seed(42)
n_years = 8
dates = pd.date_range(start="2016-01-01", periods=n_years * 12, freq="MS")
# Growing demand, summer and winter peaks (cooling and heating), noise on top
growth = np.linspace(5000, 7500, len(dates))
seasonal_pattern = np.array([1.25, 1.20, 1.05, 0.95, 0.85, 0.90, 1.10, 1.15, 1.05, 0.95, 1.10, 1.20])
noise = np.random.normal(0, 100, len(dates))
df = pd.DataFrame({DATE: dates, CONSUMPTION: growth * np.tile(seasonal_pattern, n_years) + noise})

# Plot: reads only df and the constants above
series = df.set_index(DATE)[CONSUMPTION].interpolate(limit_direction="both")
parts = seasonal_decompose(series, model="additive", period=min(PERIOD, len(series) // 2))
long_df = pd.concat(
    [
        pd.DataFrame({DATE: df[DATE], "Component": name, "kWh": part.to_numpy()})
        for name, part in zip(COMPONENTS, [parts.observed, parts.trend, parts.seasonal, parts.resid], strict=True)
    ]
)

fig, axes = plt.subplots(len(COMPONENTS), 1, figsize=(8, 4.5), dpi=400, sharex=True, facecolor=PAGE_BG)
for i, (ax, name) in enumerate(zip(axes, COMPONENTS, strict=True)):
    sns.lineplot(
        data=long_df[long_df["Component"] == name], x=DATE, y="kWh", color=IMPRINT_PALETTE[i], linewidth=1.6, ax=ax
    )
    ax.set_title(name, fontsize=10, fontweight="medium", loc="left", pad=3)
    ax.set_ylabel("kWh", fontsize=9)
    ax.set_xlabel(DATE if ax is axes[-1] else "", fontsize=10)
    ax.tick_params(axis="both", labelsize=8)
    if name in ZERO_LINE:
        ax.axhline(0, color=INK_SOFT, linestyle="--", linewidth=0.8, alpha=0.6)

fig.suptitle("timeseries-decomposition · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

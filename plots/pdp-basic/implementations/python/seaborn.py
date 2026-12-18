"""anyplot.ai
pdp-basic: Partial Dependence Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°C)"  # role: feature_values
PARTIAL_DEPENDENCE = "Partial dependence of demand (GWh/day, centered)"  # role: partial_dependence
CI_LOWER = "Lower band (10th pct.)"  # role: ci_lower
CI_UPPER = "Upper band (90th pct.)"  # role: ci_upper

# Data: replace this block with your own table, for example df = pd.read_csv("pdp.csv")
rng = np.random.default_rng(42)
n_days = 600
temperature = rng.uniform(-8, 38, n_days)
humidity = rng.uniform(30, 95, n_days)
wind = rng.gamma(2.5, 2.0, n_days)
# U-shaped demand: heating below ~16 °C, air conditioning above it (more so when humid)
demand = 90 + 0.135 * (temperature - 16) ** 2 + 0.12 * humidity * (temperature > 24) + 0.8 * wind
inputs = pd.DataFrame({"temperature": temperature, "humidity": humidity, "wind": wind})
model = GradientBoostingRegressor(n_estimators=150, max_depth=3, random_state=42)
model.fit(inputs, demand + rng.normal(0, 6, n_days))

pdp = partial_dependence(model, inputs, features=["temperature"], kind="both", grid_resolution=80)
shift = pdp["average"][0].mean()
band_lower, band_upper = np.percentile(pdp["individual"][0] - shift, [10, 90], axis=0)
df = pd.DataFrame(
    {
        TEMPERATURE: pdp["grid_values"][0],
        PARTIAL_DEPENDENCE: pdp["average"][0] - shift,
        CI_LOWER: band_lower,
        CI_UPPER: band_upper,
    }
)

# Plot: reads only df and the constants above
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Band: spread of the predictions across samples (10th to 90th percentile), behind the average
ax.fill_between(
    df[TEMPERATURE],
    df[CI_LOWER],
    df[CI_UPPER],
    color=IMPRINT_PALETTE[0],
    alpha=0.22,
    linewidth=0,
    label="ICE spread (10th–90th pct.)",
)
sns.lineplot(
    data=df,
    x=TEMPERATURE,
    y=PARTIAL_DEPENDENCE,
    ax=ax,
    color=IMPRINT_PALETTE[0],
    linewidth=2.5,
    label="Partial dependence",
)
ax.axhline(0, color=INK_SOFT, linestyle="--", linewidth=1.0, alpha=0.6)

# Style
ax.set_title("pdp-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(TEMPERATURE, fontsize=10)
ax.set_ylabel(PARTIAL_DEPENDENCE, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.2, linewidth=0.6)
sns.despine(ax=ax)
ax.legend(fontsize=8, loc="upper center", frameon=True, fancybox=False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

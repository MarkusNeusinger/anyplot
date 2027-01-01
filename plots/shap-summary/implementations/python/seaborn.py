"""anyplot.ai
shap-summary: SHAP Summary Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: blue and red anchors of the diverging scale (Imprint positions 3 and 5),
# with the theme's marks midpoint so mid-scale dots keep contrast on both page backgrounds
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_MARKS = [(0.0, IMPRINT_PALETTE[2]), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, IMPRINT_PALETTE[4])]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_MARKS)

# Constants
TOP_FEATURES = 10  # rows shown, most important first

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature_names
SHAP = "SHAP value (impact on log-odds of approval)"  # role: shap_values
FEATURE_VALUE = "Feature value"  # role: feature_values
COLOR_KEY = "Feature value (low to high)"  # derived below: each feature value scaled within its own feature, for color

# Data: replace this block with your own long table, one row per sample and feature,
# for example df = pd.read_csv("shap_long.csv") with the three columns above
# Openly simulated: no model is fitted; each SHAP value is a rule of its feature's value plus noise
rng = np.random.default_rng(42)
n_applicants = 200
raw = {
    "Annual Income (k$)": np.clip(rng.lognormal(4.0, 0.45, n_applicants), 20, 250).round(1),
    "Credit Score": np.clip(rng.normal(680, 75, n_applicants), 300, 850).round(),
    "Employment Years": np.clip(rng.gamma(2.5, 3.5, n_applicants), 0, 40).round(),
    "Debt Ratio (%)": np.clip(rng.normal(35, 13, n_applicants), 0, 80).round(1),
    "Savings Balance (k$)": np.clip(rng.gamma(1.5, 12, n_applicants), 0, 150).round(1),
    "Age": np.clip(rng.normal(42, 12, n_applicants), 18, 80).round(),
    "Loan Amount (k$)": np.clip(rng.gamma(3, 8, n_applicants), 1, 100).round(1),
    "Payment History (% on time)": np.clip(100 - rng.gamma(1.3, 7, n_applicants), 50, 100).round(1),
    "Number of Accounts": np.clip(rng.poisson(6, n_applicants) + 1, 1, 20).astype(float),
    "Previous Defaults": np.clip(rng.poisson(0.5, n_applicants), 0, 4).astype(float),
    "Revolving Credit Use (%)": np.clip(rng.normal(40, 22, n_applicants), 0, 100).round(1),
    "Inquiries (last year)": np.clip(rng.poisson(2, n_applicants), 0, 8).astype(float),
}
# SHAP value = strength * (shape of the standardised feature value) + noise, in log-odds of approval
effects = {
    "Credit Score": (1.1, lambda z: z, 0.15),
    "Annual Income (k$)": (0.7, lambda z: z, 0.12),
    "Debt Ratio (%)": (-0.6, lambda z: z, 0.12),
    "Payment History (% on time)": (0.5, lambda z: z, 0.1),
    "Savings Balance (k$)": (0.4, lambda z: z, 0.1),
    "Employment Years": (0.35, lambda z: z, 0.08),
    "Previous Defaults": (-0.25, lambda z: z, 0.05),
    "Loan Amount (k$)": (-0.25, lambda z: z, 0.07),
    "Number of Accounts": (-0.3, lambda z: z**2 - 1, 0.08),
    "Revolving Credit Use (%)": (-0.12, lambda z: z, 0.05),
    "Age": (0.07, lambda z: z, 0.04),
    "Inquiries (last year)": (-0.05, lambda z: z, 0.03),
}
frames = []
for name, values in raw.items():
    strength, shape, noise = effects[name]
    z = np.clip((values - values.mean()) / values.std(), -2, 2)
    shap = strength * shape(z) + rng.normal(0, noise, n_applicants)
    frames.append(pd.DataFrame({FEATURE: name, SHAP: shap, FEATURE_VALUE: values}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
order = df[SHAP].abs().groupby(df[FEATURE]).mean().sort_values(ascending=False).index[:TOP_FEATURES]
df = df[df[FEATURE].isin(order)].copy()
by_feature = df.groupby(FEATURE)[FEATURE_VALUE]
span = by_feature.transform("max") - by_feature.transform("min")
df[COLOR_KEY] = ((df[FEATURE_VALUE] - by_feature.transform("min")) / span.where(span > 0)).fillna(0.5)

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
        "grid.alpha": 0.10,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.stripplot(
    data=df,
    x=SHAP,
    y=FEATURE,
    order=list(order),
    hue=COLOR_KEY,
    hue_norm=(0, 1),
    palette=imprint_div,
    size=4,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    jitter=0.3,
    legend=False,
    ax=ax,
)

# Zero line separating positive and negative impact
ax.axvline(x=0, color=INK_SOFT, linestyle="-", linewidth=1.2, alpha=0.7, zorder=0)

# Colorbar for the feature value scale
sm = plt.cm.ScalarMappable(cmap=imprint_div, norm=Normalize(vmin=0, vmax=1))
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, pad=0.02)
cbar.set_label(COLOR_KEY, fontsize=10, rotation=270, labelpad=14, color=INK)
cbar.set_ticks([0, 1], labels=["Low", "High"])
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
ax.set_title("shap-summary · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(SHAP, fontsize=10, color=INK)
ax.set_ylabel(FEATURE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.grid(True, axis="x", alpha=0.15, linestyle="-", linewidth=0.6)
sns.despine(left=True, ax=ax)

fig.subplots_adjust(left=0.25, right=0.97, top=0.9, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, position 1 always first series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DATA_COLOR = IMPRINT_PALETTE[0]  # brand green — observed flux
MODEL_COLOR = IMPRINT_PALETTE[1]  # lavender — transit model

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

# Columns: set these to your table's column names
TIME = "Orbital Phase"  # role: time
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Transit model flux"  # role: model_flux
PERIOD = "Orbital period (days)"  # role: period

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Phase-folded transit: 400 measurements (1.2% depth, quadratic limb darkening u1=0.5, u2=0.3)
# plus 2000 model-only rows (no measurement) that give the model curve its smooth shape
np.random.seed(42)
n_points = 400
transit_center, transit_width, transit_depth = 0.5, 0.032, 0.012
u1, u2 = 0.5, 0.3


def transit_model(t):
    z = np.abs(t - transit_center) / transit_width
    dip = np.where(z < 1.0, np.sqrt(np.clip(1.0 - z**2, 0, None)), 0.0)
    limb = 1.0 - u1 * (1 - dip) - u2 * (1 - dip) ** 2
    return 1.0 - transit_depth * dip * limb


phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
model_flux = transit_model(phase)
flux_err = np.random.uniform(0.0008, 0.0015, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
phase_dense = np.linspace(0.0, 1.0, 2000)
df = pd.DataFrame(
    {
        TIME: np.concatenate([phase, phase_dense]),
        FLUX: np.concatenate([flux, np.full(2000, np.nan)]),
        FLUX_ERR: np.concatenate([flux_err, np.full(2000, np.nan)]),
        MODEL_FLUX: np.concatenate([model_flux, transit_model(phase_dense)]),
        PERIOD: 3.52,
    }
)

# Plot: reads only df and the constants above
# Phase binning for seaborn's statistical aggregation: fine bins (<= 0.01 wide) across the
# transit window 0.44-0.56 so the binned line tracks ingress and egress with the model,
# wider bins (~0.04) on the flat baseline outside it
phase_edges = np.unique(
    np.concatenate([np.linspace(0.0, 0.44, 12), np.linspace(0.44, 0.56, 14), np.linspace(0.56, 1.0, 12)])
)
n_bins = len(phase_edges) - 1
phase_centers = 0.5 * (phase_edges[:-1] + phase_edges[1:])
bin_center = phase_centers[np.clip(np.digitize(df[TIME], phase_edges) - 1, 0, n_bins - 1)]
residuals = df[FLUX] - df[MODEL_FLUX]
model_curve = df.sort_values(TIME)

# Landscape canvas: figsize=(8, 4.5) × dpi=400 → 3200×1800 px
fig, (ax_main, ax_resid) = plt.subplots(
    2, 1, figsize=(8, 4.5), dpi=400, height_ratios=[3, 1], sharex=True, gridspec_kw={"hspace": 0.05}, facecolor=PAGE_BG
)

# Main panel: error bars (visible precision layer behind scatter)
ax_main.errorbar(
    df[TIME],
    df[FLUX],
    yerr=df[FLUX_ERR],
    fmt="none",
    ecolor=DATA_COLOR,
    elinewidth=0.7,
    alpha=0.42,
    capsize=0,
    zorder=1,
)

# Main panel: individual scatter (faint texture showing raw data density)
sns.scatterplot(
    data=df, x=TIME, y=FLUX, color=DATA_COLOR, s=16, alpha=0.32, edgecolor="none", ax=ax_main, zorder=2, legend=False
)

# Main panel: phase-binned mean with 95% CI band — seaborn statistical aggregation
sns.lineplot(
    x=bin_center,
    y=df[FLUX],
    color=DATA_COLOR,
    estimator="mean",
    errorbar=("ci", 95),
    linewidth=1.5,
    ax=ax_main,
    zorder=3,
    label="Observed (binned ± 95% CI)",
)

# Main panel: transit model curve
sns.lineplot(
    data=model_curve,
    x=TIME,
    y=MODEL_FLUX,
    color=MODEL_COLOR,
    linewidth=2.5,
    ax=ax_main,
    zorder=4,
    label="Transit model",
)

# Residuals panel: scatter points
sns.scatterplot(
    x=df[TIME], y=residuals, color=DATA_COLOR, s=20, alpha=0.40, edgecolor="none", ax=ax_resid, legend=False
)

# Residuals panel: phase-binned mean ± SD band — shows absence of systematic residual structure
sns.lineplot(
    x=bin_center,
    y=residuals,
    color=DATA_COLOR,
    estimator="mean",
    errorbar="sd",
    linewidth=0.8,
    alpha=0.70,
    ax=ax_resid,
    legend=False,
)
ax_resid.axhline(0, color=MODEL_COLOR, linewidth=1.5, linestyle="--", alpha=0.7, zorder=3)

# Transit depth annotation — highlights key scientific measurement
transit_min = df[MODEL_FLUX].min()
transit_at = df[TIME][df[MODEL_FLUX].idxmin()]
ax_main.annotate(
    f"Transit depth {(df[MODEL_FLUX].max() - transit_min) * 100:.1f}%",
    xy=(transit_at, transit_min),
    xytext=(55, -14),
    textcoords="offset points",
    fontsize=9,
    color=MODEL_COLOR,
    fontweight="medium",
    arrowprops={"arrowstyle": "->", "color": MODEL_COLOR, "lw": 1.2},
    ha="left",
    va="top",
    zorder=5,
)

# Style — main panel
ax_main.set_facecolor(PAGE_BG)
ax_main.set_ylabel(FLUX, fontsize=10, color=INK)
ax_main.set_title(
    "lightcurve-transit · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=8
)
ax_main.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax_main.tick_params(axis="x", labelbottom=False)
ax_main.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax_main.legend(fontsize=8, frameon=True, loc="lower left")

# Style — residuals panel
ax_resid.set_facecolor(PAGE_BG)
ax_resid.set_xlabel(TIME, fontsize=10, color=INK)
ax_resid.set_ylabel("Residuals", fontsize=10, color=INK)
ax_resid.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax_resid.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax_resid.set_xlim(0.0, 1.0)

# Despine both panels
sns.despine(ax=ax_main)
sns.despine(ax=ax_resid)

fig.subplots_adjust(left=0.11, right=0.97, top=0.92, bottom=0.12)

# Save — no bbox_inches='tight' (seaborn canvas contract: figsize × dpi = exact pixel target)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

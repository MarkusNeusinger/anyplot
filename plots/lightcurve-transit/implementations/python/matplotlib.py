"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the matplotlib package
_d = os.path.dirname(os.path.abspath(__file__))
while _d in sys.path:
    sys.path.remove(_d)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import patheffects
from matplotlib.patches import FancyArrowPatch
from matplotlib.ticker import FormatStrFormatter, MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 for photometry, position 3 for transit model
BRAND = "#009E73"  # Imprint position 1 — photometry data
MODEL_COLOR = "#4467A3"  # Imprint position 3 — transit model curve

# Constants
TRANSIT_CENTER = 0.5  # orbital phase of mid-transit
TRANSIT_HALF_DURATION = 0.04  # half of the first-to-last contact duration, in phase
TRANSIT_DEPTH = 0.01  # fractional flux drop at mid-transit
LIMB_U1, LIMB_U2 = 0.3, 0.1  # quadratic limb-darkening coefficients
INGRESS_FRACTION = 0.25  # share of the half-duration spent in ingress / egress


def transit_model(t):
    """Normalized flux of a quadratic limb-darkened transit at orbital phase t."""
    z = np.clip(np.abs(t - TRANSIT_CENTER) / TRANSIT_HALF_DURATION, 0.0, 1.0)
    mu = 1.0 - np.sqrt(1.0 - z**2)
    limb = 1.0 - LIMB_U1 * mu - LIMB_U2 * mu**2
    ramp = np.clip((1.0 - z) / INGRESS_FRACTION, 0.0, 1.0)  # planet disc entering / leaving the stellar disc
    ramp = ramp**2 * (3.0 - 2.0 * ramp)
    return 1.0 - TRANSIT_DEPTH * limb * ramp


TIME = "Orbital Phase"  # role: time
FLUX = "Relative Flux"  # role: flux
PERIOD = "Orbital period (days)"  # role: period
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 500
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
flux_err = np.random.uniform(0.0008, 0.0020, n_points)
model_flux = transit_model(phase)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
df = pd.DataFrame({TIME: phase, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot
baseline = df[MODEL_FLUX].max()
in_transit = (df[MODEL_FLUX] < baseline).to_numpy()
t_all = df[TIME].to_numpy()
f_all = df[FLUX].to_numpy()
e_all = df[FLUX_ERR].to_numpy()

# Dense grid: the smooth model curve does not depend on the sampling
phase_smooth = np.linspace(np.nanmin(t_all), np.nanmax(t_all), 2000)
model_smooth = transit_model(phase_smooth)
transit_mask_smooth = model_smooth < baseline
t1 = TRANSIT_CENTER - TRANSIT_HALF_DURATION
t4 = TRANSIT_CENTER + TRANSIT_HALF_DURATION
depth = baseline - model_smooth.min()

# Two-panel layout: full light curve + transit zoom (landscape 3200×1800)
fig, (ax, ax_zoom) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, gridspec_kw={"width_ratios": [3, 1.2], "wspace": 0.15}
)
ax.set_facecolor(PAGE_BG)
ax_zoom.set_facecolor(PAGE_BG)

point_style = {
    "fmt": "o",
    "color": BRAND,
    "ecolor": BRAND,
    "elinewidth": 0.7,
    "markeredgecolor": PAGE_BG,
    "markeredgewidth": 0.3,
    "capsize": 0,
}

# === Main panel: full light curve ===
ax.errorbar(
    t_all[~in_transit],
    f_all[~in_transit],
    yerr=e_all[~in_transit],
    markersize=2.5,
    alpha=0.55,
    zorder=2,
    label="Photometry",
    **point_style,
)
ax.errorbar(
    t_all[in_transit], f_all[in_transit], yerr=e_all[in_transit], markersize=3.5, alpha=0.9, zorder=4, **point_style
)
ax.plot(phase_smooth, model_smooth, color=MODEL_COLOR, linewidth=1.8, zorder=5, label="Transit model")
ax.fill_between(
    phase_smooth[transit_mask_smooth],
    baseline,
    model_smooth[transit_mask_smooth],
    color=MODEL_COLOR,
    alpha=0.08,
    zorder=1,
)
ax.axhline(y=baseline, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.5, zorder=1)

# Ingress/egress contact markers, labels pinned to the top of the axes
for t_val, label in [(t1, "$t_1$"), (t4, "$t_4$")]:
    ax.axvline(x=t_val, color=INK_MUTED, linewidth=0.6, linestyle=":", alpha=0.6, zorder=1)
    ax.text(
        t_val, 1.0, label, transform=ax.get_xaxis_transform(), fontsize=9, color=INK_MUTED, ha="center", va="bottom"
    )

ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(FLUX, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_xlim(np.nanmin(t_all), np.nanmax(t_all))
ax.margins(y=0.03)
ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))

# Legend sits below the baseline band, over the empty lower-left of the panel
leg = ax.legend(fontsize=8, frameon=True, loc="lower left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# === Zoom panel: transit detail ===
near_mask = np.abs(t_all - TRANSIT_CENTER) < TRANSIT_HALF_DURATION * 3.0
ax_zoom.errorbar(
    t_all[in_transit], f_all[in_transit], yerr=e_all[in_transit], markersize=3.5, alpha=0.9, zorder=4, **point_style
)
ax_zoom.errorbar(
    t_all[near_mask & ~in_transit],
    f_all[near_mask & ~in_transit],
    yerr=e_all[near_mask & ~in_transit],
    markersize=2.5,
    alpha=0.55,
    zorder=2,
    **point_style,
)
ax_zoom.plot(
    phase_smooth[transit_mask_smooth], model_smooth[transit_mask_smooth], color=MODEL_COLOR, linewidth=1.8, zorder=5
)
ax_zoom.fill_between(
    phase_smooth[transit_mask_smooth],
    baseline,
    model_smooth[transit_mask_smooth],
    color=MODEL_COLOR,
    alpha=0.10,
    zorder=1,
)
ax_zoom.axhline(y=baseline, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.5)

# Transit depth annotation with double-headed arrow
arrow_x = TRANSIT_CENTER - TRANSIT_HALF_DURATION * 1.4
ax_zoom.add_patch(
    FancyArrowPatch(
        (arrow_x, baseline),
        (arrow_x, baseline - depth),
        arrowstyle="<->",
        color=MODEL_COLOR,
        linewidth=1.2,
        mutation_scale=8,
        zorder=6,
    )
)
df_text = ax_zoom.text(
    arrow_x - TRANSIT_HALF_DURATION * 0.2,
    baseline - depth / 2,
    f"$\\Delta F =$\n${depth * 100:.1f}\\%$",
    fontsize=10,
    color=MODEL_COLOR,
    va="center",
    ha="right",
    fontweight="bold",
    zorder=6,
)
df_text.set_path_effects([patheffects.withStroke(linewidth=3, foreground=PAGE_BG), patheffects.Normal()])

for t_val, label in [(t1, "$t_1$"), (t4, "$t_4$")]:
    ax_zoom.axvline(x=t_val, color=INK_MUTED, linewidth=0.6, linestyle=":", alpha=0.6, zorder=1)
    ax_zoom.text(
        t_val,
        1.0,
        label,
        transform=ax_zoom.get_xaxis_transform(),
        fontsize=9,
        color=INK_MUTED,
        ha="center",
        va="bottom",
    )

zoom_margin = TRANSIT_HALF_DURATION * 3.0
ax_zoom.set_xlim(TRANSIT_CENTER - zoom_margin, TRANSIT_CENTER + zoom_margin)
ax_zoom.margins(y=0.05)
ax_zoom.yaxis.set_major_locator(MaxNLocator(nbins=7))
ax_zoom.set_xlabel(TIME, fontsize=10, color=INK)
ax_zoom.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax_zoom.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
ax_zoom.yaxis.set_major_formatter(FormatStrFormatter("%.3f"))
ax_zoom.spines["top"].set_visible(False)
ax_zoom.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax_zoom.spines[s].set_color(INK_SOFT)
ax_zoom.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax_zoom.set_title("Transit Detail", fontsize=10, fontweight="medium", pad=18, color=INK)

fig.suptitle(
    "lightcurve-transit · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", y=0.98, color=INK
)
fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.12, wspace=0.28)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

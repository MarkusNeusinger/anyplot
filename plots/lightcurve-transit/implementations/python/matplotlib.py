"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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
from matplotlib.ticker import FormatStrFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # photometry data
MODEL_COLOR = IMPRINT_PALETTE[2]  # transit model curve

# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Orbital period (days)"  # role: period
PHASE = "Orbital Phase"  # role: extra
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 500
center, duration, depth, u1, u2 = 0.5, 0.08, 0.01, 0.3, 0.1
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
z = np.clip(np.abs(phase - center) / (duration / 2.0), 0.0, 1.0)
mu = 1 - np.sqrt(1 - z**2)
# Quadratic limb-darkened transit model; flat baseline outside the transit
model_flux = np.where(z < 1.0, 1.0 - depth * (1.0 - u1 * mu - u2 * mu**2), 1.0)
flux_err = np.random.uniform(0.0008, 0.0020, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
period = 3.5
df = pd.DataFrame({TIME: phase * period, PERIOD: period, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot: reads only df and the constants above
# Fold the observation times onto one orbital period (phase 0-1)
df[PHASE] = (df[TIME] % df[PERIOD]) / df[PERIOD]
df = df.sort_values(PHASE).reset_index(drop=True)
phase = df[PHASE].to_numpy()
flux = df[FLUX].to_numpy()
flux_err = df[FLUX_ERR].to_numpy()
model_obs = df[MODEL_FLUX].to_numpy()
baseline = np.nanmax(model_obs)  # the flat out-of-transit level of the model
in_transit = (model_obs < baseline) & np.isfinite(phase)
if not in_transit.any():  # no dip in the model: treat its lowest point as the transit
    in_transit[np.nanargmin(model_obs)] = True
out_mask = ~in_transit

# Contact points t1/t4: midway between the last baseline point and the first transit point (and back out)
idx_in = np.flatnonzero(in_transit)
first_in, last_in = idx_in[0], idx_in[-1]
t1 = (phase[max(first_in - 1, 0)] + phase[first_in]) / 2
t4 = (phase[last_in] + phase[min(last_in + 1, len(phase) - 1)]) / 2
transit_center = (t1 + t4) / 2
half_dur = (t4 - t1) / 2

# Smooth model curve through the model values, dropping vertically at each contact
dip_phase = phase[in_transit]
dip_model = model_obs[in_transit]
curve_phase = np.concatenate([[phase.min(), dip_phase[0]], dip_phase, [dip_phase[-1], phase.max()]])
curve_model = np.concatenate([[baseline, baseline], dip_model, [baseline, baseline]])
min_model = dip_model.min()
depth = baseline - min_model
depth_pct = depth / baseline * 100

# Two-panel layout: full light curve + transit zoom (landscape 3200×1800)
fig, (ax, ax_zoom) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, gridspec_kw={"width_ratios": [3, 1.2], "wspace": 0.15}
)
ax.set_facecolor(PAGE_BG)
ax_zoom.set_facecolor(PAGE_BG)

# === Main panel: full light curve ===

ax.errorbar(
    phase[out_mask],
    flux[out_mask],
    yerr=flux_err[out_mask],
    fmt="o",
    markersize=2.5,
    color=BRAND,
    ecolor=BRAND,
    elinewidth=0.7,
    alpha=0.55,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.3,
    capsize=0,
    zorder=2,
    label="Photometry",
)
ax.errorbar(
    phase[in_transit],
    flux[in_transit],
    yerr=flux_err[in_transit],
    fmt="o",
    markersize=3.5,
    color=BRAND,
    ecolor=BRAND,
    elinewidth=0.7,
    alpha=0.9,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.3,
    capsize=0,
    zorder=4,
)

ax.plot(curve_phase, curve_model, color=MODEL_COLOR, linewidth=1.8, zorder=5, label="Transit model")
ax.fill_between(dip_phase, baseline, dip_model, color=MODEL_COLOR, alpha=0.08, zorder=1)
ax.axhline(y=baseline, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.5, zorder=1)

# Ingress/egress contact markers
for t_val, label in [(t1, "$t_1$"), (t4, "$t_4$")]:
    ax.axvline(x=t_val, color=INK_MUTED, linewidth=0.6, linestyle=":", alpha=0.6, zorder=1)
    ax.text(t_val, baseline + 0.55 * depth, label, fontsize=9, color=INK_MUTED, ha="center", va="bottom")

ax.axvspan(transit_center - half_dur * 1.8, transit_center + half_dur * 1.8, color=BRAND, alpha=0.04, zorder=0)

ax.set_xlabel(PHASE, fontsize=10, color=INK)
ax.set_ylabel(FLUX, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_xlim(0.0, 1.0)

ax.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))

leg = ax.legend(fontsize=8, frameon=True, loc="upper right")
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

# === Zoom panel: transit detail ===

ax_zoom.errorbar(
    phase[in_transit],
    flux[in_transit],
    yerr=flux_err[in_transit],
    fmt="o",
    markersize=3.5,
    color=BRAND,
    ecolor=BRAND,
    elinewidth=0.7,
    alpha=0.9,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.3,
    capsize=0,
    zorder=4,
)
near_mask = (np.abs(phase - transit_center) < half_dur * 2.0) & ~in_transit
ax_zoom.errorbar(
    phase[near_mask],
    flux[near_mask],
    yerr=flux_err[near_mask],
    fmt="o",
    markersize=2.5,
    color=BRAND,
    ecolor=BRAND,
    elinewidth=0.7,
    alpha=0.55,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.3,
    capsize=0,
    zorder=2,
)

ax_zoom.plot(dip_phase, dip_model, color=MODEL_COLOR, linewidth=1.8, zorder=5)
ax_zoom.fill_between(dip_phase, baseline, dip_model, color=MODEL_COLOR, alpha=0.10, zorder=1)
ax_zoom.axhline(y=baseline, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.5)

# Transit depth annotation with double-headed arrow
arrow = FancyArrowPatch(
    (transit_center - half_dur * 1.6, baseline),
    (transit_center - half_dur * 1.6, min_model),
    arrowstyle="<->",
    color=MODEL_COLOR,
    linewidth=1.2,
    mutation_scale=8,
    zorder=6,
)
ax_zoom.add_patch(arrow)
df_text = ax_zoom.text(
    transit_center - half_dur * 1.5,
    (baseline + min_model) / 2,
    f"$\\Delta F = {depth_pct:.1f}\\%$",
    fontsize=10,
    color=MODEL_COLOR,
    va="center",
    ha="left",
    fontweight="bold",
    zorder=6,
)
df_text.set_path_effects([patheffects.withStroke(linewidth=3, foreground=PAGE_BG), patheffects.Normal()])

for t_val, label in [(t1, "$t_1$"), (t4, "$t_4$")]:
    ax_zoom.axvline(x=t_val, color=INK_MUTED, linewidth=0.6, linestyle=":", alpha=0.6, zorder=1)
    ax_zoom.text(t_val, baseline + 0.4 * depth, label, fontsize=9, color=INK_MUTED, ha="center", va="bottom")

zoom_margin = half_dur * 2.0
ax_zoom.set_xlim(transit_center - zoom_margin, transit_center + zoom_margin)
ax_zoom.set_ylim(min_model - 0.2 * depth, baseline + 0.6 * depth)
ax_zoom.set_xlabel(PHASE, fontsize=10, color=INK)
ax_zoom.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax_zoom.tick_params(axis="y", labelleft=False)
ax_zoom.xaxis.set_major_formatter(FormatStrFormatter("%.2f"))
ax_zoom.spines["top"].set_visible(False)
ax_zoom.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax_zoom.spines[s].set_color(INK_SOFT)
ax_zoom.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax_zoom.set_title("Transit Detail", fontsize=10, fontweight="medium", pad=8, color=INK)

# Figure title — "lightcurve-transit · python · matplotlib · anyplot.ai" is ~53 chars, fits at 12pt
fig.suptitle(
    "lightcurve-transit · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", y=0.98, color=INK
)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.12, wspace=0.15)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (marks stops) for the continuous temperature encoding
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
R_GAS = 8.314  # J/(mol·K)
CI_SIGMAS = 2  # half-width of the confidence band in standard errors

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature_K
RATE = "Rate constant k (s⁻¹)"  # role: rate_constant_k

# Data: replace this block with your own table, for example df = pd.read_csv("kinetics.csv")
np.random.seed(42)
temperatures = np.array([300, 350, 400, 450, 500, 550, 600])
df = pd.DataFrame(
    {
        TEMPERATURE: temperatures,
        RATE: 1e13 * np.exp(-75000 / (R_GAS * temperatures)) * np.exp(np.random.normal(0, 0.15, len(temperatures))),
    }
)

# Plot: reads only df and the constants above
temperature_K = df[TEMPERATURE].to_numpy(dtype=float)
inv_T = 1 / temperature_K
ln_k = np.log(df[RATE].to_numpy(dtype=float))

# Linear regression of ln(k) on 1/T
slope, intercept = np.polyfit(inv_T, ln_k, 1)
ln_k_predicted = slope * inv_T + intercept
ss_res = np.sum((ln_k - ln_k_predicted) ** 2)
ss_tot = np.sum((ln_k - np.mean(ln_k)) ** 2)
r_squared = 1 - ss_res / ss_tot
activation_energy = -slope * R_GAS / 1000  # kJ/mol

inv_temp_fit = np.linspace(inv_T.min(), inv_T.max(), 200)
ln_k_fit = slope * inv_temp_fit + intercept

# Confidence band (±2 SE of the fitted line)
residual_se = np.sqrt(ss_res / (len(inv_T) - 2))
s_xx = np.sum((inv_T - inv_T.mean()) ** 2)
se_fit = residual_se * np.sqrt(1 / len(inv_T) + (inv_temp_fit - inv_T.mean()) ** 2 / s_xx)

# Figure: figsize=(8,4.5) dpi=400 → exactly 3200×1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, constrained_layout=True)
ax.set_facecolor(PAGE_BG)

# Band of the fit ± CI_SIGMAS standard errors
ax.fill_between(
    inv_temp_fit * 1000,
    ln_k_fit - 2 * se_fit,
    ln_k_fit + 2 * se_fit,
    color=INK_SOFT,
    alpha=0.22,
    zorder=1,
    label=f"Fit ± {CI_SIGMAS} standard errors",
)

# Regression line (Imprint blue #4467A3)
ax.plot(
    inv_temp_fit * 1000,
    ln_k_fit,
    color="#4467A3",
    linewidth=2.5,
    alpha=0.90,
    label="Linear fit",
    zorder=2,
    path_effects=[pe.withStroke(linewidth=4, foreground=PAGE_BG, alpha=0.5)],
)

# Data points — Imprint sequential colormap by temperature
scatter = ax.scatter(
    inv_T * 1000,
    ln_k,
    s=180,
    c=temperature_K,
    cmap=imprint_seq,
    vmin=temperature_K.min(),
    vmax=temperature_K.max(),
    edgecolors=PAGE_BG,
    linewidth=1.5,
    zorder=4,
    label="Experimental data",
)

# Colorbar — temperature scale
cbar = fig.colorbar(scatter, ax=ax, pad=0.02, aspect=25, shrink=0.80)
cbar.set_label(TEMPERATURE, fontsize=9, labelpad=8, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_visible(False)

# Annotation — Ea and R²
mid_idx = len(inv_temp_fit) // 3
ax.annotate(
    f"slope = $-E_a/R$ = {f'{slope:.0f}'.replace('-', '−')} K\n$E_a$ = {activation_energy:.1f} kJ/mol\n$R^2$ = {r_squared:.4f}",
    xy=(inv_temp_fit[mid_idx] * 1000, ln_k_fit[mid_idx]),
    xytext=(35, 45),
    textcoords="offset points",
    fontsize=8,
    fontweight="medium",
    color=INK,
    bbox={
        "boxstyle": "round,pad=0.4",
        "facecolor": ELEVATED_BG,
        "edgecolor": "#4467A3",
        "alpha": 0.95,
        "linewidth": 1.2,
    },
    arrowprops={"arrowstyle": "-|>", "color": "#4467A3", "lw": 1.5, "connectionstyle": "arc3,rad=0.15"},
)

# Style
title = "line-arrhenius · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel("1000 / T  (K⁻¹)", fontsize=10, labelpad=8, color=INK)
ax.set_ylabel("ln(k)", fontsize=10, labelpad=8, color=INK)
ax.set_title(
    title,
    fontsize=title_fontsize,
    fontweight="medium",
    pad=10,
    color=INK,
    path_effects=[pe.withStroke(linewidth=3, foreground=PAGE_BG, alpha=0.8)],
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(0.7)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_linewidth(0.7)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.xaxis.grid(True, alpha=0.08, linewidth=0.4, color=INK)
x_ticks = ax.get_xticks()
x_step = np.min(np.diff(x_ticks))
x_decimals = 0
while abs(x_step * 10**x_decimals - round(x_step * 10**x_decimals)) > 1e-6 and x_decimals < 6:
    x_decimals += 1
ax.set_xticks(x_ticks)
ax.xaxis.set_major_formatter(ticker.FormatStrFormatter(f"%.{x_decimals}f"))

# Legend
leg = ax.legend(fontsize=8, framealpha=0.95, edgecolor=INK_SOFT, loc="upper right", fancybox=False)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    plt.setp(leg.get_texts(), color=INK_SOFT)

# Secondary x-axis — temperature in K
ax2 = ax.twiny()
ax2.set_xlim(ax.get_xlim())
temp_ticks = np.sort(temperature_K)[::-1]
ax2.set_xticks(1000 / temp_ticks)
ax2.set_xticklabels([f"{t:g} K" for t in temp_ticks], fontsize=8)
ax2.set_xlabel(TEMPERATURE, fontsize=9, labelpad=10, color=INK)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_visible(False)
ax2.spines["bottom"].set_visible(False)
ax2.spines["top"].set_linewidth(0.7)
ax2.spines["top"].set_color(INK_SOFT)
ax2.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

# Save — no bbox_inches so figsize×dpi → exactly 3200×1800
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()

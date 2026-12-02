""" anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.optimize import curve_fit


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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

# Constants
CI_SHARE = 95  # confidence level of the band, in percent
N_BOOT = 300  # parametric bootstrap draws for the band


def logistic4pl(conc, bottom, top, ec50, hill):
    """Four-parameter logistic: bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)."""
    return bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)


# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "Response SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
concentrations = np.logspace(-9, -4, 8)
true_params = {"Imatinib": (5.0, 95.0, 3e-7, 1.2), "Erlotinib": (10.0, 80.0, 5e-6, 0.9)}
frames = []
for name, params in true_params.items():
    noisy = logistic4pl(concentrations, *params) + np.random.normal(0, 2, len(concentrations))
    frames.append(pd.DataFrame({CONCENTRATION: concentrations, RESPONSE: noisy, COMPOUND: name}))
for frame in frames:
    frame[SEM] = np.random.uniform(2, 5, len(frame))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
compounds = list(df[COMPOUND].unique())
palette_dict = dict(zip(compounds, IMPRINT_PALETTE, strict=False))
marker_dict = dict(zip(compounds, ["o", "s", "^", "D", "v", "P", "X", "*"], strict=False))
dash_dict = dict(zip(compounds, [(5, 5), (2, 4), (1, 3), (6, 2, 1, 2), (3, 3), (4, 1), (2, 2), (5, 2)], strict=False))

# Fit 4PL models via scipy curve_fit
fit_params = {}
fit_cov = {}
for compound in compounds:
    sub = df[df[COMPOUND] == compound].dropna(subset=[CONCENTRATION, RESPONSE])
    conc, resp = sub[CONCENTRATION].to_numpy(), sub[RESPONSE].to_numpy()
    if len(sub) <= 4:  # a 4PL has four parameters: fewer points cannot be fitted
        continue
    p0 = [resp.min(), resp.max(), np.sqrt(conc.min() * conc.max()), 1.0]
    fit_params[compound], fit_cov[compound] = curve_fit(logistic4pl, conc, resp, p0=p0, maxfev=10000)

fitted = list(fit_params)
log_lo, log_hi = np.log10(df[CONCENTRATION].min()), np.log10(df[CONCENTRATION].max())
x_fit = np.logspace(log_lo - 0.5, log_hi + 0.5, 300)

# Parametric bootstrap 95% CI for the first compound
ci_compound = fitted[0] if fitted else None
ci_lo = ci_hi = np.full(len(x_fit), np.nan)
if ci_compound is not None:
    param_samples = np.random.multivariate_normal(fit_params[ci_compound], fit_cov[ci_compound], size=N_BOOT)
    boot_curves = np.array([logistic4pl(x_fit, *s) for s in param_samples])
    ci_lo = np.percentile(boot_curves, (100 - CI_SHARE) / 2, axis=0)
    ci_hi = np.percentile(boot_curves, 100 - (100 - CI_SHARE) / 2, axis=0)

# Long-format table of fitted curves (enables sns.lineplot hue+style mapping)
df_fit = pd.concat(
    [pd.DataFrame({CONCENTRATION: x_fit, RESPONSE: logistic4pl(x_fit, *fit_params[c]), COMPOUND: c}) for c in fitted]
    or [pd.DataFrame({CONCENTRATION: [], RESPONSE: [], COMPOUND: []})],
    ignore_index=True,
)

# Plot — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400, no bbox_inches='tight')
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
# y limits from the plotted values, padded; the top pad leaves room for the legend and EC50 labels
levels = np.concatenate(
    [
        (df[RESPONSE] - df[SEM]).dropna(),
        (df[RESPONSE] + df[SEM]).dropna(),
        ci_lo[~np.isnan(ci_lo)],
        ci_hi[~np.isnan(ci_hi)],
    ]
    + [np.asarray(fit_params[c][:2]) for c in fitted]
)
y_span = levels.max() - levels.min()
y_min, y_max = levels.min() - 0.08 * y_span, levels.max() + 0.14 * y_span

# CI band — first compound only (spec: at least one fitted curve)
if ci_compound is not None:
    ax.fill_between(x_fit, ci_lo, ci_hi, color=palette_dict[ci_compound], alpha=0.15, zorder=1)

# Fitted curves via sns.lineplot (idiomatic seaborn: hue+style over long-format DataFrame)
if fitted:
    sns.lineplot(
        data=df_fit,
        x=CONCENTRATION,
        y=RESPONSE,
        hue=COMPOUND,
        hue_order=fitted,
        style=COMPOUND,
        dashes=False,
        palette=palette_dict,
        linewidth=2.5,
        zorder=4,
        ax=ax,
        legend=False,
    )

# Data points (seaborn scatterplot for idiomatic hue+style mapping)
sns.scatterplot(
    data=df,
    x=CONCENTRATION,
    y=RESPONSE,
    hue=COMPOUND,
    style=COMPOUND,
    markers=marker_dict,
    palette=palette_dict,
    s=120,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    zorder=5,
    ax=ax,
    legend=False,
)

# Error bars (seaborn scatterplot doesn't support yerr natively)
for compound in compounds:
    sub = df[df[COMPOUND] == compound]
    ax.errorbar(
        sub[CONCENTRATION],
        sub[RESPONSE],
        yerr=sub[SEM],
        fmt="none",
        ecolor=palette_dict[compound],
        capsize=4,
        capthick=1.5,
        elinewidth=1.5,
        alpha=0.7,
        zorder=4,
    )

# EC50 dashed reference lines and value annotations
for compound in fitted:
    bottom, top, ec50_val, _ = fit_params[compound]
    half_resp = bottom + (top - bottom) / 2
    ax.hlines(
        half_resp,
        x_fit[0],
        ec50_val,
        colors=palette_dict[compound],
        linestyles="dashed",
        linewidth=1.2,
        alpha=0.55,
        zorder=3,
    )
    ax.vlines(
        ec50_val,
        y_min,
        half_resp,
        colors=palette_dict[compound],
        linestyles="dashed",
        linewidth=1.2,
        alpha=0.55,
        zorder=3,
    )
    if ec50_val < 1e-6:
        ec50_label = f"EC50 = {ec50_val * 1e9:.0f} nM"
    else:
        ec50_label = f"EC50 = {ec50_val * 1e6:.1f} μM"
    ax.text(
        ec50_val * 2.5, half_resp + 4, ec50_label, fontsize=7.5, color=palette_dict[compound], va="bottom", ha="left"
    )

# Asymptote reference lines (top and bottom plateaus)
for compound in fitted:
    for level in fit_params[compound][:2]:
        ax.axhline(
            level, color=palette_dict[compound], linestyle=(0, dash_dict[compound]), linewidth=0.8, alpha=0.35, zorder=1
        )

# Style
ax.set_xscale("log")
ax.set_xlabel(CONCENTRATION, fontsize=10, color=INK)
ax.set_ylabel(RESPONSE, fontsize=10, color=INK)
ax.set_title("curve-dose-response · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.set_ylim(y_min, y_max)

# Custom legend (explicit handles for line + marker + CI patch)
legend_handles = [Line2D([0], [0], color=palette_dict[c], linewidth=2.5, label=f"{c} (fit)") for c in fitted]
legend_handles += [
    Line2D(
        [0],
        [0],
        marker=marker_dict[c],
        color="none",
        markerfacecolor=palette_dict[c],
        markersize=8,
        markeredgecolor=PAGE_BG,
        label=f"{c} (data)",
    )
    for c in compounds
]
if ci_compound is not None:
    legend_handles.append(
        Patch(facecolor=palette_dict[ci_compound], alpha=0.25, label=f"{CI_SHARE}% CI ({ci_compound})")
    )
ax.legend(handles=legend_handles, fontsize=8, frameon=True, loc="upper left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT)

# Save — bbox_inches omitted (must stay default None per seaborn canvas contract)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

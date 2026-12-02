"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.stats import t as t_dist


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions, one per compound in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
Y_LIMITS = (-5, 105)  # response is a percentage; small margin around 0 and 100
MINOR_SUBS = np.arange(2, 10) * 0.1  # minor log ticks inside each decade
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]  # redundant shape encoding per compound
ANNOT_SHIFTS = [(30, 13), (1 / 5, 14)]  # (concentration factor, response offset) for the EC50 callouts

# Columns: set these to your table's column names
CONCENTRATION = "Concentration"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
concs = np.logspace(-9, -4, 8)
sem_values = {
    "Erlotinib": [2.5, 3.0, 4.5, 5.0, 4.0, 3.5, 2.8, 2.0],
    "Lapatinib": [3.0, 3.5, 5.0, 4.5, 5.5, 4.0, 3.0, 2.5],
}
true_params = {"Erlotinib": (5.0, 95.0, 3e-7, 1.2), "Lapatinib": (8.0, 80.0, 5e-6, 0.9)}
rows = []
for name, (bottom, top, ec50, hill) in true_params.items():
    true_response = bottom + (top - bottom) / (1 + (ec50 / concs) ** hill)
    measured = true_response + np.random.normal(0, 2, len(concs))
    rows.append(pd.DataFrame({COMPOUND: name, CONCENTRATION: concs, RESPONSE: measured, SEM: sem_values[name]}))
df = pd.concat(rows, ignore_index=True)


# Plot
def logistic4pl(conc, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)


title = "curve-dose-response · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

compounds = list(df[COMPOUND].drop_duplicates())
conc_smooth = np.logspace(np.log10(df[CONCENTRATION].min()) - 0.5, np.log10(df[CONCENTRATION].max()) + 0.5, 300)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_ylim(*Y_LIMITS)

handles = {}
hill_texts = []
for i, name in enumerate(compounds):
    color = IMPRINT_PALETTE[i]
    sub = df[df[COMPOUND] == name].dropna(subset=[CONCENTRATION, RESPONSE])
    conc = sub[CONCENTRATION].to_numpy()
    resp = sub[RESPONSE].to_numpy()
    data_art = ax.errorbar(
        conc,
        resp,
        yerr=sub[SEM].to_numpy(),
        fmt=MARKERS[i],
        markersize=8,
        color=color,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
        elinewidth=1.5,
        capsize=4,
        capthick=1.5,
        zorder=5,
        label=f"{name} (data)",
    )
    handles[name] = (data_art,)
    if len(conc) < 4:  # a four-parameter fit needs at least four points
        continue

    # Fit the four-parameter logistic curve
    p0 = [resp.min(), resp.max(), np.sqrt(conc.min() * conc.max()), 1.0]
    popt, pcov = curve_fit(logistic4pl, conc, resp, p0=p0, maxfev=10000)
    fit = logistic4pl(conc_smooth, *popt)
    ec50_fit = popt[2]
    half_response = popt[0] + (popt[1] - popt[0]) / 2

    # 95% CI for the first compound via delta method with covariance propagation
    if i == 0:
        dof = max(len(conc) - len(popt), 1)
        t_val = t_dist.ppf(0.975, dof)
        step = 1e-8 * np.abs(popt) + 1e-15
        jacobian = np.zeros((len(conc_smooth), len(popt)))
        for k in range(len(popt)):
            params_up = popt.copy()
            params_up[k] += step[k]
            params_dn = popt.copy()
            params_dn[k] -= step[k]
            jacobian[:, k] = (logistic4pl(conc_smooth, *params_up) - logistic4pl(conc_smooth, *params_dn)) / (
                2 * step[k]
            )
        pred_se = np.sqrt(np.maximum(np.sum(jacobian @ pcov * jacobian, axis=1), 0))
        band = ax.fill_between(
            conc_smooth, fit - t_val * pred_se, fit + t_val * pred_se, alpha=0.15, color=color, label=f"95% CI ({name})"
        )
        handles["ci"] = band

    (fit_line,) = ax.plot(conc_smooth, fit, linewidth=2.5, color=color, label=f"{name} (fit)")
    handles[name] = (data_art, fit_line)

    # EC50 reference lines at the half-maximal response
    ax.hlines(half_response, conc_smooth[0], ec50_fit, linestyles="dashed", colors=color, linewidth=1.2, alpha=0.6)
    ax.vlines(ec50_fit, Y_LIMITS[0], half_response, linestyles="dashed", colors=color, linewidth=1.2, alpha=0.6)

    # Top and bottom asymptotes
    ax.axhline(y=popt[1], linestyle=(0, (6, 4)), color=color, alpha=0.4, linewidth=1.0)
    ax.axhline(y=popt[0], linestyle=(0, (6, 4)), color=color, alpha=0.4, linewidth=1.0)

    # EC50 callout with theme-adaptive box
    ec50_label = f"EC₅₀ = {ec50_fit * 1e9:.0f} nM" if ec50_fit < 1e-6 else f"EC₅₀ = {ec50_fit * 1e6:.1f} µM"
    x_factor, y_offset = ANNOT_SHIFTS[i % len(ANNOT_SHIFTS)]
    rad = -0.2 if i % 2 == 0 else -0.25
    ax.annotate(
        ec50_label,
        xy=(ec50_fit, half_response),
        xytext=(ec50_fit * x_factor, half_response + y_offset),
        fontsize=8,
        fontweight="bold",
        color=color,
        arrowprops={"arrowstyle": "->", "color": color, "lw": 1.2, "connectionstyle": f"arc3,rad={rad}"},
        bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": color, "alpha": 0.9},
        zorder=10,
    )
    hill_texts.append(f"{name} = {popt[3]:.2f}")

# Hill slope footer
ax.text(
    0.98,
    0.02,
    "Hill slopes:  " + "  |  ".join(hill_texts),
    transform=ax.transAxes,
    fontsize=8,
    color=INK_MUTED,
    ha="right",
    va="bottom",
    style="italic",
)

# Style
ax.set_xscale("log")
ax.set_xlabel(CONCENTRATION, fontsize=10, color=INK)
ax.set_ylabel(RESPONSE, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Custom concentration formatter — shows nM below 1 µM, µM above
ax.xaxis.set_major_formatter(
    ticker.FuncFormatter(lambda x, _: f"{x * 1e9:.0f} nM" if x < 1e-6 else f"{x * 1e6:.0f} µM")
)
ax.xaxis.set_minor_locator(ticker.LogLocator(base=10.0, subs=MINOR_SUBS, numticks=50))
ax.xaxis.set_minor_formatter(ticker.NullFormatter())
ax.tick_params(axis="x", which="minor", length=3, width=0.6, colors=INK_SOFT)

# Legend — per compound: data, fit; then the CI band
legend_handles = []
for name in compounds:
    legend_handles.extend(handles[name])
if "ci" in handles:
    legend_handles.append(handles["ci"])
(asymptote_key,) = ax.plot(
    [], [], linestyle=(0, (6, 4)), color=INK_MUTED, alpha=0.6, linewidth=1.0, label="Asymptotes (top, bottom)"
)
legend_handles.append(asymptote_key)
leg = ax.legend(legend_handles, [h.get_label() for h in legend_handles], fontsize=8, loc="upper left", framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.13)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

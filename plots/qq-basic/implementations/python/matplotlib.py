""" anyplot.ai
qq-basic: Basic Q-Q Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Imprint palette: position 1 for the points, position 2 for the reference line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
REF_COLOR = IMPRINT_PALETTE[1]

# Columns: set this to your table's column name
SAMPLE = "Systolic blood pressure (mmHg)"  # role: sample

# Data: replace this block with your own table, for example df = pd.read_csv("sample.csv")
rng = np.random.default_rng(42)
df = pd.DataFrame({SAMPLE: np.concatenate([rng.normal(120, 10, 75), rng.normal(155, 15, 25)])})

# Plot: reads only df and the constants above
sample_std = (df[SAMPLE] - df[SAMPLE].mean()) / df[SAMPLE].std(ddof=1)
(theoretical_q, sample_q), _ = stats.probplot(sample_std, dist="norm")

# 95% pointwise confidence band: where sample quantiles should fall if data were normal
n = len(sample_std)
probs = (np.arange(1, n + 1) - 0.5) / n
se = np.sqrt(probs * (1 - probs)) / (np.sqrt(n) * stats.norm.pdf(theoretical_q))
ci_low = theoretical_q - 1.96 * se
ci_high = theoretical_q + 1.96 * se

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# 95% confidence band — points outside reveal non-normality
ax.fill_between(theoretical_q, ci_low, ci_high, color=BRAND, alpha=0.22, label="95% CI band", zorder=1)

# Sample quantile scatter
ax.scatter(theoretical_q, sample_q, s=110, alpha=0.75, color=BRAND, edgecolors=PAGE_BG, linewidths=0.8, zorder=3)

# Reference line y = x
ref_lo = min(theoretical_q.min(), sample_q.min())
ref_hi = max(theoretical_q.max(), sample_q.max())
ax.plot(
    [ref_lo, ref_hi],
    [ref_lo, ref_hi],
    color=REF_COLOR,
    linewidth=2.5,
    linestyle="--",
    label="Reference line (y = x)",
    zorder=2,
)

# Style
ax.set_xlabel("Theoretical Quantiles", fontsize=10, color=INK)
ax.set_ylabel("Sample Quantiles", fontsize=10, color=INK)
ax.set_title("qq-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.xaxis.grid(True, alpha=0.06, linewidth=0.8, color=INK)

leg = ax.legend(fontsize=8, loc="lower right")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

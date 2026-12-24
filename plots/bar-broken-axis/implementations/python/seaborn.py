""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 83/100 | Created: 2026-12-24
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — every bar takes it
NEUTRAL = INK  # Imprint neutral anchor: the break marks, a tone no bar has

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
    },
)


# Constants
def nice_step(span, ticks=5):
    """Round tick step (1, 2 or 5 times a power of ten) giving about `ticks` steps over `span`."""
    raw = max(span, 1e-9) / ticks
    power = 10 ** np.floor(np.log10(raw))
    return power * min((m for m in (1, 2, 5, 10) if m * power >= raw), default=10)


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BACKORDERS = "Open backorders (units)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("backorders.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Paint",
            "Garden",
            "Lighting",
            "Plumbing",
            "Electrical",
            "Hand Tools",
            "Flooring",
            "Seasonal Decor",
            "Kitchen & Bath",
        ],
        BACKORDERS: [14, 32, 0, 26, 1192, 47, 9, 1208, 21],
    }
)

# Plot: reads only df and the constants above
values = df[BACKORDERS].dropna().sort_values().to_numpy(dtype=float)
cut_at = int(np.argmax(np.diff(values))) if len(values) > 1 else 0
low_max = values[cut_at] if len(values) > 1 else 0.0
high_min = values[cut_at + 1] if len(values) > 1 else values.max()
max_value = values.max()

step = nice_step(low_max * 1.15)
lower_limit = np.ceil(max(low_max * 1.15, step) / step) * step
upper_limit = np.floor((high_min - step / 2) / step) * step
upper_top = np.ceil((max_value + 0.15 * lower_limit) / step) * step

order = list(dict.fromkeys(df[DEPARTMENT].dropna()))
x_positions = np.arange(len(order))

fig, (ax_top, ax_low) = plt.subplots(
    2, 1, sharex=True, figsize=(8, 4.5), dpi=400, gridspec_kw={"height_ratios": [upper_top - upper_limit, lower_limit]}
)
for ax in (ax_top, ax_low):
    sns.barplot(
        data=df,
        x=DEPARTMENT,
        y=BACKORDERS,
        order=order,
        color=BRAND,
        width=0.62,
        errorbar=None,
        saturation=1,
        edgecolor=PAGE_BG,
        linewidth=0,
        ax=ax,
    )
    ax.yaxis.grid(True, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", labelsize=8, length=0)
    ax.set_ylabel("")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.0f}"))

ax_low.set_ylim(0, lower_limit)
ax_low.set_yticks(np.arange(0, lower_limit + step / 2, step))
ax_top.set_ylim(upper_limit, upper_top)
ax_top.set_yticks(np.arange(upper_limit, upper_top + step / 2, step))

sns.despine(ax=ax_low, top=True, right=True)
sns.despine(ax=ax_top, top=True, right=True, bottom=True)
ax_top.tick_params(axis="x", bottom=False, labelbottom=False)
ax_top.set_xlabel("")

# Break marks: the same slash on the axis line and on every bar that crosses the gap
slash = {
    "marker": [(-1, -0.45), (1, 0.45)],
    "markersize": 15,
    "linestyle": "none",
    "color": NEUTRAL,
    "mec": NEUTRAL,
    "mew": 1.6,
    "clip_on": False,
    "zorder": 5,
}
ax_low.plot([0], [1], transform=ax_low.transAxes, **slash)
ax_top.plot([0], [0], transform=ax_top.transAxes, **slash)

heights = df.set_index(DEPARTMENT)[BACKORDERS].reindex(order)
for x, height in zip(x_positions, heights, strict=True):
    if pd.isna(height):
        continue
    label = f"{height:,.0f}"
    if height > lower_limit:
        ax_low.plot([x], [lower_limit], **slash)
        ax_top.plot([x], [upper_limit], **slash)
        ax_top.annotate(
            label,
            (x, height),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=INK,
        )
    else:
        ax_low.annotate(
            label,
            (x, height),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=INK,
        )

# Style
ax_low.set_xticks(x_positions, [textwrap.fill(str(name), 11) for name in order])
ax_low.set_xlabel(DEPARTMENT, fontsize=10, color=INK)
fig.supylabel(BACKORDERS, fontsize=10, color=INK, x=0.012)

title = "Distribution Center Backorders · bar-broken-axis · python · seaborn · anyplot.ai"
fig.suptitle(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK)
ax_top.set_title(
    f"Axis skips {lower_limit:,.0f} to {upper_limit:,.0f} units", loc="left", fontsize=9, color=INK_SOFT, style="italic"
)

# Save
plt.tight_layout(h_pad=1.1, rect=(0.02, 0, 1, 1))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

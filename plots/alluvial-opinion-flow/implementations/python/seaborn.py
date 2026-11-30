"""anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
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
# Ordered Likert levels take steps of the Imprint diverging marks ramp: red pole (bad), grey midpoint, green pole (good)
DIV_MARKS = [(0.0, "#AE3030"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#009E73")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_MARKS)
STABLE_ALPHA = 0.58  # flows of respondents who keep their category
CHANGER_ALPHA = 0.25  # flows of respondents who switch category
BAR_WIDTH = 0.8  # node width in x units
TOTAL_HEIGHT = 100  # every wave column is scaled to this height

# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
NEXT_WAVE = "Next wave"  # role: extra
SOURCE = "Opinion in wave"  # role: source_category
TARGET = "Opinion in next wave"  # role: target_category
RESPONDENTS = "Respondents"  # role: flow_count

# Data: AI-assisted diagnostics policy survey, 1,000 respondents over 4 quarterly waves.
# Replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Gradual drift from net-skeptical to net-supportive as clinical evidence grows.
wave_names = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
opinion_names = ["Strongly Support", "Support", "Neutral", "Oppose", "Strongly Oppose"]
# One matrix per wave pair: row = opinion in the wave, column = opinion in the next wave
transitions = [
    [[65, 10, 3, 1, 1], [22, 115, 8, 3, 2], [7, 55, 215, 18, 5], [4, 12, 25, 230, 29], [2, 8, 19, 18, 123]],
    [[85, 12, 2, 1, 0], [30, 150, 12, 5, 3], [8, 65, 175, 17, 5], [5, 15, 30, 210, 10], [2, 8, 21, 7, 122]],
    [[120, 8, 1, 1, 0], [40, 190, 13, 5, 2], [8, 85, 130, 14, 3], [1, 20, 35, 175, 9], [1, 7, 21, 5, 106]],
]
rows = []
for k, matrix in enumerate(transitions):
    for i, source_name in enumerate(opinion_names):
        for j, target_name in enumerate(opinion_names):
            if matrix[i][j] > 0:
                rows.append((wave_names[k], wave_names[k + 1], source_name, target_name, matrix[i][j]))
df = pd.DataFrame(rows, columns=[WAVE, NEXT_WAVE, SOURCE, TARGET, RESPONDENTS])

# Plot: reads only df and the constants above
waves = list(dict.fromkeys(df[WAVE])) + [df[NEXT_WAVE].iloc[-1]]
categories = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
n_waves = len(waves)

# Respondents per category and wave: outflow of each wave, inflow for the last one
out_counts = df.pivot_table(index=SOURCE, columns=WAVE, values=RESPONDENTS, aggfunc="sum", sort=False)
last_counts = df[df[NEXT_WAVE] == waves[-1]].groupby(TARGET, sort=False)[RESPONDENTS].sum()
counts = np.column_stack([out_counts.reindex(categories)[waves[:-1]].to_numpy(), last_counts.reindex(categories)])
counts = np.nan_to_num(counts)

# categories run from the good pole (first) to the bad pole (last); the ramp runs bad (0) to good (1)
category_colors = {cat: to_hex(imprint_div(1 - i / (len(categories) - 1))) for i, cat in enumerate(categories)}
# Desaturated variants for changing flows (seaborn-native desaturation)
changer_colors = {cat: sns.desaturate(col, 0.35) for cat, col in category_colors.items()}

# Label colors: lighten the red on the dark page so the text keeps its contrast
label_colors = dict(category_colors)
if THEME == "dark":
    label_colors[categories[-1]] = "#E06060"
    label_colors[categories[len(categories) // 2]] = INK_MUTED


# Black or white text, whichever contrasts more with the block it sits on
def on_block(color):
    luminance = np.dot(to_rgb(color), [0.2126, 0.7152, 0.0722])
    return "#1A1A17" if luminance > 0.3 else "#FFFFFF"


# Figure: main alluvial panel + net change sidebar
fig = plt.figure(figsize=(8, 4.5), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
gs = fig.add_gridspec(1, 2, width_ratios=[5, 1])
ax = fig.add_subplot(gs[0, 0])
ax_net = fig.add_subplot(gs[0, 1])
ax.set_facecolor(PAGE_BG)
ax_net.set_facecolor(PAGE_BG)

# Main alluvial diagram
x_positions = np.linspace(0, 10, n_waves)
node_positions = {}

for wave_idx, wave in enumerate(waves):
    x = x_positions[wave_idx]
    wave_total = counts[:, wave_idx].sum()
    y_bottom = 0

    for cat_idx, category in enumerate(categories):
        height = (counts[cat_idx, wave_idx] / wave_total) * TOTAL_HEIGHT
        y_top = y_bottom + height
        node_positions[(wave_idx, category)] = (y_bottom, y_top)

        ax.add_patch(
            mpatches.Rectangle(
                (x - BAR_WIDTH / 2, y_bottom),
                BAR_WIDTH,
                height,
                facecolor=category_colors[category],
                edgecolor=PAGE_BG,
                linewidth=1.0,
            )
        )

        count_val = int(counts[cat_idx, wave_idx])
        if wave_idx == 0:
            # Single-line for short nodes (<= 8% of total) to prevent crowding
            label_text = f"{category} (n={count_val})" if height <= 8 else f"{category}\n(n={count_val})"
            ax.text(
                x - BAR_WIDTH / 2 - 0.15,
                (y_bottom + y_top) / 2,
                label_text,
                ha="right",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=label_colors[category],
            )
        elif wave_idx == n_waves - 1:
            ax.text(
                x + BAR_WIDTH / 2 + 0.15,
                (y_bottom + y_top) / 2,
                f"n={count_val}",
                ha="left",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=label_colors[category],
            )
        elif height > 9:
            ax.text(
                x,
                (y_bottom + y_top) / 2,
                f"{count_val}",
                ha="center",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=on_block(category_colors[category]),
            )
        y_bottom = y_top

    ax.text(x, TOTAL_HEIGHT + 3, wave, ha="center", va="bottom", fontsize=9, fontweight="bold", color=INK)

# Draw Bezier flow bands: changers first (low z), stable flows on top (high z)
for flow_idx in range(n_waves - 1):
    x0 = x_positions[flow_idx]
    x1 = x_positions[flow_idx + 1]
    wave0_total = counts[:, flow_idx].sum()
    wave1_total = counts[:, flow_idx + 1].sum()

    step = df[df[WAVE] == waves[flow_idx]]
    sorted_flows = step.assign(stable=step[SOURCE] == step[TARGET]).sort_values("stable", kind="stable")
    source_offsets = {cat: node_positions[(flow_idx, cat)][0] for cat in categories}
    target_offsets = {cat: node_positions[(flow_idx + 1, cat)][0] for cat in categories}

    for source_cat, target_cat, flow_value, is_stable in sorted_flows[
        [SOURCE, TARGET, RESPONDENTS, "stable"]
    ].itertuples(index=False):
        source_height = (flow_value / wave0_total) * TOTAL_HEIGHT
        target_height = (flow_value / wave1_total) * TOTAL_HEIGHT

        y0_bot = source_offsets[source_cat]
        y0_top = y0_bot + source_height
        y1_bot = target_offsets[target_cat]
        y1_top = y1_bot + target_height

        band_x0 = x0 + BAR_WIDTH / 2
        band_x1 = x1 - BAR_WIDTH / 2
        cx0 = band_x0 + 0.4 * (band_x1 - band_x0)
        cx1 = band_x0 + 0.6 * (band_x1 - band_x0)

        verts = [
            (band_x0, y0_bot),
            (cx0, y0_bot),
            (cx1, y1_bot),
            (band_x1, y1_bot),
            (band_x1, y1_top),
            (cx1, y1_top),
            (cx0, y0_top),
            (band_x0, y0_top),
            (band_x0, y0_bot),
        ]
        codes = [
            Path.MOVETO,
            Path.CURVE4,
            Path.CURVE4,
            Path.CURVE4,
            Path.LINETO,
            Path.CURVE4,
            Path.CURVE4,
            Path.CURVE4,
            Path.CLOSEPOLY,
        ]
        alpha = STABLE_ALPHA if is_stable else CHANGER_ALPHA
        color = category_colors[source_cat] if is_stable else changer_colors[source_cat]
        ax.add_patch(
            mpatches.PathPatch(Path(verts, codes), facecolor=color, edgecolor=color, linewidth=0.3, alpha=alpha)
        )

        source_offsets[source_cat] = y0_top
        target_offsets[target_cat] = y1_top

ax.set_xlim(x_positions[0] - 5.0, x_positions[-1] + 2.5)
ax.set_ylim(-8, TOTAL_HEIGHT * 1.15)
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax, left=True, bottom=True, top=True, right=True)

# Net change sidebar: seaborn barplot colored by category
net_changes = counts[:, -1] - counts[:, 0]
df_net = pd.DataFrame({"Category": categories, "Net Change": net_changes.tolist()})
cat_order = categories[::-1]

sns.barplot(
    data=df_net,
    x="Net Change",
    y="Category",
    hue="Category",
    palette=category_colors,
    legend=False,
    order=cat_order,
    ax=ax_net,
)

net_span = np.abs(net_changes).max()
for i, cat in enumerate(cat_order):
    val = int(net_changes[categories.index(cat)])
    sign = "+" if val > 0 else ""
    offset = 0.02 * net_span if val >= 0 else -0.02 * net_span
    ha = "left" if val >= 0 else "right"
    ax_net.text(
        val + offset, i, f"{sign}{val}", ha=ha, va="center", fontsize=8, fontweight="bold", color=label_colors[cat]
    )

ax_net.set_title("Net Shift\nQ1→Q4", fontsize=9, fontweight="bold", pad=8, color=INK)
ax_net.set_ylabel("")
ax_net.set_xlabel("")
ax_net.tick_params(axis="y", length=0)
ax_net.set_yticklabels([])
ax_net.tick_params(axis="x", labelsize=7.5, colors=INK_SOFT)
ax_net.axvline(0, color=INK_SOFT, linewidth=0.8, zorder=0)
ax_net.set_xlim(min(net_changes.min(), 0) - 0.5 * net_span, max(net_changes.max(), 0) + 0.5 * net_span)
ax_net.xaxis.grid(True, alpha=0.15, linewidth=0.5, color=INK)
sns.despine(ax=ax_net, left=True)

# Title and footnote
title = "alluvial-opinion-flow · python · seaborn · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(round(12 * ratio), 8)
fig.suptitle(title, fontsize=title_fontsize, fontweight="bold", color=INK, y=0.97)
fig.text(
    0.42,
    0.01,
    f"AI-Assisted Diagnostics Survey · {int(counts[:, 0].sum()):,} respondents · Stable flows at higher opacity · block numbers are respondents",
    ha="center",
    va="bottom",
    fontsize=7,
    color=INK_MUTED,
    style="italic",
)

fig.subplots_adjust(left=0.12, right=0.98, top=0.88, bottom=0.06, wspace=0.08)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

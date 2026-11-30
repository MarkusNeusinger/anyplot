"""anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys


sys.path = [p for p in sys.path if "implementations" not in p]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_rect,
    geom_ribbon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_manual,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DIV_MID = "#6B6A63" if THEME == "light" else "#686762"  # imprint_div marks midpoint
DIV_POLES = (IMPRINT_PALETTE[0], IMPRINT_PALETTE[4])  # green agree pole, red disagree pole

NODE_WIDTH = 0.08  # layout units of the 0-1 canvas
NODE_GAP = 0.018
TOTAL_HEIGHT = 0.75
Y_START = 0.90
BAND_HALF_WIDTH = 0.09
HEADER_Y = 0.955
DELTA_SHARE = 0.015  # category changes above this share get a label
ALPHA_STABLE = 0.55
ALPHA_NET = 0.42  # the dominant direction of a net flow
ALPHA_MINOR = 0.30


def label_ink(hex_color):
    """White on dark fills, near-black on light fills (WCAG relative luminance)."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return "#1A1A17" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.3 else "white"


def blend(stops, t):
    """Colour at position t (0-1) along evenly spaced hex stops."""
    pos = min(t * (len(stops) - 1), len(stops) - 1 - 1e-9)
    lo, f = int(pos), pos - int(pos)
    a, b = [[int(h[i : i + 2], 16) for i in (1, 3, 5)] for h in (stops[lo], stops[lo + 1])]
    return "#" + "".join(f"{round(x + (y - x) * f):02X}" for x, y in zip(a, b, strict=True))


# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
SOURCE = "Opinion in wave"  # role: source_category
TARGET = "Opinion in next wave"  # role: target_category
FLOW = "Respondents"  # role: flow_count
NEXT_WAVE = "Next wave"  # role: extra

# Data: opinion survey tracking 1000 respondents across 4 waves; replace with your own table,
# one row per transition, for example df = pd.read_csv("waves.csv")
# Gradual shift: moderate positions erode toward extremes
categories = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
transition_matrices = {
    ("Wave 1", "Wave 2"): [
        [154, 18, 5, 2, 1],
        [22, 195, 28, 5, 0],
        [3, 20, 138, 22, 7],
        [0, 5, 18, 155, 22],
        [1, 3, 5, 15, 156],
    ],
    ("Wave 2", "Wave 3"): [
        [153, 15, 8, 2, 2],
        [30, 175, 25, 8, 3],
        [5, 18, 128, 30, 13],
        [0, 5, 12, 150, 32],
        [2, 2, 5, 10, 167],
    ],
    ("Wave 3", "Wave 4"): [
        [166, 15, 5, 2, 2],
        [35, 148, 22, 8, 2],
        [3, 12, 98, 42, 23],
        [0, 3, 8, 142, 47],
        [2, 2, 3, 12, 198],
    ],
}
df = pd.DataFrame(
    [
        {WAVE: wave, NEXT_WAVE: next_wave, SOURCE: categories[i], TARGET: categories[j], FLOW: count}
        for (wave, next_wave), matrix in transition_matrices.items()
        for i, row in enumerate(matrix)
        for j, count in enumerate(row)
        if count > 0
    ]
)

# Plot: reads only df and the constants above
waves = df[WAVE].unique().tolist() + [df[NEXT_WAVE].iloc[-1]]
cats = pd.unique(pd.concat([df[SOURCE], df[TARGET]]).dropna()).tolist()
cat_rank = {cat: i for i, cat in enumerate(cats)}
# Ordered levels take evenly spaced steps of the diverging ramp: pole -> grey midpoint -> pole
ramp = [DIV_POLES[0], DIV_MID, DIV_POLES[1]]
cat_colors = {cat: blend(ramp, i / (len(cats) - 1)) for i, cat in enumerate(cats)}
n_waves = len(waves)
x_positions = np.linspace(0.23, 0.79, n_waves)
transitions = df.dropna(subset=[FLOW]).assign(
    fw=lambda d: d[WAVE].map({w: i for i, w in enumerate(waves)}),
    is_stable=lambda d: d[SOURCE] == d[TARGET],
    from_ord=lambda d: d[SOURCE].map(cat_rank),
    to_ord=lambda d: d[TARGET].map(cat_rank),
)
transitions["tw"] = transitions["fw"] + 1
transitions = transitions.sort_values(
    ["fw", "from_ord", "is_stable", "to_ord"], ascending=[True, True, False, True]
).reset_index(drop=True)

# Node positions: each wave's column is a stack of category blocks sized by respondents
node_positions = {}
for w in range(n_waves):
    if w == 0:
        totals = transitions[transitions["fw"] == 0].groupby(SOURCE)[FLOW].sum()
    else:
        totals = transitions[transitions["tw"] == w].groupby(TARGET)[FLOW].sum()
    total_n = totals.sum()
    current_y = Y_START
    for cat in cats:
        n = totals.get(cat, 0)
        height = (n / total_n) * TOTAL_HEIGHT
        node_positions[(w, cat)] = {
            "y_top": current_y,
            "y_bottom": current_y - height,
            "height": height,
            "count": int(n),
            "offset_out": 0.0,
            "offset_in": 0.0,
        }
        current_y -= height + NODE_GAP

nodes_df = pd.DataFrame(
    [
        {
            "xmin": x_positions[w] - NODE_WIDTH / 2,
            "xmax": x_positions[w] + NODE_WIDTH / 2,
            "ymin": pos["y_bottom"],
            "ymax": pos["y_top"],
            "label_x": x_positions[w],
            "label_y": (pos["y_top"] + pos["y_bottom"]) / 2,
            "count": pos["count"],
            "category": cat,
            "ink": label_ink(cat_colors[cat]),
        }
        for (w, cat), pos in node_positions.items()
    ]
)

# Net flow between each pair of categories per wave pair, positive when it runs toward the later category
net_flows = {}
for _, row in transitions[~transitions["is_stable"]].iterrows():
    fc, tc = cat_rank[row[SOURCE]], cat_rank[row[TARGET]]
    key = (row["fw"], min(fc, tc), max(fc, tc))
    net_flows[key] = net_flows.get(key, 0) + (1 if fc < tc else -1) * row[FLOW]

# Flow ribbons: cubic smoothstep between the node edges, width proportional to respondents
flow_polys = []
t_param = np.linspace(0, 1, 40)
smooth = 3 * t_param**2 - 2 * t_param**3
for _, row in transitions.iterrows():
    fw, tw, fc, tc, count = row["fw"], row["tw"], row[SOURCE], row[TARGET], row[FLOW]
    src = node_positions[(fw, fc)]
    tgt = node_positions[(tw, tc)]
    src_total = transitions[(transitions["fw"] == fw) & (transitions[SOURCE] == fc)][FLOW].sum()
    tgt_total = transitions[(transitions["tw"] == tw) & (transitions[TARGET] == tc)][FLOW].sum()
    fh_src = (count / src_total) * src["height"]
    fh_tgt = (count / tgt_total) * tgt["height"]

    src_y_top = src["y_top"] - src["offset_out"]
    tgt_y_top = tgt["y_top"] - tgt["offset_in"]
    src["offset_out"] += fh_src
    tgt["offset_in"] += fh_tgt
    wave_total = transitions[transitions["fw"] == fw][FLOW].sum()

    if row["is_stable"]:
        alpha = ALPHA_STABLE
    else:
        a, b = cat_rank[fc], cat_rank[tc]
        net = net_flows[(fw, min(a, b), max(a, b))]
        dominant = (a < b and net > 0) or (a > b and net < 0)
        alpha = ALPHA_NET if dominant and abs(net) > 0.01 * wave_total else ALPHA_MINOR

    x_left = x_positions[fw] + NODE_WIDTH / 2
    x_right = x_positions[tw] - NODE_WIDTH / 2
    x_vals = x_left + (x_right - x_left) * t_param
    y_top_curve = src_y_top + (tgt_y_top - src_y_top) * smooth
    y_bot_curve = (src_y_top - fh_src) + ((tgt_y_top - fh_tgt) - (src_y_top - fh_src)) * smooth
    flow_polys.append(
        pd.DataFrame(
            {
                "x": x_vals,
                "ymin": y_bot_curve,
                "ymax": y_top_curve,
                "flow_id": f"{fw}_{tw}_{fc}_{tc}",
                "from_cat": fc,
                "alpha": alpha,
            }
        )
    )
flows_df = pd.concat(flow_polys, ignore_index=True)

# Delta labels for significant wave-over-wave changes in a category's size
wave_changes = []
for w in range(n_waves - 1):
    for cat in cats:
        delta = node_positions[(w + 1, cat)]["count"] - node_positions[(w, cat)]["count"]
        if abs(delta) >= DELTA_SHARE * transitions[transitions["fw"] == w][FLOW].sum():
            nxt = node_positions[(w + 1, cat)]
            wave_changes.append(
                {
                    "x": (x_positions[w] + x_positions[w + 1]) / 2,
                    "y": (nxt["y_top"] + nxt["y_bottom"]) / 2 + 0.015,
                    "ink": INK,
                    "label": f"{'+' if delta > 0 else ''}{delta}",
                }
            )
changes_df = pd.DataFrame(wave_changes)

# Subtle column bands for framing
bands_df = pd.DataFrame(
    {
        "xmin": x_positions - BAND_HALF_WIDTH,
        "xmax": x_positions + BAND_HALF_WIDTH,
        "ymin": 0.03,
        "ymax": HEADER_Y - 0.015,
    }
)

title = "alluvial-opinion-flow · python · plotnine · anyplot.ai"
n_resp = int(transitions[transitions["fw"] == 0][FLOW].sum())
subtitle = f"Tracking {n_resp:,} respondents across {n_waves} waves — Neutral erodes as views shift toward extremes"

plot = (
    ggplot()
    + geom_rect(
        bands_df,
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=INK,
        alpha=0.07,
        color=None,
        inherit_aes=False,
        show_legend=False,
    )
    + geom_ribbon(
        flows_df, aes(x="x", ymin="ymin", ymax="ymax", group="flow_id", fill="from_cat", alpha="alpha"), color=None
    )
    + scale_alpha_identity()
    + geom_rect(
        nodes_df, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="category"), color=PAGE_BG, size=0.6
    )
    + geom_text(
        nodes_df,
        aes(x="label_x", y="label_y", label="count", color="ink"),
        ha="center",
        va="center",
        size=8,
        fontweight="bold",
    )
    + geom_label(
        changes_df,
        aes(x="x", y="y", label="label", color="ink"),
        size=9,
        fontweight="bold",
        va="center",
        ha="center",
        show_legend=False,
        fill=ELEVATED_BG,
        label_size=0,
        label_padding=0.12,
    )
    + scale_fill_manual(values=cat_colors, name="Opinion", breaks=cats)
    + scale_color_identity()
    + guides(fill=guide_legend(override_aes={"alpha": 1}))
    + labs(title=title, subtitle=subtitle, x="", y="")
    + coord_cartesian(xlim=(-0.1, 1.14), ylim=(0.02, 0.985), expand=False)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid=element_blank(),
        panel_border=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_blank(),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=8, ha="center", color=INK_SOFT, margin={"b": 8}),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=9, color=INK_SOFT),
        legend_title=element_text(size=10, weight="bold", color=INK),
        legend_position="right",
        plot_margin=0.01,
    )
)

# Wave column headers
for w, label in enumerate(waves):
    plot = plot + annotate(
        "text", x=x_positions[w], y=HEADER_Y, label=label, size=10, color=INK, fontweight="bold", ha="center"
    )

# Category labels flanking the first and the last wave
for w, side, ha in ((0, -1, "right"), (n_waves - 1, 1, "left")):
    for cat in cats:
        pos = node_positions[(w, cat)]
        plot = plot + annotate(
            "text",
            x=x_positions[w] + side * (NODE_WIDTH / 2 + 0.015),
            y=(pos["y_top"] + pos["y_bottom"]) / 2,
            label=cat,
            size=9,
            color=INK,
            fontweight="bold",
            ha=ha,
            va="center",
        )

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)

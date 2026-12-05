"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the installed plotnine package

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_equal,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Slightly lighter than PAGE_BG in dark mode so ring boundaries remain visible
RING_SEP = PAGE_BG if THEME == "light" else "#2E2D2B"

# Imprint palette: all eight positions, one per top-level category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_DARK = "#1A1A17"  # text on fills that are light enough for dark ink
LABEL_LIGHT = "#F0EFE8"  # text on fills that are dark enough for light ink
RING_ALPHA = [1.0, 0.72, 0.48]  # fill opacity per ring, inner to outer: same hue, lighter shade outward
RING_RADII = [(0.18, 0.46), (0.52, 0.82), (0.88, 1.20)]  # (inner, outer) radius per ring, gaps between rings
INCH_PER_UNIT = 2.05  # approximate size of one data unit on the 6 in canvas, to fit labels to segments
CHAR_WIDTH = 0.25  # measured glyph width of the rendered text as a fraction of its nominal size


def luminance(hex_color):
    rgb = np.array([int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


def blend(hex_color, alpha, background):
    fg = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)])
    bg = np.array([int(background[i : i + 2], 16) for i in (1, 3, 5)])
    return "#" + "".join(f"{round(c):02X}" for c in alpha * fg + (1 - alpha) * bg)


def contrast(a, b):
    la, lb = sorted([luminance(a), luminance(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Team"  # role: level_2
LEVEL_3 = "Subproject"  # role: level_3
VALUE = "Budget ($M)"  # role: value

# Data: company annual budget by department -> team -> subproject, 3 hierarchy levels
# (replace this block with your own table, for example df = pd.read_csv("budget.csv"))
hierarchy = {
    "Engineering": {
        "Frontend": {"Web": 9, "Mobile": 6},
        "Backend": {"API": 8, "Data Pipeline": 7},
        "DevOps": {"Infra": 6, "CI/CD": 4},
    },
    "Marketing": {
        "Digital": {"Paid Ads": 6, "SEO": 4},
        "Brand": {"Design": 5, "Content": 3},
        "Events": {"Conferences": 4, "Webinars": 3},
    },
    "Operations": {
        "HR": {"Recruiting": 5, "Benefits": 3},
        "Finance": {"Accounting": 4, "Payroll": 3},
        "Legal": {"Contracts": 3, "Compliance": 2},
    },
    "R&D": {"Product": {"Roadmap": 5, "UX Research": 3}, "Data Science": {"ML": 4, "Analytics": 3}},
}
df = pd.DataFrame(
    [
        {LEVEL_1: dept, LEVEL_2: team, LEVEL_3: sub, VALUE: value}
        for dept, teams in hierarchy.items()
        for team, subs in teams.items()
        for sub, value in subs.items()
    ]
)

# Plot
levels = [LEVEL_1, LEVEL_2, LEVEL_3]
dept_colors = {dept: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, dept in enumerate(df[LEVEL_1].unique())}
total = df[VALUE].sum()

# Every leaf owns an angular interval; a parent spans the intervals of its children
leaf_end = df[VALUE].cumsum()
df["a0"] = 2 * np.pi * (leaf_end - df[VALUE]) / total - np.pi / 2
df["a1"] = 2 * np.pi * leaf_end / total - np.pi / 2

polygons, labels = [], []
for ring, (level, (r_in, r_out)) in enumerate(zip(levels, RING_RADII, strict=False)):
    keys = levels[: ring + 1]
    spans = (
        df.groupby(keys, sort=False)
        .agg(a0=("a0", "min"), a1=("a1", "max"), value=(VALUE, "sum"), dept=(LEVEL_1, "first"))
        .reset_index()
    )
    for i, seg in spans.iterrows():
        t = np.linspace(seg["a0"], seg["a1"], 60)
        polygons.append(
            pd.DataFrame(
                {
                    "x": np.concatenate([r_in * np.cos(t), r_out * np.cos(t[::-1])]),
                    "y": np.concatenate([r_in * np.sin(t), r_out * np.sin(t[::-1])]),
                    "group": f"{ring}_{i}",
                    "dept": seg["dept"],
                    "ring": ring,
                }
            )
        )

        # Label: tangential text, wrapped at spaces, only where the text fits inside its own segment
        name = str(seg[level])
        text = name.replace(" ", "\n")
        if ring == 0:
            text += f"\n{seg['value'] / total * 100:.0f}%"
        size = [5.4, 6.0, 5.6][ring]
        lines = text.split("\n")
        text_len = max(len(line) for line in lines) * CHAR_WIDTH * size * 2.845 / 72 / INCH_PER_UNIT
        text_thick = len(lines) * 1.1 * size * 2.845 / 72 / INCH_PER_UNIT
        r_mid, a_mid = (r_in + r_out) / 2, (seg["a0"] + seg["a1"]) / 2
        if text_len > 0.92 * r_mid * (seg["a1"] - seg["a0"]) or text_thick > 0.92 * (r_out - r_in):
            continue
        angle = np.degrees(a_mid) - 90
        angle = (angle + 90) % 180 - 90  # keep text upright: within -90..90 degrees
        fill = blend(dept_colors[seg["dept"]], RING_ALPHA[ring], PAGE_BG)
        labels.append(
            {
                "x": r_mid * np.cos(a_mid),
                "y": r_mid * np.sin(a_mid),
                "label": text,
                "angle": angle,
                "ink": max([LABEL_DARK, LABEL_LIGHT], key=lambda c: contrast(c, fill)),
                "ring": ring,
            }
        )

df_polygons = pd.concat(polygons, ignore_index=True)
df_labels = pd.DataFrame(labels)

plot = ggplot()
for ring, alpha in enumerate(RING_ALPHA):
    plot += geom_polygon(
        data=df_polygons[df_polygons["ring"] == ring],
        mapping=aes(x="x", y="y", group="group", fill="dept"),
        color=RING_SEP,
        size=[0.75, 0.5, 0.35][ring],
        alpha=alpha,
    )
    plot += geom_text(
        data=df_labels[df_labels["ring"] == ring],
        mapping=aes(x="x", y="y", label="label", angle="angle", color="ink"),
        size=[5.4, 6.0, 5.6][ring],
        fontweight="bold" if ring == 0 else "normal",
        ha="center",
        va="center",
        lineheight=0.95,
    )
plot = (
    plot
    + scale_fill_manual(values=dept_colors, guide=None)
    + scale_color_identity()
    + coord_equal()
    + scale_x_continuous(limits=(-1.30, 1.30), breaks=[], expand=(0, 0))
    + scale_y_continuous(limits=(-1.30, 1.30), breaks=[], expand=(0, 0))
    + labs(title="sunburst-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks_major_x=element_blank(),
        axis_ticks_major_y=element_blank(),
        axis_ticks_minor_x=element_blank(),
        axis_ticks_minor_y=element_blank(),
        legend_position="none",
        plot_title=element_text(color=INK, size=12, ha="center"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)

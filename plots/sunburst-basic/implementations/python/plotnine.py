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
    scale_alpha_manual,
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
# Slightly lighter than PAGE_BG in dark mode so ring boundaries remain visible
RING_SEP = PAGE_BG if THEME == "light" else "#2E2D2B"

# Imprint palette: all eight positions, one per top-level branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RING_ALPHA = [1.0, 0.72, 0.48]  # one fade step per ring, outward; the branch hue stays
RING_BOUNDS = [(0.20, 0.50), (0.55, 0.88), (0.93, 1.27)]  # inner/outer radius of each ring
LABEL_SIZE = [4.4, 3.4, 2.9]  # geom_text size in mm per ring
TANGENTIAL = [True, True, False]  # inner rings read along the arc, the outer ring along the radius
N_PTS = 60  # arc resolution


def luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Team"  # role: level_2
LEVEL_3 = "Subproject"  # role: level_3
VALUE = "Budget ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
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

# Plot: reads only df and the constants above
levels = [LEVEL_1, LEVEL_2, LEVEL_3]
branches = df[LEVEL_1].unique().tolist()
branch_colors = {b: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, b in enumerate(branches)}
total = df[VALUE].sum()


def arc_polygon(a0, a1, r_in, r_out):
    t = np.linspace(a0, a1, N_PTS)
    return np.concatenate([r_in * np.cos(t), r_out * np.cos(t[::-1])]), np.concatenate(
        [r_in * np.sin(t), r_out * np.sin(t[::-1])]
    )


poly_rows, ring_labels = [], []
for ring, (r_in, r_out) in enumerate(RING_BOUNDS):
    # One segment per distinct path down to this ring, in the data's order
    segs = df.groupby(levels[: ring + 1], sort=False)[VALUE].sum().reset_index()
    segs["a1"] = 2 * np.pi * segs[VALUE].cumsum() / total - np.pi / 2
    segs["a0"] = segs["a1"] - 2 * np.pi * segs[VALUE] / total
    for seg_id, seg in segs.iterrows():
        xs, ys = arc_polygon(seg["a0"], seg["a1"], r_in, r_out)
        poly_rows.append(
            pd.DataFrame({"x": xs, "y": ys, "group": f"{ring}_{seg_id}", LEVEL_1: seg[LEVEL_1], "ring": str(ring)})
        )
    mid = (segs["a0"] + segs["a1"]) / 2
    r_mid = (r_in + r_out) / 2
    # Rotate along the arc (inner rings) or the radius (outer ring), flipped so text never reads upside down
    rotation = np.degrees(mid) - 90 if TANGENTIAL[ring] else np.degrees(mid)
    rotation = (rotation + 90) % 180 - 90
    text = segs[levels[ring]]
    if ring == 1:
        text = text.str.replace(" ", "\n")  # two-line label for the multi-word teams
    # Text takes whichever of the two page tones contrasts more with the (ring-1 opaque) branch fill
    on_fill = [
        INK
        if abs(luminance(INK) - luminance(branch_colors[b])) > abs(luminance(PAGE_BG) - luminance(branch_colors[b]))
        else PAGE_BG
        for b in segs[LEVEL_1]
    ]
    ring_labels.append(
        pd.DataFrame(
            {"x": r_mid * np.cos(mid), "y": r_mid * np.sin(mid), "label": text, "angle": rotation, "ink": on_fill}
        )
    )

polygons = pd.concat(poly_rows, ignore_index=True)

plot = (
    ggplot()
    + geom_polygon(
        data=polygons, mapping=aes(x="x", y="y", group="group", fill=LEVEL_1, alpha="ring"), color=RING_SEP, size=0.4
    )
    + scale_fill_manual(values=branch_colors, limits=branches, guide=None)
    + scale_color_identity()
    + scale_alpha_manual(values=dict(zip(map(str, range(len(RING_ALPHA))), RING_ALPHA, strict=False)), guide=None)
)
for ring, labels in enumerate(ring_labels):
    plot = plot + geom_text(
        data=labels,
        mapping=aes(x="x", y="y", label="label", angle="angle", color="ink")
        if ring == 0
        else aes(x="x", y="y", label="label", angle="angle"),
        **({} if ring == 0 else {"color": INK}),
        size=LABEL_SIZE[ring],
        fontweight="bold" if ring == 0 else "normal",
        ha="center",
        va="center",
        lineheight=0.9,
    )

plot = (
    plot
    + coord_equal()
    + scale_x_continuous(limits=(-1.32, 1.32), breaks=[], expand=(0, 0))
    + scale_y_continuous(limits=(-1.32, 1.32), breaks=[], expand=(0, 0))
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

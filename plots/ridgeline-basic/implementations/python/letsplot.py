""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.2)" if THEME == "light" else "rgba(240,239,232,0.2)"

# Imprint palette (all eight positions); the ridges use the continuous marks ramp below
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint imprint_seq marks ramp as (position, hex) stops, low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
STYLE = "Music style"  # role: group
TEMPO = "Tempo (beats per minute)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("songs.csv")
rng = np.random.default_rng(42)
# style: (songs, main-peak tempo, spread, share of a second peak near 145 bpm)
style_params = {
    "Slow ballad": (170, 70, 7, 0.0),
    "Reggae": (150, 80, 8, 0.12),
    "Hip-hop": (240, 90, 9, 0.12),
    "Soul": (160, 100, 9, 0.0),
    "Pop": (280, 108, 12, 0.0),
    "Rock": (270, 118, 22, 0.0),
    "Disco": (130, 120, 6, 0.0),
    "House": (120, 124, 2.5, 0.0),
    "Techno": (140, 130, 4, 0.0),
    "Punk rock": (140, 165, 10, 0.0),
}
rows = []
for style, (songs, centre, spread, share) in style_params.items():
    second = rng.random(songs) < share
    tempo = np.where(second, rng.normal(145, 5, songs), rng.normal(centre, spread, songs))
    rows.extend({STYLE: style, TEMPO: t} for t in np.round(tempo))  # whole beats per minute
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
medians = df.groupby(STYLE)[TEMPO].median().sort_values()
styles = list(medians.index)  # ranked by median tempo, slowest first
df[STYLE] = pd.Categorical(df[STYLE], categories=styles[::-1], ordered=True)  # slowest at the top


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Ridge color keyed to each style's median: the ramp runs from the slowest to the fastest style
span = medians.max() - medians.min()
style_colors = {s: ramp_color(SEQ_MARKS, (medians[s] - medians.min()) / span if span > 0 else 0.0) for s in styles}

pad = (df[TEMPO].max() - df[TEMPO].min()) * 0.03  # a little room beside the outermost values
ridge_height = 2.7  # the tallest ridge rises this many row spacings above its baseline

plot = (
    ggplot(df, aes(x=TEMPO, y=STYLE, fill=STYLE))  # noqa: F405
    + geom_area_ridges(  # noqa: F405
        scale=ridge_height,  # tallest ridge in row spacings; neighbors overlap
        alpha=1.0,  # opaque: each ridge lies in front of the one above
        trim=True,  # each ridge ends at its outermost values
        size=1.0,  # Border thickness
        color=PAGE_BG,  # Border matches page background for clean ridge separation
        tooltips=layer_tooltips().line(f"@{{{STYLE}}}, Tempo @{{{TEMPO}}} BPM"),  # noqa: F405
    )
    + scale_fill_manual(values=style_colors)  # noqa: F405
    + scale_x_continuous(limits=[df[TEMPO].min() - pad, df[TEMPO].max() + pad])  # noqa: F405
    + scale_y_discrete(expand=[0.0, 0.3, 0.0, ridge_height])  # noqa: F405
    + labs(  # noqa: F405
        x=TEMPO, y="", title="Song Tempo by Music Style · ridgeline-basic · python · letsplot · anyplot.ai"
    )
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        plot_margin=[10, 10, 10, 10],  # 40 px at the 4x export
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        axis_text_x=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_text_y=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_line=element_line(color=INK_SOFT),  # noqa: F405
        axis_tooltip=element_blank(),  # noqa: F405
        plot_title=element_text(size=16, color=INK),  # noqa: F405
        legend_position="none",  # Y-axis labels are sufficient; fill encodes median tempo
        panel_grid_major_y=element_blank(),  # noqa: F405
        panel_grid_major_x=element_line(color=RULE, size=0.5),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save PNG (scale 4x for 3200x1800) and HTML
export_ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, f"plot-{THEME}.html", path=".")

"""anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_equal,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled cells (fields stops), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_ARC = 10  # vertices per arc edge of a wedge
RING_LABEL_SIZE = 8.0  # mm, text size of the ring labels
HOUR_LABEL_SIZE = 7.5  # mm, text size of the hour and caption labels

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
VISITS = "Visits/hr"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
hours = np.arange(24)
weekday = (
    180
    + np.exp(-0.5 * ((hours - 9) / 1.5) ** 2) * 520
    + np.exp(-0.5 * ((hours - 13) / 1.8) ** 2) * 360
    + np.exp(-0.5 * ((hours - 20) / 2.0) ** 2) * 290
)
weekend = 140 + np.exp(-0.5 * ((hours - 12) / 3.5) ** 2) * 320
base = np.vstack([weekday] * 5 + [weekend] * 2)
visits = np.maximum(0.0, base + np.random.normal(0, 20, base.shape))
df = pd.DataFrame({HOUR: np.tile(hours, len(days)), DAY: np.repeat(days, len(hours)), VISITS: visits.ravel()})

# Plot: reads only df and the constants above
ring_names = df[DAY].unique().tolist()
n_rings = len(ring_names)
n_hours = df[HOUR].nunique()
step = 2 * np.pi / n_hours
df["ring"] = df[DAY].map({name: i for i, name in enumerate(ring_names)})
df["slot"] = df[HOUR].map({h: i for i, h in enumerate(sorted(df[HOUR].unique()))})

# Clockwise layout: first hour at the top, rings outward from a small hole in the centre
poly_rows = []
for cell_id, (ring, slot, val) in enumerate(zip(df["ring"], df["slot"], df[VISITS], strict=True)):
    r_in = float(ring + 1)
    r_out = float(ring + 2)
    t0 = np.pi / 2 - slot * step
    t1 = np.pi / 2 - (slot + 1) * step
    for t in np.linspace(t0, t1, N_ARC):
        poly_rows.append({"px": r_in * np.cos(t), "py": r_in * np.sin(t), "g": cell_id, VISITS: val})
    for t in np.linspace(t1, t0, N_ARC):
        poly_rows.append({"px": r_out * np.cos(t), "py": r_out * np.sin(t), "g": cell_id, VISITS: val})
df_poly = pd.DataFrame(poly_rows)

# Ring labels centered on the first-hour spoke at each ring's radial midpoint
df_ring = pd.DataFrame({"px": 0.0, "py": np.arange(n_rings) + 1.5, "label": ring_names})

r_label = n_rings + 1.7


def hour_label(h):
    return f"{12 if h % 12 == 0 else h % 12}{'am' if h < 12 else 'pm'}"


# Cardinal hour labels at quarter turns, clockwise from the top
sorted_hours = sorted(df[HOUR].unique())
quarter_slots = [round(n_hours * k / 4) % n_hours for k in range(4)]
cardinals = []
for k, slot in enumerate(quarter_slots):
    ang = np.pi / 2 - k * np.pi / 2
    cardinals.append((r_label * np.cos(ang), r_label * np.sin(ang), hour_label(sorted_hours[slot]), ang))

# Peak caption: located by the data's maximum, outside the outermost ring
peak = df.loc[df[VISITS].idxmax()]
ang_peak = np.pi / 2 - (peak["slot"] + 0.5) * step
x_peak = (n_rings + 1.6) * np.cos(ang_peak)
y_peak = (n_rings + 1.6) * np.sin(ang_peak)
peak_text = f"Peak {peak[DAY]}\n{hour_label(peak[HOUR])}"

plot = (
    ggplot(df_poly, aes(x="px", y="py", group="g", fill=VISITS))
    + geom_polygon(color=ELEVATED_BG, size=0.15)
    + geom_text(
        data=df_ring,
        mapping=aes(x="px", y="py", label="label"),
        inherit_aes=False,
        color=INK,
        size=RING_LABEL_SIZE,
        ha="center",
        va="center",
    )
    + annotate(
        "text",
        x=cardinals[0][0],
        y=cardinals[0][1],
        label=cardinals[0][2],
        color=INK_SOFT,
        size=HOUR_LABEL_SIZE,
        ha="center",
        va="bottom",
    )
    + annotate(
        "text",
        x=cardinals[1][0],
        y=cardinals[1][1],
        label=cardinals[1][2],
        color=INK_SOFT,
        size=HOUR_LABEL_SIZE,
        ha="left",
        va="center",
    )
    + annotate(
        "text",
        x=cardinals[2][0],
        y=cardinals[2][1],
        label=cardinals[2][2],
        color=INK_SOFT,
        size=HOUR_LABEL_SIZE,
        ha="center",
        va="top",
    )
    + annotate(
        "text",
        x=cardinals[3][0],
        y=cardinals[3][1],
        label=cardinals[3][2],
        color=INK_SOFT,
        size=HOUR_LABEL_SIZE,
        ha="right",
        va="center",
    )
    + annotate(
        "text",
        x=x_peak,
        y=y_peak,
        label=peak_text,
        color=INK_SOFT,
        size=HOUR_LABEL_SIZE,
        ha="left" if x_peak > 0 else "right",
        va="top" if y_peak < 0 else "bottom",
    )
    + coord_equal()
    + scale_x_continuous(limits=(-n_rings - 3.2, n_rings + 2.6))
    + scale_y_continuous(limits=(-n_rings - 3.2, n_rings + 2.6))
    + scale_fill_gradientn(colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS], name=VISITS)
    + labs(title="Website Traffic · heatmap-polar · python · plotnine · anyplot.ai", x="", y="")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=9, ha="center"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=9),
        legend_title=element_text(color=INK, size=10),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")

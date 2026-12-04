"""anyplot.ai
bump-basic: Basic Bump Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per entity in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STROKE = 14  # one line width for every entity
DOT = 18  # one dot size for every entity
RANK_PAD = 0.45  # empty rank space above the first and below the last rank

# Columns: set these to your table's column names
ENTITY = "Team"  # role: entity
PERIOD = "Grand Prix"  # role: period
RANK = "Standing"  # role: rank

# Data: replace this block with your own table, for example df = pd.read_csv("standings.csv")
periods = ["Bahrain", "Jeddah", "Melbourne", "Imola", "Monaco", "Barcelona"]
standings = {
    "Aurora": [4, 3, 1, 1, 1, 1],
    "Vortex": [2, 2, 3, 3, 2, 2],
    "Zenith": [1, 1, 2, 2, 3, 3],
    "Meridian": [3, 4, 4, 4, 4, 4],
    "Falcon": [5, 5, 5, 5, 5, 5],
}
df = pd.DataFrame(
    {
        ENTITY: [team for team in standings for _ in periods],
        PERIOD: periods * len(standings),
        RANK: [rank for ranks in standings.values() for rank in ranks],
    }
)

# Plot
table = df.pivot_table(index=PERIOD, columns=ENTITY, values=RANK, sort=False)
top_rank = int(df[RANK].max())
low_rank = int(df[RANK].min())


def flip(rank):
    """pygal draws larger values higher, so rank 1 becomes the largest value."""
    return top_rank + low_rank - rank


title_str = "bump-basic · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=36,
    stroke_width=STROKE,
    opacity=1.0,
    opacity_hover=1.0,
    transition="200ms ease-in",
)

chart = pygal.Line(
    width=3200,
    height=1800,
    style=custom_style,
    title=title_str,
    x_title=PERIOD,
    y_title=RANK,
    show_dots=True,
    dots_size=DOT,
    show_x_guides=False,
    show_y_guides=False,
    x_label_rotation=0,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(table.columns),
    truncate_legend=-1,
    show_legend=True,
    interpolate=None,
    range=(flip(top_rank) - RANK_PAD, flip(low_rank) + RANK_PAD),
    margin_top=80,
    margin_right=160,
    margin_bottom=40,
    margin_left=80,
    value_formatter=lambda v: f"P{flip(int(v))}" if float(v).is_integer() else "",
    tooltip_border_radius=10,
    tooltip_fancy_mode=True,
    human_readable=True,
    pretty_print=True,
)

chart.x_labels = table.index.tolist()

# Dict-format y_labels put a whole-rank tick at every rank, rank 1 on top
chart.y_labels = [{"value": flip(rank), "label": f"P{rank}"} for rank in range(low_rank, top_rank + 1)]

for entity in table.columns:
    # a missing standing stays None, which pygal leaves undrawn
    values = [None if pd.isna(rank) else flip(rank) for rank in table[entity].tolist()]
    chart.add(str(entity), values, stroke_style={"width": STROKE})

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")

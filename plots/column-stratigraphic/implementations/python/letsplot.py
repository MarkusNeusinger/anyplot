""" anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""
# ruff: noqa: F405

import os
import shutil

import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Matte red is reserved for the unconformity, so the lithology fills skip it
ACCENT = "#AE3030"  # Imprint semantic anchor: erosional discontinuity
FILL_COLORS = [c for c in IMPRINT_PALETTE if c != ACCENT]

# Pattern ink overlays the saturated fills (constant in both themes)
PATTERN_INK = "#1A1A17"

# Constants
# FGDC/USGS-style textures, assigned to the lithologies in order of appearance
STIPPLE, DASHES, BRICK, TILTED, CIRCLES = "stipple", "dashes", "brick", "tilted", "circles"
PATTERNS = [STIPPLE, DASHES, BRICK, TILTED, CIRCLES]
LABEL_X = 1.06  # where the right-hand labels start
PATTERN_ROWS = 260  # pattern texture grid: units per full section depth, so texture density follows the data's scale
PEBBLE_PAD = 7.0  # conglomerate rows keep this many pattern units from each layer boundary (pebble radius + wavy line)
X_LEFT, X_RIGHT = -0.30, 1.46  # horizontal extent of the schematic page (the column spans 0 to 1)

# Columns: set these to your table's column names
TOP = "top"  # role: top
BOTTOM = "bottom"  # role: bottom
LITHOLOGY = "lithology"  # role: lithology
FORMATION = "formation"  # role: formation
AGE = "age"  # role: age
# True on the layer whose top is an erosional unconformity
UNCONFORMITY = "unconformity"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("section.csv")
df = pd.DataFrame(
    {
        TOP: [0, 15, 35, 55, 80, 110, 135, 165, 195, 230],
        BOTTOM: [15, 35, 55, 80, 110, 135, 165, 195, 230, 260],
        LITHOLOGY: [
            "Sandstone",
            "Shale",
            "Limestone",
            "Siltstone",
            "Sandstone",
            "Conglomerate",
            "Shale",
            "Limestone",
            "Siltstone",
            "Sandstone",
        ],
        FORMATION: [
            "Redstone Fm",
            "Hollow Creek Fm",
            "Marlow Fm",
            "Ashby Fm",
            "Kestrel Fm",
            "Brandon Fm",
            "Pine Fork Fm",
            "Alder Fm",
            "Tern Fm",
            "Dunmore Fm",
        ],
        AGE: [
            "Paleogene",
            "Paleogene",
            "Cretaceous",
            "Cretaceous",
            "Cretaceous",
            "Jurassic",
            "Jurassic",
            "Jurassic",
            "Triassic",
            "Triassic",
        ],
        UNCONFORMITY: [False, False, False, False, False, True, False, False, False, False],
    }
)

# Plot: reads only df and the constants above
layers = df.assign(thickness=df[BOTTOM] - df[TOP], xmin=0.0, xmax=1.0)
lithologies = list(dict.fromkeys(df[LITHOLOGY]))
lithology_colors = {lith: FILL_COLORS[i % len(FILL_COLORS)] for i, lith in enumerate(lithologies)}
lithology_pattern = {lith: PATTERNS[i % len(PATTERNS)] for i, lith in enumerate(lithologies)}

# Lithology pattern overlay data
unit = (df[BOTTOM].max() - df[TOP].min()) / PATTERN_ROWS
pattern_segments = []  # line-based patterns (dashes, bricks, tilted dashes)
pattern_dots = []  # stipple dots
pattern_circles = []  # open circles

for _, row in layers.iterrows():
    top, bottom, kind = row[TOP], row[BOTTOM], lithology_pattern[row[LITHOLOGY]]
    thickness = bottom - top
    margin = 0.03 * unit

    if kind == DASHES:
        # Horizontal dashes
        spacing = 2.5 * unit
        n_lines = max(1, int(thickness / spacing))
        for i in range(n_lines):
            y = top + (i + 0.5) * thickness / n_lines
            for x_start in [0.04, 0.20, 0.36, 0.52, 0.68, 0.84]:
                pattern_segments.append({"x": x_start, "y": y, "xend": x_start + 0.12, "yend": y})

    elif kind == BRICK:
        # Brick pattern: horizontal lines + offset vertical lines
        spacing = 3.5 * unit
        n_rows = max(1, int(thickness / spacing))
        for i in range(n_rows + 1):
            y = top + margin + i * (thickness - 2 * margin) / max(n_rows, 1)
            if top + margin <= y <= bottom - margin:
                pattern_segments.append({"x": 0.02, "y": y, "xend": 0.98, "yend": y})
        for i in range(n_rows):
            y_top = top + margin + i * (thickness - 2 * margin) / max(n_rows, 1)
            y_bot = top + margin + (i + 1) * (thickness - 2 * margin) / max(n_rows, 1)
            # Joints are 0.2 apart; every second course shifts by half a brick (0.1)
            shift = 0.1 if i % 2 == 0 else 0.0
            for k in range(1, 6):
                vx = 0.2 * k - shift
                if 0.02 < vx < 0.98:
                    pattern_segments.append({"x": vx, "y": y_top, "xend": vx, "yend": y_bot})

    elif kind == STIPPLE:
        # Stipple dots
        spacing_y = 2.8 * unit
        spacing_x = 0.08
        n_rows = max(1, int(thickness / spacing_y))
        for i in range(n_rows):
            y = top + (i + 0.5) * thickness / n_rows
            offset = 0.04 if i % 2 == 0 else 0.0
            x = 0.06 + offset
            while x < 0.96:
                pattern_dots.append({"x": x, "y": y})
                x += spacing_x

    elif kind == TILTED:
        # Short tilted dashes
        spacing_y = 3.5 * unit
        n_rows = max(1, int(thickness / spacing_y))
        for i in range(n_rows):
            y = top + (i + 0.5) * thickness / n_rows
            offset = 0.06 if i % 2 == 0 else 0.0
            for x in [0.08 + offset, 0.22 + offset, 0.36 + offset, 0.50 + offset, 0.64 + offset, 0.78 + offset]:
                if x < 0.95:
                    pattern_segments.append({"x": x, "y": y - 0.8 * unit, "xend": x + 0.06, "yend": y + 0.8 * unit})

    elif kind == CIRCLES:
        # Circles (larger dots)
        # Rows stay inside the layer, clear of its boundaries and the wavy line on top
        spacing_y = 7 * unit
        pad = PEBBLE_PAD * unit
        n_rows = max(1, int((thickness - 2 * pad) / spacing_y) + 1)
        for i in range(n_rows):
            y = top + thickness / 2 if n_rows == 1 else top + pad + i * (thickness - 2 * pad) / (n_rows - 1)
            offset = 0.07 if i % 2 == 0 else 0.0
            for x in [0.10 + offset, 0.27 + offset, 0.44 + offset, 0.61 + offset, 0.78 + offset]:
                if x < 0.93:
                    pattern_circles.append({"x": x, "y": y})

# Formation labels (right side)
form_df = pd.DataFrame({"x": LABEL_X, "y": (layers[TOP] + layers[BOTTOM]) / 2, "label": layers[FORMATION]})

# Age labels (left side) with bracket indicators, spans taken from the layers of each age
age_spans = df.groupby(AGE, sort=False).agg(age_top=(TOP, "min"), age_bottom=(BOTTOM, "max"))
age_labels = []
age_brackets = []
for age_name, span in age_spans.iterrows():
    age_top, age_bottom = span["age_top"], span["age_bottom"]
    age_labels.append({"x": -0.18, "y": (age_top + age_bottom) / 2, "label": age_name})
    age_brackets.append({"x": -0.06, "y": age_top + 1, "xend": -0.06, "yend": age_bottom - 1})
    age_brackets.append({"x": -0.06, "y": age_top + 1, "xend": -0.03, "yend": age_top + 1})
    age_brackets.append({"x": -0.06, "y": age_bottom - 1, "xend": -0.03, "yend": age_bottom - 1})
age_df = pd.DataFrame(age_labels)
bracket_df = pd.DataFrame(age_brackets)

# Unconformity: wavy line at the top of the flagged layer
unconformity_depth = layers.loc[layers[UNCONFORMITY], TOP].min()
n_waves = 20
wavy_df = pd.DataFrame(
    {
        "x": [i / n_waves for i in range(n_waves + 1)],
        "y": [unconformity_depth + 1.5 * (1 if i % 2 == 0 else -1) for i in range(n_waves + 1)],
    }
)
unconformity_label = pd.DataFrame({"x": [LABEL_X], "y": [unconformity_depth], "label": ["Unconformity"]})

# Remaining age boundaries (not the unconformity, not the surface) as dashed lines
boundary_depths = [d for d in age_spans["age_top"].iloc[1:] if d != unconformity_depth]
boundaries = pd.DataFrame({"x": -0.02, "y": boundary_depths, "xend": 1.02, "yend": boundary_depths})

# Plot assembly: layer rectangles with interactive tooltips
plot = ggplot() + geom_rect(
    aes(xmin="xmin", xmax="xmax", ymin=TOP, ymax=BOTTOM, fill=LITHOLOGY),
    data=layers,
    color=INK,
    size=1.0,
    tooltips=layer_tooltips()
    .title(f"@{FORMATION}")
    .line(f"@{LITHOLOGY}, @{AGE}")
    .line(f"Depth: @{TOP}–@{BOTTOM} m")
    .line("Thickness: @thickness m"),
)

# Pattern overlays
if pattern_segments:
    plot = plot + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=pd.DataFrame(pattern_segments),
        color=PATTERN_INK,
        size=0.6,
        alpha=0.55,
        show_legend=False,
        tooltips="none",
    )

if pattern_dots:
    plot = plot + geom_point(
        aes(x="x", y="y"),
        data=pd.DataFrame(pattern_dots),
        color=PATTERN_INK,
        size=1.8,
        alpha=0.55,
        shape=16,
        show_legend=False,
        tooltips="none",
    )

if pattern_circles:
    plot = plot + geom_point(
        aes(x="x", y="y"),
        data=pd.DataFrame(pattern_circles),
        color=PATTERN_INK,
        size=2.5,
        alpha=0.6,
        shape=1,
        show_legend=False,
        tooltips="none",
    )

# Unconformity wavy line with label (Imprint matte-red anchor)
plot = plot + geom_line(aes(x="x", y="y"), data=wavy_df, color=ACCENT, size=2.0, show_legend=False, tooltips="none")
plot = plot + geom_text(
    aes(x="x", y="y", label="label"),
    data=unconformity_label,
    color=ACCENT,
    size=6.5,
    fontface="bold",
    hjust=0,
    show_legend=False,
    tooltips="none",
)

# Age boundary dashed lines (non-unconformity)
if boundary_depths:
    plot = plot + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=boundaries,
        linetype="dashed",
        color=INK_MUTED,
        size=0.6,
        show_legend=False,
        tooltips="none",
    )

# Age brackets (left side)
plot = plot + geom_segment(
    aes(x="x", y="y", xend="xend", yend="yend"),
    data=bracket_df,
    color=INK_SOFT,
    size=0.6,
    show_legend=False,
    tooltips="none",
)

# Formation labels (right side)
plot = plot + geom_text(aes(x="x", y="y", label="label"), data=form_df, size=6, color=INK, hjust=0)

# Age labels (left side)
plot = plot + geom_text(aes(x="x", y="y", label="label"), data=age_df, size=6, color=INK_SOFT, fontface="italic")

# Theme flavor follows the active theme
flavor = flavor_high_contrast_light() if THEME == "light" else flavor_high_contrast_dark()

# Scales and theme
plot = (
    plot
    + scale_fill_manual(values=lithology_colors, name="Lithology\u00a0\u00a0\u00a0", limits=lithologies)
    + scale_y_reverse()
    + labs(
        title="column-stratigraphic · python · letsplot · anyplot.ai",
        subtitle="Synthetic Mesozoic–Cenozoic sedimentary section · Paleogene over Triassic, youngest at the top",
        y="Depth (m)",
        x="",
    )
    + scale_x_continuous(limits=[X_LEFT, X_RIGHT])
    + flavor
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK, margin=[0, 0, 10, 0]),
        plot_subtitle=element_text(size=11, color=INK_SOFT, face="italic"),
        axis_title_y=element_text(size=12, color=INK, margin=[0, 8, 0, 0]),
        axis_title_x=element_blank(),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        axis_text_x=element_blank(),
        axis_ticks_x=element_blank(),
        axis_line_y=element_line(size=0.8, color=INK_SOFT),
        legend_title=element_text(size=11, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_blank(),
        panel_grid_minor_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(color=PAGE_BG, fill=PAGE_BG),
        plot_margin=[16, 16, 16, 16],
    )
    + ggsize(800, 450)
)

# Save (PNG + interactive HTML), theme-suffixed
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images to current directory
for ext in ("png", "html"):
    src = f"lets-plot-images/plot-{THEME}.{ext}"
    if os.path.exists(src):
        shutil.move(src, f"plot-{THEME}.{ext}")
if os.path.exists("lets-plot-images") and not os.listdir("lets-plot-images"):
    os.rmdir("lets-plot-images")

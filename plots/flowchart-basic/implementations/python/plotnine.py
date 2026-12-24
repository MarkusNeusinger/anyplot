"""anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os
import textwrap

import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: one color per step type, in the order the types first appear
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ROUND_TYPES = ("start", "end")  # drawn as stadiums
DIAMOND_TYPES = ("decision",)  # drawn as diamonds; every other type is a rectangle
WRAP_CHARS = 14  # longest text line in a shape, in characters
FONT_PT = 8.5  # shape text size before the diagram is fitted to the canvas
CHAR_IN = 0.58 * FONT_PT / 72  # average character width in inches
LINE_IN = 1.3 * FONT_PT / 72  # text line height in inches
H_GAP = 0.5  # inches between neighbouring columns of shapes
V_GAP = 0.32  # inches between neighbouring rows of shapes
PANEL_IN = (5.7, 5.3)  # room for the diagram on the 6 x 6 inch canvas
HEAD_LEN = 0.11  # arrowhead length in diagram inches, the same for every direction
HEAD_HALF = 0.05  # half the arrowhead width in diagram inches


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    rgb = np.array(to_rgb(hex_color))
    linear = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(linear @ [0.2126, 0.7152, 0.0722])


def outline(is_diamond, is_round, x, y, hw, hh):
    """Corner points of a diamond, stadium or rectangle around (x, y)."""
    if is_diamond:
        return np.array([(x, y + hh), (x + hw, y), (x, y - hh), (x - hw, y)])
    if is_round:
        t = np.linspace(-np.pi / 2, np.pi / 2, 25)
        right = np.column_stack([x + hw - hh + hh * np.cos(t), y + hh * np.sin(t)])
        left = np.column_stack([x - hw + hh - hh * np.cos(t), y - hh * np.sin(t)])
        return np.vstack([right, left])
    return np.array([(x - hw, y - hh), (x + hw, y - hh), (x + hw, y + hh), (x - hw, y + hh)])


# Columns: set these to your table's column names
STEP_ID = "Step ID"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit label"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
# A commit runs through a build pipeline: one row per arrow, one row per end
df = pd.DataFrame(
    [
        ("S1", "Commit pushed", "start", "S2", None, 0, 0),
        ("S2", "Packages cached?", "decision", "S3", "yes", 1, 0),
        ("S2", "Packages cached?", "decision", "S8", "no", 1, 0),
        ("S3", "Compile the project", "process", "S4", None, 2, 0),
        ("S4", "Unit tests pass?", "decision", "S5", "yes", 3, 0),
        ("S4", "Unit tests pass?", "decision", "S9", "no", 3, 0),
        ("S5", "Deploy to staging", "process", "S6", None, 4, 0),
        ("S6", "Smoke test passes?", "decision", "S7", "yes", 5, 0),
        ("S6", "Smoke test passes?", "decision", "S10", "no", 5, 0),
        ("S7", "Ready for production", "end", None, None, 6, 0),
        ("S8", "Download the packages", "process", "S3", None, 1, -1),
        ("S9", "Fix the failing code", "process", "S3", None, 3, 1),
        ("S10", "Roll back staging", "process", "S11", None, 5, 1),
        ("S11", "Release blocked", "end", None, None, 6, 1),
    ],
    columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN],
)

# Plot: reads only df and the constants above
steps = df.drop_duplicates(STEP_ID).reset_index(drop=True)
steps["is_diamond"] = steps[STEP_TYPE].isin(DIAMOND_TYPES)
steps["is_round"] = steps[STEP_TYPE].isin(ROUND_TYPES)
steps["text"] = [textwrap.fill(str(label), WRAP_CHARS) for label in steps[LABEL]]
steps["chars"] = [max(len(line) for line in text.split("\n")) for text in steps["text"]]
steps["lines"] = steps["text"].str.count("\n") + 1

# One size per step type, large enough for the longest text of that type
sizes = steps.groupby(STEP_TYPE, sort=False).agg(
    is_diamond=("is_diamond", "first"), is_round=("is_round", "first"), chars=("chars", "max"), lines=("lines", "max")
)
text_hw = sizes["chars"] * CHAR_IN / 2 + 0.03
text_hh = sizes["lines"] * LINE_IN / 2 + 0.03
sizes["hh"] = np.where(sizes["is_diamond"], 1.8 * text_hh, text_hh + 0.06)
sizes["hw"] = np.select(
    [sizes["is_diamond"], sizes["is_round"]], [2.4 * text_hw, text_hw + sizes["hh"]], text_hw + 0.09
)
steps = steps.join(sizes[["hw", "hh"]], on=STEP_TYPE)

# Grid: rows evenly spaced, each column as wide as its widest shape; a missing place goes below the rest
grid_row = pd.to_numeric(steps[ROW], errors="coerce")
grid_row = grid_row.fillna(grid_row.max() + 1 + pd.Series(steps.index, dtype=float)).fillna(0)
grid_col = pd.to_numeric(steps[COLUMN], errors="coerce").fillna(0)
col_rank = (grid_col.rank(method="dense") - 1).astype(int)
col_hw = steps.groupby(col_rank)["hw"].max().sort_index().to_numpy()
col_x = np.concatenate([[0.0], np.cumsum(col_hw[:-1] + col_hw[1:] + H_GAP)])
row_gap = 2 * steps["hh"].max() + V_GAP
steps["x"] = col_x[col_rank]
steps["y"] = -(grid_row.rank(method="dense") - 1) * row_gap

type_order = steps[STEP_TYPE].unique().tolist()
# Step types past the eighth share the muted "other" anchor instead of recycling a palette hue
fills = {t: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_MUTED for i, t in enumerate(type_order)}
steps["ink"] = [
    DARK_INK
    if (luminance(fills[t]) + 0.05) / (luminance(DARK_INK) + 0.05)
    >= (luminance(LIGHT_INK) + 0.05) / (luminance(fills[t]) + 0.05)
    else LIGHT_INK
    for t in steps[STEP_TYPE]
]

shapes = pd.concat(
    [
        pd.DataFrame(outline(s.is_diamond, s.is_round, s.x, s.y, s.hw, s.hh), columns=["x", "y"]).assign(
            step=s[STEP_ID], fill=s[STEP_TYPE]
        )
        for _, s in steps.iterrows()
    ]
)


def route(a, b):
    """Horizontal and vertical pieces from the border of shape a to the border of shape b."""
    dx = np.sign(round(b.x - a.x, 6))
    dy = np.sign(round(b.y - a.y, 6))
    if dx == 0 and dy < 0:
        return [(a.x, a.y - a.hh), (b.x, b.y + b.hh)]
    if dx == 0:
        track = a.x + max(a.hw, b.hw) + H_GAP / 2
        return [(a.x + a.hw, a.y), (track, a.y), (track, b.y), (b.x + b.hw, b.y)]
    if dy == 0:
        return [(a.x + dx * a.hw, a.y), (b.x - dx * b.hw, b.y)]
    if a.is_diamond:
        return [(a.x + dx * a.hw, a.y), (b.x, a.y), (b.x, b.y - dy * b.hh)]
    return [(a.x, a.y + dy * a.hh), (a.x, b.y), (b.x - dx * b.hw, b.y)]


# Arrows: one per row that names a step it leads to; exit answers sit beside the corner they leave
by_id = steps.set_index(STEP_ID)
paths, exits = [], []
for edge, row in enumerate(df.itertuples(index=False)):
    source, target, answer = row[0], row[3], row[4]
    if pd.isna(source) or pd.isna(target) or target not in by_id.index or target == source:
        continue
    points = route(by_id.loc[source], by_id.loc[target])
    paths.append(pd.DataFrame(points, columns=["x", "y"]).assign(edge=edge))
    if pd.notna(answer) and str(answer).strip():
        (x0, y0), (x1, y1) = points[0], points[1]
        if x0 == x1:
            exits.append((x0 + 0.06, y0 - 0.05, str(answer), "left", "top"))
        else:
            side = np.sign(x1 - x0)
            exits.append((x0 + side * 0.07, y0 + 0.05, str(answer), "left" if side > 0 else "right", "bottom"))
paths = pd.concat(paths) if paths else pd.DataFrame({"x": [], "y": [], "edge": []})


def arrowhead(tip, back):
    """Solid triangle with its tip at `tip`, pointing away from `back`, and the shaft end at its base."""
    direction = np.array(tip) - np.array(back)
    unit = direction / np.hypot(*direction)
    base = np.array(tip) - HEAD_LEN * unit
    side = np.array([-unit[1], unit[0]]) * HEAD_HALF
    return np.array([tip, base + side, base - side]), base


# Every arrowhead is the same triangle; the shaft stops at its base so the tip sits on the shape border
heads, shafts = [], []
for edge, line in paths.groupby("edge", sort=False):
    points = line[["x", "y"]].to_numpy()
    triangle, base = arrowhead(points[-1], points[-2])
    heads.append(pd.DataFrame(triangle, columns=["x", "y"]).assign(edge=edge))
    shafts.append(pd.DataFrame(np.vstack([points[:-1], base]), columns=["x", "y"]).assign(edge=edge))
heads = pd.concat(heads)
shafts = pd.concat(shafts)
exits = pd.DataFrame(exits, columns=["x", "y", "answer", "ha", "va"])

# Fit the diagram to the canvas: text grows or shrinks with it, so every text stays inside its shape
extent = pd.concat([shapes[["x", "y"]], paths[["x", "y"]]])
x_lim = (extent["x"].min() - 0.15, extent["x"].max() + 0.15)
y_lim = (extent["y"].min() - 0.12, extent["y"].max() + 0.12)
scale = min(PANEL_IN[0] / (x_lim[1] - x_lim[0]), PANEL_IN[1] / (y_lim[1] - y_lim[0]), 1.3)

plot = (
    ggplot()
    + geom_polygon(shapes, aes("x", "y", group="step", fill="fill"), color=INK_SOFT, size=0.35)
    + geom_path(shafts, aes("x", "y", group="edge"), color=INK_SOFT, size=0.6, lineend="butt")
    + geom_polygon(heads, aes("x", "y", group="edge"), fill=INK_SOFT, color=INK_SOFT, size=0.2)
    + geom_text(steps, aes("x", "y", label="text", color="ink"), size=FONT_PT * scale, lineheight=1.15)
    + geom_text(
        exits,
        aes("x", "y", label="answer", ha="ha", va="va"),
        color=INK,
        size=FONT_PT * 0.95 * scale,
        fontweight="bold",
    )
    + scale_fill_manual(values=fills, guide=None)
    + scale_color_identity()
    + scale_x_continuous(limits=x_lim, expand=(0, 0))
    + scale_y_continuous(limits=y_lim, expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title="flowchart-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.03,
        plot_title=element_text(
            size=12, color=INK, weight="bold", ha="center", margin={"t": 6, "b": 10, "units": "pt"}
        ),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)

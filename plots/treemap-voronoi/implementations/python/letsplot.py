""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_polygon,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_identity,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LABEL_DARK = "#1A1A17"  # ink for labels on light fills, in both themes
LABEL_LIGHT = "#F0EFE8"  # ink for labels on dark fills, in both themes

# Imprint palette: all eight positions, one hue family per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CIRCLE_SIDES = 180  # the bounding circle, drawn as a many-sided polygon
TOLERANCE = 0.005  # summed absolute area error per level, as a share of the divided area
MAX_ITER = 600
LABEL_PX = 10  # label text height in plot pixels (geom_text size 5 ≈ 10 px)
RADIUS = 100  # bounding circle radius in data units
UNITS_PER_PX = 2 * RADIUS / 460  # the circle spans about 460 px of the 600 px canvas
SHADE_STEPS = (0.0, 0.32, -0.26, 0.55, -0.42, 0.72)  # >0 mixes toward white, <0 toward black


def polygon_area_centroid(poly):
    """Signed area and centroid of a polygon given as an n×2 array."""
    if len(poly) < 3:
        return 0.0, None
    x, y = poly[:, 0], poly[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cross = x * yn - xn * y
    area = cross.sum() / 2
    if abs(area) < 1e-12:
        return 0.0, None
    return area, np.array([((x + xn) * cross).sum(), ((y + yn) * cross).sum()]) / (6 * area)


def clip_half_plane(poly, normal, offset):
    """The part of a convex polygon where normal · p <= offset."""
    dist = poly @ normal - offset
    kept = []
    for k in range(len(poly)):
        p, q, dp, dq = poly[k], poly[(k + 1) % len(poly)], dist[k], dist[(k + 1) % len(poly)]
        if dp <= 0:
            kept.append(p)
        if dp * dq < 0:
            kept.append(p + (q - p) * dp / (dp - dq))
    return np.array(kept).reshape(-1, 2)


def power_cells(region, seeds, weights):
    """Power-diagram cells of the weighted seeds, each cut from the region with one half-plane per other seed."""
    cells = []
    for i, s in enumerate(seeds):
        cell = region
        for j, t in enumerate(seeds):
            if j != i and len(cell):
                cell = clip_half_plane(cell, 2 * (t - s), t @ t - s @ s - weights[j] + weights[i])
        cells.append(cell)
    return cells


def voronoi_treemap(region, values, rng):
    """Cells of a convex region with areas proportional to values: Lloyd steps on the seeds, area-driven weights."""
    total, _ = polygon_area_centroid(region)
    targets = np.asarray(values, dtype=float) / np.sum(values) * total
    if len(targets) == 1:
        return [region]
    lo, hi = region.min(axis=0), region.max(axis=0)
    seeds = []
    while len(seeds) < len(targets):
        p = rng.uniform(lo, hi)
        edges = np.roll(region, -1, axis=0) - region
        if np.all(edges[:, 0] * (p[1] - region[:, 1]) - edges[:, 1] * (p[0] - region[:, 0]) >= 0):
            seeds.append(p)
    seeds = np.array(seeds)
    weights = np.zeros(len(targets))
    best_cells, best_error = None, np.inf
    for step in range(MAX_ITER):
        cells = power_cells(region, seeds, weights)
        stats = [polygon_area_centroid(c) for c in cells]
        areas = np.array([a for a, _ in stats])
        error = np.abs(areas - targets).sum() / total
        if error < best_error:
            best_cells, best_error = cells, error
        if error <= TOLERANCE:
            break
        if step < MAX_ITER // 2:
            seeds = np.array([c if c is not None else s for (_, c), s in zip(stats, seeds, strict=True)])
        weights = weights + 0.6 * (targets - areas)
        # Keep every seed inside its own cell: w_i - w_j stays below the squared seed distance
        gaps = np.linalg.norm(seeds[:, None] - seeds[None], axis=2) ** 2 + np.diag(np.full(len(seeds), np.inf))
        weights = np.minimum(weights, (weights[None] + 0.95 * gaps).min(axis=1))
    return best_cells


def chord_width(cell, y):
    """Horizontal width of a convex cell at height y."""
    band = clip_half_plane(clip_half_plane(cell, np.array([0.0, 1.0]), y + 1e-6), np.array([0.0, -1.0]), -y + 1e-6)
    return np.ptp(band[:, 0]) if len(band) else 0.0


def mix(hex_color, amount):
    """Shade of a hue: amount > 0 mixes toward white, amount < 0 toward black."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], dtype=float)
    rgb = rgb + (255 - rgb) * amount if amount > 0 else rgb * (1 + amount)
    return "#" + "".join(f"{round(v):02X}" for v in rgb)


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    c = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)]) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
FACULTY = "Faculty"  # role: group
PROGRAM = "Research programme"  # role: item
FUNDING = "Research funding (million EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("research_funding.csv")
budget = {
    "Life Sciences": {
        "Genomics": 29,
        "Structural Biology": 18,
        "Microbiology": 14,
        "Ecology": 13,
        "Plant Sciences": 10,
    },
    "Medicine": {
        "Oncology": 48,
        "Neuroscience": 36,
        "Cardiology": 22,
        "Infectious Diseases": 19,
        "Public Health": 14,
        "Clinical Trials": 11,
    },
    "Engineering": {"Robotics": 31, "Energy Systems": 27, "Materials": 24, "Electronics": 18, "Civil Eng.": 15},
    "Physical Sciences": {
        "Particle Physics": 26,
        "Chemistry": 23,
        "Quantum Optics": 21,
        "Astronomy": 17,
        "Climate": 12,
    },
    "Social Sciences": {"Economics": 12, "Psychology": 11, "Education": 9, "Politics": 6},
    "Humanities": {"Linguistics": 6, "History": 5, "Philosophy": 3},
}
df = pd.DataFrame(
    [(faculty, program, amount) for faculty, items in budget.items() for program, amount in items.items()],
    columns=[FACULTY, PROGRAM, FUNDING],
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[FACULTY, PROGRAM, FUNDING])
data = data[data[FUNDING] > 0]
rng = np.random.default_rng(42)
angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)]) * RADIUS

faculties = list(dict.fromkeys(data[FACULTY]))
faculty_totals = data.groupby(FACULTY, sort=False)[FUNDING].sum().reindex(faculties)
regions = dict(zip(faculties, voronoi_treemap(circle, faculty_totals.to_numpy(dtype=float), rng), strict=True))
grand_total = data[FUNDING].sum()

cell_rows, border_rows, label_rows = [], [], []
for g, faculty in enumerate(faculties):
    members = data[data[FACULTY] == faculty].sort_values(FUNDING, ascending=False)
    base = IMPRINT_PALETTE[g]
    border_rows += [(faculty, x, y) for x, y in np.vstack([regions[faculty], regions[faculty][:1]])]
    cells = voronoi_treemap(regions[faculty], members[FUNDING].to_numpy(dtype=float), rng)
    for k, ((_, row), cell) in enumerate(zip(members.iterrows(), cells, strict=True)):
        fill = mix(base, SHADE_STEPS[k % len(SHADE_STEPS)])
        share = 100 * row[FUNDING] / grand_total
        key = f"{faculty} / {row[PROGRAM]}"
        cell_rows += [(key, faculty, row[PROGRAM], row[FUNDING], share, fill, x, y) for x, y in cell]
        # Label a cell only where its name and share fit across the cell at its centroid
        _, centre = polygon_area_centroid(cell)
        if centre is None:
            continue
        words = str(row[PROGRAM]).split(" ")
        lines = [" ".join(words[: (len(words) + 1) // 2]), " ".join(words[(len(words) + 1) // 2 :])]
        text = "\n".join([line for line in lines if line] + [f"{share:.1f}%"])
        text_width = max(len(line) for line in text.split("\n")) * LABEL_PX * 0.56 * UNITS_PER_PX
        text_height = (text.count("\n") + 1) * LABEL_PX * 1.2 * UNITS_PER_PX
        fits = min(chord_width(cell, centre[1] + s * text_height / 2) for s in (-1, 0, 1)) > 1.1 * text_width
        if fits:
            ink = LABEL_DARK if luminance(fill) > 0.2 else LABEL_LIGHT
            label_rows.append((centre[0], centre[1], text, ink))

cells_df = pd.DataFrame(cell_rows, columns=["cell", FACULTY, PROGRAM, FUNDING, "share", "fill", "x", "y"])
borders_df = pd.DataFrame(border_rows, columns=[FACULTY, "x", "y"])
labels_df = pd.DataFrame(label_rows, columns=["x", "y", "text", "ink"])
outline_df = pd.DataFrame(np.vstack([circle, circle[:1]]), columns=["x", "y"])

title = "Research Funding by Faculty · treemap-voronoi · python · letsplot · anyplot.ai"
title_size = max(10, round(14 * 67 / len(title))) if len(title) > 67 else 14

plot = (
    ggplot()
    + geom_polygon(
        aes(x="x", y="y", group="cell", fill="fill"),
        data=cells_df,
        color=PAGE_BG,
        size=0.6,
        tooltips=layer_tooltips()
        .title(f"@{{{PROGRAM}}}")
        .line(f"{FACULTY}|@{{{FACULTY}}}")
        .line(f"{FUNDING}|@{{{FUNDING}}}")
        .format("share", ".1f")
        .line("Share of total|@share %"),
    )
    + geom_path(aes(x="x", y="y", group=FACULTY), data=borders_df, color=PAGE_BG, size=2.6, tooltips="none")
    + geom_path(aes(x="x", y="y"), data=outline_df, color=INK_SOFT, size=0.5, tooltips="none")
    + geom_text(
        aes(x="x", y="y", label="text", color="ink"),
        data=labels_df,
        size=LABEL_PX / 2,
        lineheight=1.05,
        show_legend=False,
    )
    + scale_fill_identity(guide="legend", name=FACULTY, breaks=IMPRINT_PALETTE[: len(faculties)], labels=faculties)
    + scale_color_identity()
    + coord_fixed(ratio=1)
    + labs(title=title, x="", y="")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis=element_blank(),
        plot_title=element_text(color=INK, size=title_size, hjust=0.5),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
    )
)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")

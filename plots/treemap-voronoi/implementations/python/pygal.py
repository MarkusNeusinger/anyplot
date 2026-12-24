""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"  # label ink on light fills, in both themes
LIGHT_INK = "#F0EFE8"  # label ink on dark fills, in both themes

# Imprint palette: one hue per group, items take shades of it
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEED = 7  # fixed seed so the layout is reproducible
CIRCLE_SIDES = 240  # the bounding circle as a many-sided polygon
LABEL_FONT = 36  # item name inside a cell, and the share below it at the same size
LINE_STEP = 46  # pygal's step between the name line and the share line: the gap between the two
LEGEND_FONT = 44
LEGEND_COLUMNS = 4  # departments per legend row below the circle
MARGIN = 30


def clip(poly, normal, offset):
    """Keep the part of a convex polygon where point @ normal <= offset."""
    kept = []
    for p, q in zip(poly, np.roll(poly, -1, axis=0), strict=True):
        fp, fq = p @ normal - offset, q @ normal - offset
        if fp <= 0:
            kept.append(p)
        if fp * fq < 0:
            kept.append(p + (q - p) * fp / (fp - fq))
    return np.array(kept).reshape(-1, 2)


def area_centroid(poly):
    """Area and centroid of a polygon (shoelace formula)."""
    if len(poly) < 3:
        return 0.0, poly.mean(axis=0)
    x, y = poly[:, 0], poly[:, 1]
    xn, yn = np.roll(x, -1), np.roll(y, -1)
    cross = x * yn - xn * y
    area = cross.sum() / 2
    return abs(area), np.array([((x + xn) * cross).sum(), ((y + yn) * cross).sum()]) / (6 * area)


def voronoi_layout(region, values, rng, iterations=400, tolerance=0.002):
    """Weighted Voronoi (power) cells inside a convex region, areas matched to values by Lloyd-style relaxation."""
    total = area_centroid(region)[0]
    targets = total * values / values.sum()
    lo, hi = region.min(axis=0), region.max(axis=0)
    edges = np.roll(region, -1, axis=0) - region
    sites = []
    while len(sites) < len(targets):
        p = rng.uniform(lo, hi)
        if np.all(edges[:, 0] * (p[1] - region[:, 1]) - edges[:, 1] * (p[0] - region[:, 0]) >= 0):
            sites.append(p)
    sites, weights, best = np.array(sites), np.full(len(targets), 1e-6 * total), None
    for _ in range(iterations):
        cells = []
        for i, s in enumerate(sites):
            poly = region
            for j, t in enumerate(sites):
                if i != j and len(poly):
                    poly = clip(poly, 2 * (t - s), t @ t - s @ s - weights[j] + weights[i])
            cells.append(poly)
        stats = [area_centroid(c) if len(c) else (0.0, s) for c, s in zip(cells, sites, strict=True)]
        areas = np.array([a for a, _ in stats])
        error = np.abs(areas - targets).sum() / total
        if best is None or error < best[0]:
            best = (error, cells)
        if error < tolerance:
            break
        sites = np.array([c if a > 0 else s for (a, c), s in zip(stats, sites, strict=True)])
        radius = np.sqrt(weights * targets / np.maximum(areas, 1e-9 * total))
        gaps = np.linalg.norm(sites[:, None] - sites[None], axis=2) + np.diag(np.full(len(sites), np.inf))
        weights = np.minimum(np.maximum(radius, 1e-4 * np.sqrt(total)) ** 2, gaps.min(axis=1) ** 2)
    return best


def shade(hex_color, t):
    """Blend a hex color toward black (t < 0) or white (t > 0)."""
    rgb = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)], float)
    rgb = rgb + (255 - rgb) * t if t > 0 else rgb * (1 + t)
    return "#" + "".join(f"{round(c):02X}" for c in rgb)


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    c = np.array([int(hex_color[k : k + 2], 16) for k in (1, 3, 5)]) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ [0.2126, 0.7152, 0.0722]


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: group
PROGRAM = "Program"  # role: item
BUDGET = "Budget (million EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("city_budget.csv")
budget = {
    "Public Safety": {"Police": 168, "Fire & rescue": 112, "Ambulance": 64, "Traffic wardens": 22},
    "Transport": {"Bus & tram": 186, "Roads": 94, "Cycle paths": 31, "Parking": 14},
    "Education": {"Primary schools": 152, "Secondary": 128, "Nurseries": 76, "Adult classes": 18},
    "Health & Social": {"Elder care": 118, "Social aid": 87, "Housing aid": 66, "Public health": 41},
    "Parks & Culture": {"Parks": 58, "Libraries": 34, "Sports halls": 29, "Museums": 23},
    "Utilities": {"Water": 72, "Waste": 63, "Sewers": 48, "Street lights": 17},
    "Administration": {"Citizen desks": 36, "IT services": 31, "Finance": 19},
}
df = pd.DataFrame(
    [(dept, prog, amount) for dept, programs in budget.items() for prog, amount in programs.items()],
    columns=[DEPARTMENT, PROGRAM, BUDGET],
)

# Plot: two-level layout, departments in the circle first, then programs in each department
cells_df = df[df[BUDGET] > 0]
grand_total = cells_df[BUDGET].sum()
departments = cells_df.groupby(DEPARTMENT, sort=False)[BUDGET].sum()
rng = np.random.default_rng(SEED)
angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.c_[np.cos(angles), np.sin(angles)]
_, department_cells = voronoi_layout(circle, departments.to_numpy(float), rng)

cells = []  # one entry per program: department index, name, share, polygon, fill color
for g, (dept, region) in enumerate(zip(departments.index, department_cells, strict=True)):
    programs = cells_df[cells_df[DEPARTMENT] == dept].sort_values(BUDGET, ascending=False)
    _, program_cells = voronoi_layout(region, programs[BUDGET].to_numpy(float), rng)
    steps = np.linspace(0, 0.55, len(programs))  # the largest program keeps the hue, smaller ones lighten
    for (name, amount), poly, t in zip(
        programs[[PROGRAM, BUDGET]].itertuples(index=False), program_cells, steps, strict=True
    ):
        cells.append((g, name, amount / grand_total, poly, shade(IMPRINT_PALETTE[g], t)))

title = "City Services Budget · treemap-voronoi · python · pygal · anyplot.ai"
series_colors = [color for *_, color in cells] + [PAGE_BG, PAGE_BG, INK_MUTED, DARK_INK, LIGHT_INK]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    value_colors=[None] * (len(series_colors) - 2) + [DARK_INK, LIGHT_INK],
    title_font_size=round(66 * min(1, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=LEGEND_FONT,
    value_font_size=LINE_STEP,
    value_label_font_size=LABEL_FONT,
    opacity="1",
    opacity_hover="0.85",
    stroke_width=0,  # cells are fills only; the border series get their widths from the CSS below
)
border_series = len(cells)  # index of the first border series, added after the cells
border_css = " ".join(
    f".serie-{border_series + k} .line {{ stroke-width: {w}px !important; }}" for k, w in enumerate((5, 18, 3))
)
chart = pygal.XY(
    width=2400,
    height=2400,
    title=title,
    style=custom_style,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    legend_box_size=40,
    legend_at_bottom=True,  # a full-width plot box lets the circle fill the square canvas
    legend_at_bottom_columns=LEGEND_COLUMNS,
    truncate_legend=-1,
    print_labels=True,
    print_values=True,
    margin=MARGIN,
    css=[
        "file://style.css",
        "file://graph.css",
        # centred labels, shares at the size of the names, and a legend that is a plain key: a click on a
        # department would hide only the one cell that carries its entry
        f"inline:.text-overlay text {{ text-anchor: middle; }} "
        f".text-overlay text.value {{ font-size: {LABEL_FONT}px !important; }} "
        f".legends .legend {{ pointer-events: none; }} {border_css}",
    ],
)

# Program cells: one filled polygon each; the largest program, in the department's own hue, names it in the legend
for i, (g, _, _, poly, _) in enumerate(cells):
    ring = [tuple(p) for p in np.vstack([poly, poly[:1]])]
    first_of_group = i == 0 or cells[i - 1][0] != g
    chart.add(departments.index[g] if first_of_group else None, ring, fill=True, show_dots=False)

# Borders: thin between programs, thick between departments, drawn in the page color
program_rings, department_rings = [], []
for _, _, _, poly, _ in cells:
    program_rings += [tuple(p) for p in np.vstack([poly, poly[:1]])] + [(None, None)]
for region in department_cells:
    department_rings += [tuple(p) for p in np.vstack([region, region[:1]])] + [(None, None)]
chart.add(None, program_rings, show_dots=False, allow_interruptions=True, stroke_style={"width": 5})
chart.add(None, department_rings, show_dots=False, allow_interruptions=True, stroke_style={"width": 18})
chart.add(None, [tuple(p) for p in np.vstack([circle, circle[:1]])], show_dots=False, stroke_style={"width": 3})

# The two label series (dark and light ink) join now with a placeholder point and get their labels below, once the
# scale is known; the box measured here must be the box that is drawn
for _ in range(2):
    chart.add(None, [(0, 0)], stroke=False, dots_size=0)

# pygal reserves a bottom legend row per LEGEND_COLUMNS series, the untitled border and label series included;
# hand the rows only the departments need back to the plot box
reserved_rows = len(chart.raw_series) // LEGEND_COLUMNS
legend_rows = -(-len(departments) // LEGEND_COLUMNS)
chart.margin_bottom = MARGIN - 1.5 * LEGEND_FONT * (reserved_rows - legend_rows)

# Keep the circle round: measure the plot box pygal leaves, then give both axes the same pixels per unit
plot_rect = chart.render(is_unicode=True).split('class="plot"><rect', 1)[1].split("/>", 1)[0]
box_w, box_h = (float(plot_rect.split(f'{key}="')[1].split('"')[0]) for key in ("width", "height"))
scale = min(box_w, box_h) / 2.04
chart.xrange = (-box_w / (2 * scale), box_w / (2 * scale))
chart.range = (-box_h / (2 * scale), box_h / (2 * scale))

# Labels in the larger cells: name and share, near the centroid where both text rows fit inside the cell
labels = {DARK_INK: [], LIGHT_INK: []}
em = LINE_STEP / scale  # one text line in data units
for _, program, share, poly, color in cells:
    name = str(program)
    _, (cx, cy) = area_centroid(poly)
    half_text = (0.602 * LABEL_FONT * len(name) / 2 + 10) / scale  # monospace glyph width, plus a little air
    for y in cy + em * np.array([0, 1, -1, 2, -2]):
        spans = []
        for row in (y + 0.85 * em, y - 0.95 * em):  # top of the name and bottom of the share
            chord = clip(clip(poly, np.array([0.0, 1.0]), row + 1e-9), np.array([0.0, -1.0]), -row + 1e-9)
            spans.append((chord[:, 0].min(), chord[:, 0].max()) if len(chord) else (0.0, 0.0))
        left, right = max(s[0] for s in spans), min(s[1] for s in spans)
        if right - left > 2 * half_text:
            x = min(max(cx, left + half_text), right - half_text)
            ink = LIGHT_INK if luminance(color) < 0.2 else DARK_INK
            point = (x - em, y + 0.93 * em)  # pygal prints the text one line right of and below its point
            labels[ink].append({"value": point, "label": name, "formatter": lambda _, s=share: f"{s:.1%}"})
            break
for k, ink in enumerate((DARK_INK, LIGHT_INK), start=-2):
    chart.raw_series[k] = (labels[ink], chart.raw_series[k][1])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())

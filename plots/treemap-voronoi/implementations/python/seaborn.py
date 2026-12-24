""" anyplot.ai
treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn.objects as so
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: one hue per group, its items take shades of that hue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CIRCLE_SIDES = 256  # the bounding circle, drawn as a many-sided polygon
ITERATIONS = 400  # power-diagram relaxation steps per level
SEED = 42  # fixed seed for the initial site positions, so the layout is reproducible


def polygon_area(poly):
    x, y = poly[:, 0], poly[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def polygon_centroid(poly):
    x, y = poly[:, 0], poly[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    signed = cross.sum() / 2
    return np.array([((x + np.roll(x, -1)) * cross).sum(), ((y + np.roll(y, -1)) * cross).sum()]) / (6 * signed)


def clip_halfplane(poly, normal, offset):
    """Keep the part of a convex polygon where normal · p <= offset (one Sutherland-Hodgman pass)."""
    if len(poly) < 3:
        return poly
    d = poly @ normal - offset
    if np.all(d <= 0):  # the line misses the polygon
        return poly
    nxt = np.roll(poly, -1, axis=0)
    dn = np.roll(d, -1)
    inside, cross = d <= 0, (d <= 0) != (dn <= 0)
    t = np.where(cross, d / np.where(cross, d - dn, 1), 0)[:, None]
    candidates = np.stack([poly, poly + t * (nxt - poly)], axis=1)
    return candidates[np.stack([inside, cross], axis=1)]


def power_cells(region, sites, weights):
    """Power-diagram cell of every site inside a convex region, one half-plane cut per other site."""
    cells = []
    for i, (site, weight) in enumerate(zip(sites, weights, strict=True)):
        cell = region
        # Nearest sites cut first, so the far ones mostly miss the already small cell
        order = np.argsort(((sites - site) ** 2).sum(axis=1))
        for j in order[order != i]:
            offset = (sites[j] @ sites[j] - site @ site - weights[j] + weight) / 2
            cell = clip_halfplane(cell, sites[j] - site, offset)
        cells.append(cell)
    return cells


def voronoi_treemap(region, values, seed):
    """Weighted Voronoi cells of a convex region with areas proportional to values (Lloyd-style relaxation)."""
    rng = np.random.default_rng(seed)
    targets = np.asarray(values, dtype=float) / np.sum(values) * polygon_area(region)
    if len(targets) == 1:
        return [region]
    low, high = region.min(axis=0), region.max(axis=0)
    sites = []
    while len(sites) < len(targets):
        point = rng.uniform(low, high)
        edge, to_point = np.roll(region, -1, axis=0) - region, point - region
        if np.all(edge[:, 0] * to_point[:, 1] - edge[:, 1] * to_point[:, 0] >= 0):
            sites.append(point)
    sites = np.array(sites)
    weights = np.full(len(targets), 1e-4)
    best, best_error = None, np.inf
    for _ in range(ITERATIONS):
        cells = power_cells(region, sites, weights)
        areas = np.array([polygon_area(c) if len(c) > 2 else 1e-12 for c in cells])
        error = np.abs(areas - targets).sum() / targets.sum()
        if error < best_error:
            best, best_error = cells, error
        sites = np.array([polygon_centroid(c) if len(c) > 2 else s for c, s in zip(cells, sites, strict=True)])
        weights = np.maximum(weights * (targets / areas) ** 0.8, 1e-9)
        dist2 = ((sites[:, None, :] - sites[None, :, :]) ** 2).sum(axis=2)
        np.fill_diagonal(dist2, np.inf)
        weights = np.minimum(weights, (dist2 + weights[None, :]).min(axis=1) * 0.999)
    return best


def band_rows(poly):
    """A convex polygon as lower and upper bounds over its vertex x positions, the form so.Band fills."""
    p, q = poly, np.roll(poly, -1, axis=0)
    xs = np.unique(poly[:, 0])
    span = (np.minimum(p[:, 0], q[:, 0])[None] <= xs[:, None]) & (xs[:, None] <= np.maximum(p[:, 0], q[:, 0])[None])
    dx = np.where(q[:, 0] == p[:, 0], 1.0, q[:, 0] - p[:, 0])
    ys = p[:, 1][None] + (xs[:, None] - p[:, 0][None]) * ((q[:, 1] - p[:, 1]) / dx)[None]
    vertical = (q[:, 0] == p[:, 0])[None] & span
    ys_low = np.where(vertical, np.minimum(p[:, 1], q[:, 1])[None], ys)
    ys_high = np.where(vertical, np.maximum(p[:, 1], q[:, 1])[None], ys)
    return xs, np.where(span, ys_low, np.inf).min(axis=1), np.where(span, ys_high, -np.inf).max(axis=1)


def shade(hex_color, t):
    """Shade of one hue: t < 0 mixes toward the dark ink, t > 0 toward white."""
    rgb = np.array(to_rgb(hex_color))
    target = np.ones(3) if t > 0 else np.array(to_rgb(DARK_INK))
    return to_hex(rgb + abs(t) * (target - rgb))


def label_ink(hex_color):
    rgb = np.array(to_rgb(hex_color))
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return DARK_INK if linear @ [0.2126, 0.7152, 0.0722] > 0.2 else LIGHT_INK


def hyphen_breaks(word):
    """Ways to split a word over two lines: at its own hyphens, else between two consonants after a vowel."""
    if "-" in word:
        return [word[: i + 1] + "\n" + word[i + 1 :] for i, char in enumerate(word) if char == "-"]
    vowels = set("aeiouyAEIOUY")
    # Syllable-like cuts: between two consonants after a vowel (seis-mology), else after an x between vowels (galax-ies)
    cuts = [
        i
        for i in range(3, len(word) - 2)
        if word[i - 2] in vowels
        and word[i - 1] not in vowels
        and word[i] not in vowels
        and word[i].isalpha()
        or word[i - 2] in vowels
        and word[i - 1] == "x"
        and word[i] in vowels
    ]
    if len(word) < 8:
        return []
    breaks = [word[:i] + "-\n" + word[i:] for i in sorted(cuts, key=lambda i: abs(i - len(word) / 2))]
    # A long tail may break once more, three short lines for a narrow cell
    for i in cuts:
        breaks += [word[:i] + "-\n" + tail for tail in hyphen_breaks(word[i:])]
    return breaks


def wrap_options(name):
    """Line breaks to try for a cell name: one line, two lines at each space, a word per line, hyphenated long words."""
    words = name.split(" ")
    options = [name] + [" ".join(words[:k]) + "\n" + " ".join(words[k:]) for k in range(1, len(words))]
    options.append("\n".join(words))
    for i, word in enumerate(words):
        options += ["\n".join([*words[:i], broken, *words[i + 1 :]]) for broken in hyphen_breaks(word)]
    return list(dict.fromkeys(options))


def box_fits(poly, cx, cy, half_w, half_h):
    """True when the axis-aligned box around (cx, cy) lies inside the convex polygon."""
    box = poly
    for normal, offset in (
        ([1, 0], cx + half_w),
        ([-1, 0], half_w - cx),
        ([0, 1], cy + half_h),
        ([0, -1], half_h - cy),
    ):
        box = clip_halfplane(box, np.array(normal, dtype=float), offset)
    return len(box) > 2 and polygon_area(box) >= 0.999 * 4 * half_w * half_h


# Columns: set these to your table's column names
SCIENCE_AREA = "Science area"  # role: group
PROGRAM = "Observing program"  # role: item
HOURS = "Observing time (hours)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("observing_time.csv")
# Allocated telescope hours in one observing semester, by science area and program
programs = {
    "Galaxies & Cosmology": {
        "Weak lensing survey": 240,
        "Galaxy clusters": 210,
        "High-z quasars": 165,
        "Galaxy dynamics": 120,
        "Dwarf galaxies": 95,
    },
    "Exoplanets": {"Radial velocity": 230, "Transit follow-up": 185, "Atmospheres": 140, "Direct imaging": 110},
    "Stellar Astrophysics": {
        "Star clusters": 130,
        "Asteroseismology": 90,
        "Massive stars": 80,
        "Binary stars": 75,
        "White dwarfs": 55,
    },
    "Time-Domain": {"Supernovae": 150, "Variable stars": 70, "GRB afterglows": 60, "Kilonova follow-up": 45},
    "Interstellar Medium": {"Star-forming regions": 125, "Molecular clouds": 105, "Planetary nebulae": 50},
    "Solar System": {"Near-Earth objects": 85, "Trans-Neptunian objects": 65, "Comets": 40, "Giant planets": 35},
}
df = pd.DataFrame(
    [(area, name, hours) for area, items in programs.items() for name, hours in items.items()],
    columns=[SCIENCE_AREA, PROGRAM, HOURS],
)

# Plot: reads only df and the constants above
layout = df[df[HOURS] > 0].dropna(subset=[SCIENCE_AREA, PROGRAM, HOURS])
group_totals = layout.groupby(SCIENCE_AREA, sort=False)[HOURS].sum()
total_hours = group_totals.sum()
angles = np.linspace(0, 2 * np.pi, CIRCLE_SIDES, endpoint=False)
circle = np.column_stack([np.cos(angles), np.sin(angles)])

# Top-down hierarchy: group regions inside the circle, then the items inside each region
group_cells = voronoi_treemap(circle, group_totals.to_numpy(), SEED)
bands, outlines, labels, legend_handles = [], [], [], []
for g, (group, region) in enumerate(zip(group_totals.index, group_cells, strict=True)):
    items = layout[layout[SCIENCE_AREA] == group]
    item_cells = voronoi_treemap(region, items[HOURS].to_numpy(), SEED + g + 1)
    steps = np.linspace(-0.32, 0.42, len(items)) if len(items) > 1 else [0.0]
    for (_, row), cell, step in zip(items.iterrows(), item_cells, steps, strict=True):
        cell_id = f"{group} / {row[PROGRAM]}"
        fill = shade(IMPRINT_PALETTE[g], step)
        xs, lo, hi = band_rows(cell)
        bands.append(pd.DataFrame({"x": xs, "lo": lo, "hi": hi, "cell": cell_id, "fill": fill}))
        ring = np.vstack([cell, cell[:1]])
        outlines.append(pd.DataFrame({"x": ring[:, 0], "y": ring[:, 1], "cell": cell_id, "level": "item"}))
        labels.append(
            {
                "cell": cell,
                "text": f"{row[PROGRAM]}\n{row[HOURS] / total_hours:.1%}",
                "ink": label_ink(fill),
                "centre": polygon_centroid(cell),
                "value": row[HOURS],
            }
        )
    ring = np.vstack([region, region[:1]])
    outlines.append(pd.DataFrame({"x": ring[:, 0], "y": ring[:, 1], "cell": group, "level": "group"}))
    legend_handles.append(
        Patch(facecolor=IMPRINT_PALETTE[g], edgecolor="none", label=f"{group}  {group_totals[group] / total_hours:.0%}")
    )

bands = pd.concat(bands, ignore_index=True)
outlines = pd.concat(outlines, ignore_index=True)

# Label a cell only when its text box fits inside the polygon (data units: the circle has radius 1)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.03, right=0.97, top=0.93, bottom=0.12)
# The equal-aspect axes shrink to their shorter side, which spans 2.04 data units
position = ax.get_position()
axes_side_pt = min(position.width * fig.get_figwidth(), position.height * fig.get_figheight()) * 72
data_per_pt = 2.04 / axes_side_pt
renderer = fig.canvas.get_renderer()
pt_per_px = 72 / fig.dpi
text_rows, unlabeled_values = [], []
for label in labels:
    name, share = label["text"].rsplit("\n", 1)
    cell = label["cell"]
    # Label anchors to try: the centroid first, then points of the cell ordered by distance from it
    grid = np.stack(np.meshgrid(*np.linspace(cell.min(axis=0), cell.max(axis=0), 9).T), axis=-1).reshape(-1, 2)
    anchors = np.vstack([label["centre"], grid[np.argsort(((grid - label["centre"]) ** 2).sum(axis=1))]])
    for size, text in [(size, text) for size in (8.0, 7.5) for text in wrap_options(name)]:
        # Measure the rendered text box, plus 1 pt of padding on every side
        probe = fig.text(0, 0, f"{text}\n{share}", fontsize=size, ha="center", va="center")
        extent = probe.get_window_extent(renderer)
        probe.remove()
        half_w = (extent.width * pt_per_px / 2 + 1) * data_per_pt
        half_h = (extent.height * pt_per_px / 2 + 1) * data_per_pt
        # Skip the anchor search when the box is wider, taller or larger than the whole cell
        if np.any(2 * np.array([half_w, half_h]) > np.ptp(cell, axis=0)) or 4 * half_w * half_h > polygon_area(cell):
            continue
        fit = next(((cx, cy) for cx, cy in anchors if box_fits(cell, cx, cy, half_w, half_h)), None)
        if fit is not None:
            text_rows.append(
                {
                    "x": fit[0],
                    "y": fit[1],
                    "text": f"{text}\n{share}",
                    "ink": label["ink"],
                    "size": size,
                    "value": label["value"],
                }
            )
            break
    else:
        unlabeled_values.append(label["value"])
# Larger cells are labelled: no label on a cell smaller than one that stays unlabelled
text_rows = pd.DataFrame(text_rows, columns=["x", "y", "text", "ink", "size", "value"]).astype({"x": float, "y": float})
text_rows = text_rows[text_rows["value"] > max(unlabeled_values, default=0)]

(
    so.Plot()
    .add(so.Band(alpha=1, edgewidth=0), data=bands, x="x", ymin="lo", ymax="hi", group="cell", color="fill")
    .add(so.Path(color=PAGE_BG, linewidth=0.8), data=outlines[outlines["level"] == "item"], x="x", y="y", group="cell")
    .add(so.Path(color=PAGE_BG, linewidth=3.2), data=outlines[outlines["level"] == "group"], x="x", y="y", group="cell")
    .add(so.Text(), data=text_rows, x="x", y="y", text="text", color="ink", fontsize="size")
    .scale(color=None, fontsize=None)
    .on(ax)
    .plot()
)

# Style
title = "Telescope Hours by Science Area · treemap-voronoi · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=10)
ax.set_xlim(-1.02, 1.02)
ax.set_ylim(-1.02, 1.02)
ax.set_aspect("equal")
ax.set_axis_off()
ax.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.01),
    ncol=3,
    frameon=False,
    fontsize=8,
    labelcolor=INK_SOFT,
    handlelength=1.4,
    columnspacing=1.6,
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

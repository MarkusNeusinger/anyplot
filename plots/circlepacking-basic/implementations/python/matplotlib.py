""" anyplot.ai
circlepacking-basic: Circle Packing Chart
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-11
"""

import itertools
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, Patch
from matplotlib.textpath import TextToPath
from scipy.optimize import minimize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per nesting level, the root first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Leaf radii are sqrt(value / total), so all leaves together cover the area of a unit circle;
# the spacings below are in those units.
GAP = 0.012  # space between sibling circles
PAD = 0.025  # space between a parent's edge and its packed children
BAND = 0.095  # free band at the top of a parent that holds its name
ARC_SPAN = 100  # degrees of a parent's top arc its name may cover before the band meets the children
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"  # label inks for any fill, whichever contrasts more


def pack(radii):
    """Centres for circles of these radii, packed side by side: largest first, each next one tangent
    to two placed circles at the spot nearest their area-weighted centre where it overlaps none."""
    order = np.argsort(-radii, kind="stable")
    xy = np.zeros((len(radii), 2))
    if len(radii) > 1:
        xy[order[1]] = (radii[order[0]] + radii[order[1]], 0.0)
    for k in range(2, len(radii)):
        i, placed = order[k], order[:k]
        a, b = np.triu_indices(k, 1)
        pa, pb = xy[placed[a]], xy[placed[b]]
        ra, rb = radii[placed[a]] + radii[i], radii[placed[b]] + radii[i]
        d = np.hypot(*(pb - pa).T)
        along = (ra**2 - rb**2 + d**2) / (2 * d)
        across = np.sqrt(np.clip(ra**2 - along**2, 0, None))
        unit = (pb - pa) / d[:, None]
        base = pa + along[:, None] * unit
        offset = across[:, None] * unit[:, ::-1] * [-1, 1]
        candidates = np.vstack([base + offset, base - offset])
        reach = np.hypot(*(candidates[:, None, :] - xy[placed][None]).transpose(2, 0, 1))
        free = candidates[(reach - radii[placed] - radii[i] > -1e-9).all(axis=1)]
        centre = np.average(xy[placed], axis=0, weights=radii[placed] ** 2)
        xy[i] = free[np.argmin(np.hypot(*(free - centre).T))]
    return xy


def enclose(xy, radii):
    """Centre and radius of the smallest circle around circles at xy with these radii."""
    start = xy.mean(axis=0)
    best = minimize(
        lambda v: v[2],
        [*start, np.max(np.hypot(*(xy - start).T) + radii)],
        method="SLSQP",
        constraints={"type": "ineq", "fun": lambda v: v[2] - np.hypot(*(xy - v[:2]).T) - radii},
    )
    return best.x[:2], np.max(np.hypot(*(xy - best.x[:2]).T) + radii)


def ink_on(fill):
    """DARK_INK or LIGHT_INK, whichever has the higher WCAG contrast on the fill."""
    linear = [np.array(to_rgb(c)) for c in (fill, DARK_INK, LIGHT_INK)]
    lum = [np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722] for c in linear]
    return DARK_INK if (lum[0] + 0.05) ** 2 > (lum[1] + 0.05) * (lum[2] + 0.05) else LIGHT_INK


# Columns: set these to your table's column names
NODE = "Node ID"  # role: id
PARENT = "Parent ID"  # role: parent
HEADCOUNT = "Headcount (people)"  # role: value
NAME = "Name"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("org_chart.csv")
departments = {
    "Engineering": {"Backend": 32, "Frontend": 24, "Data Platform": 18, "QA": 16, "Mobile": 14, "DevOps": 11},
    "Sales": {"North America": 22, "Europe": 17, "APAC": 12, "LatAm": 6},
    "Customer Success": {"Support": 20, "Accounts": 12, "Training": 9},
    "Product": {"Design": 15, "UX": 11, "Growth": 10},
    "Operations": {"Finance": 11, "HR": 9, "IT": 8, "Legal": 5, "Admin": 4},
}
rows = [("company", None, np.nan, "Company")]
for department, teams in departments.items():
    department_id = f"company/{department.lower().replace(' ', '-')}"
    rows.append((department_id, "company", np.nan, department))
    for team, headcount in teams.items():
        rows.append((f"{department_id}/{team.lower().replace(' ', '-')}", department_id, headcount, team))
df = pd.DataFrame(rows, columns=[NODE, PARENT, HEADCOUNT, NAME])

# Plot: reads only df and the constants above
nodes = df.dropna(subset=[NODE]).drop_duplicates(NODE).set_index(NODE)
value = dict(zip(nodes.index, nodes[HEADCOUNT].to_numpy(dtype=float, na_value=np.nan), strict=True))
parent_of = {node: up for node, up in nodes[PARENT].items() if pd.notna(up) and up in nodes.index and up != node}
children = {node: [kid for kid, up in parent_of.items() if up == node] for node in nodes.index}
depth = {}
for node in nodes.index:
    depth[node], up = 0, parent_of.get(node)
    while up is not None and depth[node] < len(nodes):  # the bound stops a parent cycle
        depth[node], up = depth[node] + 1, parent_of.get(up)

# Bottom-up: a leaf's area is its value; a parent packs its children, low in the parent, under a name band.
# A missing or non-positive value leaves its leaf out; a parent left without children is drawn as a
# leaf when it has a value of its own, else left out too.
leaf_values = [v for node, v in value.items() if not children[node] and v > 0]
total = sum(leaf_values) or 1.0
radius, offset = {}, {}
for node in sorted(nodes.index, key=depth.get, reverse=True):
    kids = [kid for kid in children[node] if kid in radius]
    if not kids:
        if value[node] > 0:
            radius[node] = np.sqrt(value[node] / total)
        continue
    kid_radii = np.array([radius[kid] for kid in kids])
    xy = pack(kid_radii + GAP / 2)
    centre, reach = enclose(xy, kid_radii + GAP / 2)
    for kid, point in zip(kids, xy - centre - (0, BAND / 2), strict=True):
        offset[kid] = point
    radius[node] = reach + PAD + BAND / 2

# Top-down: the roots (one tree, or several side by side) and then each child from its parent
roots = [node for node in radius if node not in parent_of]
root_radii = np.array([radius[node] for node in roots])
position = dict(zip(roots, pack(root_radii + 4 * GAP), strict=True)) if roots else {}
drawn = sorted(radius, key=depth.get)
for node in drawn:
    if node in offset:
        position[node] = position[parent_of[node]] + offset[node]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.935)
ax.set_facecolor(PAGE_BG)
for node in drawn:
    ax.add_patch(
        Circle(position[node], radius[node], facecolor=IMPRINT_PALETTE[depth[node]], edgecolor=PAGE_BG, linewidth=1.0)
    )

# Square limits around all circles, so the packing keeps its round shape
if drawn:
    extent = np.array([[*(position[n] - radius[n]), *(position[n] + radius[n])] for n in drawn])
    low, high = extent[:, :2].min(axis=0), extent[:, 2:].max(axis=0)
    middle, half = (low + high) / 2, (high - low).max() / 2 * 1.01
    ax.set_xlim(middle[0] - half, middle[0] + half)
    ax.set_ylim(middle[1] - half, middle[1] + half)
ax.set_aspect("equal")
ax.axis("off")
ax.apply_aspect()
px_per_unit = ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]
renderer = fig.canvas.get_renderer()

# A parent's name runs along the top arc of its band, above its children, one glyph at a time;
# a leaf's sits at its centre, on two lines where that fits better. Each is shrunk to fit, down to the
# 8 pt of tick labels, or left out.
units_per_pt = fig.dpi / 72 / px_per_unit
glyphs = TextToPath()  # gives each glyph's advance in points
for node in drawn:
    name = nodes.at[node, NAME]
    if pd.isna(name):
        continue
    cx, cy = position[node]
    ink = ink_on(IMPRINT_PALETTE[depth[node]])
    if any(kid in radius for kid in children[node]):
        arc = radius[node] - (PAD + BAND) / 2  # middle line of the name band
        for size in (10, 9, 8):
            font = FontProperties(size=size, weight="bold")
            advance = np.array([glyphs.get_text_width_height_descent(ch, font, ismath=False)[0] for ch in str(name)])
            advance = advance * units_per_pt
            if advance.sum() <= np.radians(ARC_SPAN) * arc and size * units_per_pt <= BAND:
                angles = np.pi / 2 + (advance.sum() / 2 - (np.cumsum(advance) - advance / 2)) / arc
                baseline = arc - 0.36 * size * units_per_pt  # centres the capitals on the band's middle line
                for ch, angle in zip(str(name), angles, strict=True):
                    ax.text(
                        cx + baseline * np.cos(angle),
                        cy + baseline * np.sin(angle),
                        ch,
                        rotation=np.degrees(angle) - 90,
                        rotation_mode="anchor",
                        ha="center",
                        va="baseline",
                        fontproperties=font,
                        color=ink,
                    )
                break
        continue
    texts = [str(name), str(name).replace(" ", "\n")] if " " in str(name) else [str(name)]
    for size, text in itertools.product((9, 8), texts):
        label = ax.text(cx, cy, text, ha="center", va="center", fontsize=size, linespacing=1.1, color=ink)
        box = label.get_window_extent(renderer)
        half_w, half_h = box.width / px_per_unit / 2, box.height / px_per_unit / 2
        if np.hypot(half_w, half_h) <= 0.94 * radius[node]:  # the text box's corners stay inside the circle
            break
        label.remove()

# Style
levels = sorted({depth[node] for node in drawn})
ax.legend(
    handles=[
        Patch(facecolor=IMPRINT_PALETTE[level], edgecolor=INK_SOFT, linewidth=0.5, label=f"Level {level + 1}")
        for level in levels
    ],
    title="Nesting level",
    loc="upper right",
    bbox_to_anchor=(1.0, 1.0),
    fontsize=8,
    title_fontsize=8,
    frameon=False,
    labelcolor=INK_SOFT,
)
ax.get_legend().get_title().set_color(INK)
ax.set_title("circlepacking-basic · python · matplotlib · anyplot.ai", fontsize=12, color=INK, pad=8)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

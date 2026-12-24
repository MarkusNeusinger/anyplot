""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-24
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.path import Path
from matplotlib.transforms import Bbox
from scipy.spatial import ConvexHull


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GUIDES = [
    (0.01, r"$E/\rho = 0.01$ GPa$\cdot$m$^3$/Mg"),
    (1.0, r"$E/\rho = 1$ GPa$\cdot$m$^3$/Mg"),
]  # E/rho in GPa.m3/Mg
MARGIN_IN = 0.085  # even on-screen margin between a point and its region outline, in inches
PAD_PX = 7  # clear space kept around every label, in pixels

# Column constants
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m$^3$)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Typical rounded handbook values: density in kg/m^3, Young's modulus in GPa
materials = [
    ("Steel", "Metals", 7850, 210, True),
    ("Stainless steel", "Metals", 8000, 193, False),
    ("Cast iron", "Metals", 7100, 110, False),
    ("Aluminium", "Metals", 2700, 69, True),
    ("Aluminium 7075", "Metals", 2810, 72, False),
    ("Titanium", "Metals", 4430, 114, True),
    ("Copper", "Metals", 8960, 120, False),
    ("Brass", "Metals", 8500, 100, False),
    ("Bronze", "Metals", 8800, 110, False),
    ("Nickel", "Metals", 8900, 200, False),
    ("Magnesium", "Metals", 1770, 45, False),
    ("Zinc", "Metals", 7130, 90, False),
    ("Tin", "Metals", 7300, 50, False),
    ("Lead", "Metals", 11340, 16, True),
    ("Tungsten", "Metals", 19300, 410, False),
    ("Alumina", "Ceramics", 3900, 370, True),
    ("Silicon carbide", "Ceramics", 3200, 410, False),
    ("Silicon nitride", "Ceramics", 3200, 300, False),
    ("Zirconia", "Ceramics", 6000, 205, False),
    ("Boron carbide", "Ceramics", 2520, 450, False),
    ("Diamond", "Ceramics", 3500, 1050, False),
    ("Soda-lime glass", "Ceramics", 2500, 70, True),
    ("Borosilicate glass", "Ceramics", 2230, 63, False),
    ("Porcelain", "Ceramics", 2400, 70, False),
    ("Granite", "Ceramics", 2650, 60, False),
    ("Concrete", "Ceramics", 2400, 30, False),
    ("LDPE", "Polymers", 920, 0.3, False),
    ("HDPE", "Polymers", 960, 1.0, False),
    ("Polypropylene", "Polymers", 905, 1.4, False),
    ("PTFE", "Polymers", 2170, 0.5, False),
    ("PVC", "Polymers", 1400, 3.0, False),
    ("Polystyrene", "Polymers", 1050, 3.0, False),
    ("PMMA", "Polymers", 1180, 3.0, False),
    ("Nylon 6,6", "Polymers", 1140, 3.0, True),
    ("PET", "Polymers", 1380, 2.8, False),
    ("Polycarbonate", "Polymers", 1200, 2.4, False),
    ("ABS", "Polymers", 1050, 2.3, False),
    ("Epoxy", "Polymers", 1200, 2.5, False),
    ("PEEK", "Polymers", 1300, 3.6, False),
    ("CFRP", "Composites", 1600, 125, True),
    ("CFRP quasi-isotropic", "Composites", 1550, 55, False),
    ("GFRP", "Composites", 1850, 28, True),
    ("Kevlar-epoxy", "Composites", 1380, 40, False),
    ("Boron-epoxy", "Composites", 2000, 210, False),
    ("Aluminium-SiC", "Composites", 2900, 110, False),
    ("Glass-filled nylon", "Composites", 1400, 9, False),
    ("Natural rubber", "Elastomers", 920, 0.0015, True),
    ("Silicone rubber", "Elastomers", 1100, 0.002, False),
    ("Neoprene", "Elastomers", 1230, 0.002, False),
    ("Butyl rubber", "Elastomers", 920, 0.001, False),
    ("EPDM", "Elastomers", 860, 0.001, False),
    ("Nitrile rubber", "Elastomers", 1000, 0.004, False),
    ("Polyurethane elastomer", "Elastomers", 1200, 0.02, False),
    ("Flexible PU foam", "Foams", 50, 0.002, False),
    ("Polyethylene foam", "Foams", 35, 0.005, False),
    ("Expanded polystyrene", "Foams", 30, 0.012, False),
    ("Phenolic foam", "Foams", 60, 0.02, False),
    ("Rigid PU foam", "Foams", 60, 0.05, True),
    ("PVC foam", "Foams", 80, 0.09, False),
    ("Aluminium foam", "Foams", 300, 0.8, False),
    ("Cork", "Natural materials", 180, 0.03, True),
    ("Balsa", "Natural materials", 150, 3.4, True),
    ("Spruce", "Natural materials", 450, 10, False),
    ("Pine", "Natural materials", 500, 9, False),
    ("Plywood", "Natural materials", 600, 8, False),
    ("Oak", "Natural materials", 700, 12, True),
    ("Beech", "Natural materials", 720, 14, False),
    ("Bamboo", "Natural materials", 700, 20, True),
    ("Leather", "Natural materials", 1000, 0.2, False),
    ("Cortical bone", "Natural materials", 1900, 18, False),
]
df = pd.DataFrame(materials, columns=[MATERIAL, FAMILY, DENSITY, MODULUS, LANDMARK])

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.075, right=0.985, bottom=0.125, top=0.925)
ax.set_facecolor(PAGE_BG)

data = df.dropna(subset=[DENSITY, MODULUS])
lx_lo, lx_hi = np.log10(data[DENSITY].min() / 1.7), np.log10(data[DENSITY].max() * 1.8)
ly_lo, ly_hi = np.log10(data[MODULUS].min() / 3), np.log10(data[MODULUS].max() * 3)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(10**lx_lo, 10**lx_hi)
ax.set_ylim(10**ly_lo, 10**ly_hi)

axes_box = ax.get_position()
width_in, height_in = axes_box.width * fig.get_figwidth(), axes_box.height * fig.get_figheight()
angles = np.linspace(0, 2 * np.pi, 28, endpoint=False)
ring = MARGIN_IN * np.column_stack([np.cos(angles), np.sin(angles)])

outlines, colors = {}, {}
for i, (family_name, rows) in enumerate(data.groupby(FAMILY, sort=False)):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    colors[family_name] = color
    ax.scatter(rows[DENSITY], rows[MODULUS], s=22, alpha=0.9, color=color, edgecolors=PAGE_BG, linewidth=0.4, zorder=4)

    # Region: convex hull of a ring of the same on-screen radius around every point (even margin)
    inch = np.column_stack(
        [
            (np.log10(rows[DENSITY]) - lx_lo) / (lx_hi - lx_lo) * width_in,
            (np.log10(rows[MODULUS]) - ly_lo) / (ly_hi - ly_lo) * height_in,
        ]
    )
    cloud = (inch[:, None, :] + ring[None, :, :]).reshape(-1, 2)
    verts = cloud[ConvexHull(cloud).vertices]
    outline = np.column_stack(
        [
            10 ** (lx_lo + verts[:, 0] / width_in * (lx_hi - lx_lo)),
            10 ** (ly_lo + verts[:, 1] / height_in * (ly_hi - ly_lo)),
        ]
    )
    outlines[family_name] = outline
    ax.add_patch(mpatches.Polygon(outline, facecolor=color, edgecolor="none", alpha=0.16, zorder=2))
    ax.add_patch(mpatches.Polygon(outline, facecolor="none", edgecolor=color, alpha=0.65, linewidth=1.1, zorder=3))

# Guide lines for constant E/rho (lightweight stiffness index)
guide_density = np.logspace(lx_lo, lx_hi, 200)
guide_paths = []
for c_val, _ in GUIDES:
    guide_modulus = c_val * guide_density / 1000
    inside = (guide_modulus >= 10**ly_lo) & (guide_modulus <= 10**ly_hi)
    guide_density_in, guide_modulus_in = guide_density[inside], guide_modulus[inside]
    ax.plot(guide_density_in, guide_modulus_in, color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.6, zorder=1)
    guide_paths.append((guide_density_in, guide_modulus_in))

# Style
ax.set_xlabel(DENSITY, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(MODULUS, fontsize=10, color=INK, labelpad=6)
ax.set_title(
    "scatter-ashby-material · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.grid(True, which="major", alpha=0.15, linewidth=0.6, color=INK, zorder=0)
ax.grid(True, which="minor", alpha=0.08, linewidth=0.4, color=INK, zorder=0)

# Labels: family names beside their region, landmark materials at their points, guide labels beside their line.
# Each candidate position is tried nearest-first and kept only when it clears every outline, point and label.
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_px, to_data = ax.transData.transform, ax.transData.inverted().transform
frame = ax.get_window_extent()
point_px = to_px(data[[DENSITY, MODULUS]].to_numpy(dtype=float))
hull_px = {name: to_px(o) for name, o in outlines.items()}
hull_paths = {name: Path(np.vstack([p, p[:1]])) for name, p in hull_px.items()}
line_paths = [Path(to_px(np.column_stack(xy))) for xy in guide_paths]
placed = []
edge_px = {
    name: np.vstack([np.linspace(p, np.roll(p, -1, axis=0), 60, axis=1).reshape(-1, 2)]) for name, p in hull_px.items()
}


def is_free(text, own_family=None, skip_line=None, strict=True):
    """True when the text's padded box clears all outlines, points, guide lines and earlier labels."""
    ext = text.get_window_extent(renderer)
    box = Bbox.from_extents(ext.x0 - PAD_PX, ext.y0 - PAD_PX, ext.x1 + PAD_PX, ext.y1 + PAD_PX)
    if box.x0 < frame.x0 or box.x1 > frame.x1 or box.y0 < frame.y0 or box.y1 > frame.y1:
        return False
    for name, path in hull_paths.items():
        if path.intersects_bbox(box, filled=strict and name != own_family):
            return False
    for k, path in enumerate(line_paths):
        if k != skip_line and path.intersects_bbox(box, filled=False):
            return False
    margin = 14
    near = (point_px[:, 0] > box.x0 - margin) & (point_px[:, 0] < box.x1 + margin)
    near &= (point_px[:, 1] > box.y0 - margin) & (point_px[:, 1] < box.y1 + margin)
    if near.any():
        return False
    return not any(box.overlaps(other) for other in placed)


def settle(text, candidates, **kwargs):
    """Move `text` to the first candidate (x_px, y_px, ha, va) that is free; True when one was found."""
    for x_px, y_px, ha, va, *rotation in candidates:
        text.set_position(tuple(to_data([[x_px, y_px]])[0]))
        text.set_ha(ha)
        text.set_va(va)
        if rotation:
            text.set_rotation(rotation[0])
        if is_free(text, **kwargs):
            placed.append(text.get_window_extent(renderer))
            return True
    return False


# Family names: beside the region, off every outline including its own
for family_name, outline_px in hull_px.items():
    center = outline_px.mean(axis=0)
    label = ax.text(1, 1, family_name, fontsize=9, fontweight="bold", color=colors[family_name], zorder=6)
    candidates = []
    for gap in (10, 20, 32, 48, 70, 100):
        for edge_point in edge_px[family_name][::12]:
            outward = (edge_point - center) / np.hypot(*(edge_point - center))
            ha = "left" if outward[0] > 0.45 else "right" if outward[0] < -0.45 else "center"
            va = "bottom" if outward[1] > 0.45 else "top" if outward[1] < -0.45 else "center"
            anchor = edge_point + outward * gap
            candidates.append((anchor[0], anchor[1], ha, va))
    # keep only anchors that sit clearly closer to this region than to any other one
    candidates = [
        c
        for c in candidates
        if np.hypot(*(edge_px[family_name] - c[:2]).T).min()
        < 0.7 * min((np.hypot(*(e - c[:2]).T).min() for n, e in edge_px.items() if n != family_name), default=np.inf)
    ] or candidates
    if not settle(label, candidates, own_family=None, strict=True):
        label.set_position(tuple(to_data([[candidates[0][0], candidates[0][1]]])[0]))

# Guide labels: along the on-screen slope of the line, just above it
for k, ((_, text_label), (gx, gy)) in enumerate(zip(GUIDES, guide_paths, strict=True)):
    if len(gx) < 2:
        continue  # the line lies outside the plotted range
    line_px = to_px(np.column_stack([gx, gy]))
    slope = np.degrees(np.arctan2(line_px[-1, 1] - line_px[0, 1], line_px[-1, 0] - line_px[0, 0]))
    normal = np.array([-np.sin(np.radians(slope)), np.cos(np.radians(slope))])
    label = ax.text(1, 1, text_label, fontsize=8, color=INK_MUTED, rotation_mode="anchor", zorder=6)
    candidates = []
    for frac in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.1, 0.9):
        base = line_px[int(frac * (len(line_px) - 1))]
        for side, va in ((1, "bottom"), (-1, "top")):
            anchor = base + side * normal * 8
            candidates.append((anchor[0], anchor[1], "center", va, slope))
    settle(label, candidates, skip_line=k, strict=True) or settle(label, candidates, skip_line=k, strict=False)

# Landmark materials: small names right beside their points
for _, row in data[data[LANDMARK].fillna(False).astype(bool)].iterrows():
    px, py = to_px([[row[DENSITY], row[MODULUS]]])[0]
    label = ax.text(1, 1, row[MATERIAL], fontsize=8, color=INK_SOFT, zorder=6)
    candidates = []
    for gap in (22, 32, 46):
        candidates += [
            (px + gap, py, "left", "center"),
            (px - gap, py, "right", "center"),
            (px, py + gap, "center", "bottom"),
            (px, py - gap, "center", "top"),
        ]
    own = row[FAMILY]
    if not settle(label, candidates, own_family=own, strict=True) and not settle(
        label, candidates, own_family=own, strict=False
    ):
        label.remove()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

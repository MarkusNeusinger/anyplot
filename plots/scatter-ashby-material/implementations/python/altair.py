""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: altair 6.3.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.spatial import ConvexHull, Delaunay


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per material family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

# Constants
GUIDE_INDICES = [0.01, 0.1]  # E/ρ in GPa per kg/m³ × 1000, i.e. GPa/(Mg/m³), drawn as lines of constant stiffness
VIEW_W, VIEW_H = 720, 340  # approximate plotting area in chart px, used only for the guide label angle
HULL_PAD = 0.22  # envelope padding around the outermost points, in decades

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark
LANDMARK_NAMES = ["Steel", "Aluminum", "CFRP", "Alumina", "Natural Rubber", "Cork", "Oak"]

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Approximate handbook values at room temperature
materials = [
    ("Aluminum", "Metals", 2700, 69),
    ("Steel", "Metals", 7850, 200),
    ("Titanium", "Metals", 4510, 116),
    ("Copper", "Metals", 8960, 117),
    ("Nickel", "Metals", 8900, 200),
    ("Zinc", "Metals", 7140, 108),
    ("Magnesium", "Metals", 1740, 45),
    ("Brass", "Metals", 8500, 100),
    ("Bronze", "Metals", 8800, 110),
    ("Tungsten", "Metals", 19300, 411),
    ("Cast Iron", "Metals", 7200, 170),
    ("Stainless Steel", "Metals", 8000, 193),
    ("Inconel", "Metals", 8440, 205),
    ("Lead", "Metals", 11340, 16),
    ("HDPE", "Polymers", 950, 0.8),
    ("LDPE", "Polymers", 920, 0.2),
    ("Polypropylene", "Polymers", 905, 1.5),
    ("PVC", "Polymers", 1400, 3.0),
    ("Nylon 6,6", "Polymers", 1140, 2.7),
    ("Polycarbonate", "Polymers", 1200, 2.4),
    ("ABS", "Polymers", 1050, 2.2),
    ("PMMA", "Polymers", 1180, 3.0),
    ("PET", "Polymers", 1380, 2.8),
    ("Polystyrene", "Polymers", 1050, 3.2),
    ("PTFE", "Polymers", 2200, 0.5),
    ("Epoxy", "Polymers", 1200, 3.0),
    ("PEEK", "Polymers", 1300, 3.6),
    ("Alumina", "Ceramics", 3950, 380),
    ("Silicon Carbide", "Ceramics", 3150, 410),
    ("Zirconia", "Ceramics", 6000, 200),
    ("Silicon Nitride", "Ceramics", 3200, 310),
    ("Soda-Lime Glass", "Ceramics", 2500, 70),
    ("Porcelain", "Ceramics", 2400, 70),
    ("Boron Carbide", "Ceramics", 2520, 450),
    ("Tungsten Carbide", "Ceramics", 15600, 620),
    ("Fused Silica", "Ceramics", 2200, 72),
    ("Magnesia", "Ceramics", 3580, 300),
    ("CFRP", "Composites", 1550, 110),
    ("GFRP", "Composites", 1900, 25),
    ("Kevlar-Epoxy", "Composites", 1380, 75),
    ("Boron-Epoxy", "Composites", 2000, 200),
    ("Wood-Polymer", "Composites", 1250, 4),
    ("Al-SiC Metal Matrix", "Composites", 2900, 120),
    ("SiC-SiC Ceramic Matrix", "Composites", 2700, 250),
    ("Carbon-Carbon", "Composites", 1800, 90),
    ("Basalt-Epoxy", "Composites", 2000, 35),
    ("Natural Rubber", "Elastomers", 920, 0.0015),
    ("Silicone", "Elastomers", 1100, 0.005),
    ("Neoprene", "Elastomers", 1240, 0.007),
    ("Butyl Rubber", "Elastomers", 920, 0.002),
    ("EPDM", "Elastomers", 860, 0.006),
    ("Nitrile Rubber", "Elastomers", 1000, 0.008),
    ("Polyisoprene", "Elastomers", 910, 0.0013),
    ("SBR", "Elastomers", 940, 0.004),
    ("Polyurethane Rubber", "Elastomers", 1200, 0.03),
    ("Polyurethane Foam", "Foams", 40, 0.005),
    ("Polystyrene Foam", "Foams", 30, 0.008),
    ("PVC Foam", "Foams", 100, 0.07),
    ("Aluminum Foam", "Foams", 300, 1.0),
    ("Ceramic Foam", "Foams", 400, 0.5),
    ("Phenolic Foam", "Foams", 60, 0.02),
    ("Melamine Foam", "Foams", 9, 0.0002),
    ("Polyethylene Foam", "Foams", 30, 0.002),
    ("Balsa", "Natural Materials", 160, 4),
    ("Pine", "Natural Materials", 500, 9),
    ("Oak", "Natural Materials", 700, 12),
    ("Bamboo", "Natural Materials", 700, 20),
    ("Cork", "Natural Materials", 180, 0.03),
]
df = pd.DataFrame(materials, columns=[MATERIAL, FAMILY, DENSITY, MODULUS])
df[LANDMARK] = df[MATERIAL].isin(LANDMARK_NAMES)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
material_field = MATERIAL.translate(ESCAPE)
family_field = FAMILY.translate(ESCAPE)
density_field = DENSITY.translate(ESCAPE)
modulus_field = MODULUS.translate(ESCAPE)

family_order = list(dict.fromkeys(df[FAMILY].dropna()))

# Envelopes and labels use only the materials with a family and both properties; a missing one stays undrawn
measured = df.dropna(subset=[FAMILY, DENSITY, MODULUS])

log_pts = np.column_stack([np.log10(measured[DENSITY].to_numpy(float)), np.log10(measured[MODULUS].to_numpy(float))])
log_families = measured[FAMILY].to_numpy()

# Padded convex-hull envelopes per family in log space; each label sits just outside the envelope
# vertex that lies farthest from every other family's points, so it reads as that region's alone
envelope_rows = []
label_rows = []
for family in measured[FAMILY].unique():
    pts = log_pts[log_families == family]
    others = log_pts[log_families != family]
    cx, cy = pts.mean(axis=0)
    hull_pts = pts[ConvexHull(pts).vertices] if len(pts) >= 3 else pts

    offsets = hull_pts - [cx, cy]
    dist = np.hypot(offsets[:, 0], offsets[:, 1])
    dist[dist == 0] = 1e-6
    direction = offsets / dist[:, None]
    padded = hull_pts + HULL_PAD * direction

    for i, (xi, yi) in enumerate(padded):  # cardinal-closed interpolation closes the outline itself
        envelope_rows.append({FAMILY: family, DENSITY: 10**xi, MODULUS: 10**yi, "pt_order": i})

    # candidates: each envelope vertex and each edge midpoint, pushed outward from the centre
    outer = padded + 0.6 * HULL_PAD * direction
    label_cands = np.vstack([outer, (outer + np.roll(outer, -1, axis=0)) / 2])
    if len(others):
        clearance = np.hypot(*(label_cands[:, None, :] - others[None, :, :]).transpose(2, 0, 1)).min(axis=1)
    else:
        clearance = label_cands[:, 1]
    label_rows.append((family, label_cands, padded, clearance))

df_envelope = pd.DataFrame(envelope_rows)

# Log axes span the envelopes with a little room on each side
x_lo, x_hi = df_envelope[DENSITY].min() / 1.5, df_envelope[DENSITY].max() * 1.5
y_lo, y_hi = df_envelope[MODULUS].min() / 1.5, df_envelope[MODULUS].max() * 1.5

# Each label takes the candidate vertex that is farthest from other families' points, among those
# whose text row stays clear of every guide line (screen distance, from the approximate view size)
sx = VIEW_W / np.log10(x_hi / x_lo)
sy = VIEW_H / np.log10(y_hi / y_lo)
guide_offsets = np.log10(GUIDE_INDICES) - 3  # log10(E) = log10(rho) + log10(ratio / 1000)
label_pick = []
for family, cands, _, clearance in label_rows:
    # a label must not sit inside another family's envelope, or it reads as that region's name
    in_other = np.zeros(len(cands), dtype=bool)
    for other_family, _, other_hull, _ in label_rows:
        if other_family != family and len(other_hull) >= 3:
            in_other |= Delaunay(other_hull).find_simplex(cands) >= 0
    clearance = np.where(in_other, -2.0, clearance)
    # vertical screen distance of each candidate from each line (slope 1 in log space), as perpendicular px
    gap = np.abs((cands[:, 1][:, None] - cands[:, 0][:, None] - guide_offsets[None, :]) * sy)
    gap = gap * np.cos(np.arctan(sy / sx))
    score = np.where(gap.min(axis=1) > 24, clearance, -1.0)
    k = int(np.argmax(score if score.max() >= 0 else clearance))
    label_pick.append({FAMILY: family, "label_x": 10 ** cands[k, 0], "label_y": 10 ** cands[k, 1]})
df_labels = pd.DataFrame(label_pick)
color_scale = alt.Scale(domain=family_order, range=IMPRINT_PALETTE)
x_scale = alt.Scale(type="log", domain=[x_lo, x_hi])
y_scale = alt.Scale(type="log", domain=[y_lo, y_hi])

# Ticks and grid lines only at the powers of ten inside each axis range
x_decades = [10.0**k for k in range(int(np.ceil(np.log10(x_lo))), int(np.floor(np.log10(x_hi))) + 1)]
y_decades = [10.0**k for k in range(int(np.ceil(np.log10(y_lo))), int(np.floor(np.log10(y_hi))) + 1)]

highlight = alt.selection_point(fields=[family_field], on="pointerover", empty=False)

# Envelope regions: one low fill opacity so overlapping neighbours stay visible
envelopes = (
    alt.Chart(df_envelope)
    .mark_line(filled=True, strokeWidth=1.5, interpolate="cardinal-closed")
    .encode(
        x=alt.X(density_field, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_field, type="quantitative", scale=y_scale),
        color=alt.Color(family_field, type="nominal", scale=color_scale, legend=None),
        fill=alt.Fill(family_field, type="nominal", scale=color_scale, legend=None),
        fillOpacity=alt.value(0.2),
        strokeOpacity=alt.value(0.6),
        order="pt_order:O",
        detail=alt.Detail(family_field, type="nominal"),
    )
)

# Scatter points with interactive hover highlight
points = (
    alt.Chart(df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(density_field, type="quantitative", scale=x_scale, title=DENSITY, axis=alt.Axis(values=x_decades)),
        y=alt.Y(modulus_field, type="quantitative", scale=y_scale, title=MODULUS, axis=alt.Axis(values=y_decades)),
        color=alt.Color(family_field, type="nominal", scale=color_scale, legend=None),
        size=alt.condition(highlight, alt.value(120), alt.value(70)),
        opacity=alt.condition(highlight, alt.value(1.0), alt.value(0.85)),
        tooltip=[
            alt.Tooltip(material_field, type="nominal", title=MATERIAL),
            alt.Tooltip(family_field, type="nominal", title=FAMILY),
            alt.Tooltip(density_field, type="quantitative", title=DENSITY, format=",.0f"),
            alt.Tooltip(modulus_field, type="quantitative", title=MODULUS, format=",.4~f"),
        ],
    )
    .add_params(highlight)
)

# Family labels in ink with a page-coloured halo, set just above each envelope
label_base = alt.Chart(df_labels).encode(
    x=alt.X("label_x", type="quantitative", scale=x_scale),
    y=alt.Y("label_y", type="quantitative", scale=y_scale),
    text=alt.Text(family_field, type="nominal"),
)
label_halo = label_base.mark_text(
    fontSize=11, fontWeight="bold", font=FONT, color=PAGE_BG, stroke=PAGE_BG, strokeWidth=4, strokeJoin="round"
)
labels = label_base.mark_text(fontSize=11, fontWeight="bold", font=FONT, color=INK)

# Well-known materials named at their points: tick-label size, regular weight, below the family names
landmark_base = (
    alt.Chart(df[df[LANDMARK]])
    .transform_calculate(name=f"datum['{material_field}']")
    .encode(
        x=alt.X(density_field, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_field, type="quantitative", scale=y_scale),
        text=alt.Text("name:N"),
    )
)
landmark_halo = landmark_base.mark_text(
    fontSize=10, font=FONT, color=PAGE_BG, stroke=PAGE_BG, strokeWidth=3, strokeJoin="round", align="left", dx=7
)
landmark_text = landmark_base.mark_text(fontSize=10, font=FONT, color=INK_SOFT, align="left", dx=7)

# Performance index guide lines: E/ρ = constant are straight, parallel lines on log-log axes
guide_densities = np.logspace(np.log10(x_lo), np.log10(x_hi), 50)
guide_rows = []
guide_label_rows = []
for ratio in GUIDE_INDICES:
    lbl = f"E/ρ = {ratio:g} GPa·m³/Mg"
    moduli = ratio * guide_densities / 1000
    inside = (moduli >= y_lo) & (moduli <= y_hi)
    for d, m in zip(guide_densities[inside], moduli[inside], strict=True):
        guide_rows.append({DENSITY: d, MODULUS: m, "guide": lbl})
    if inside.any():
        d_end = guide_densities[inside][-1] / 2
        guide_label_rows.append({DENSITY: d_end, MODULUS: ratio * d_end / 1000, "guide": lbl})
df_guides = pd.DataFrame(guide_rows, columns=[DENSITY, MODULUS, "guide"])
df_guide_labels = pd.DataFrame(guide_label_rows, columns=[DENSITY, MODULUS, "guide"])

guides = (
    alt.Chart(df_guides)
    .mark_line(strokeDash=[6, 4], strokeWidth=1.3, opacity=0.5)
    .encode(
        x=alt.X(density_field, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_field, type="quantitative", scale=y_scale),
        detail="guide:N",
        color=alt.value(INK_MUTED),
    )
)

# Text angle that follows a slope-1 log-log line on screen, from the decades per axis and the approximate view size
GUIDE_ANGLE = 360 - np.degrees(np.arctan((VIEW_H / np.log10(y_hi / y_lo)) / (VIEW_W / np.log10(x_hi / x_lo))))

guide_labels = (
    alt.Chart(df_guide_labels)
    .mark_text(fontSize=10, fontStyle="italic", font=FONT, angle=GUIDE_ANGLE, dy=-10)
    .encode(
        x=alt.X(density_field, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_field, type="quantitative", scale=y_scale),
        text="guide:N",
        color=alt.value(INK_SOFT),
    )
)

title_str = "scatter-ashby-material · python · altair · anyplot.ai"

chart = (
    alt.layer(envelopes, guides, guide_labels, points, landmark_halo, landmark_text, label_halo, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            title_str,
            fontSize=16,
            fontWeight=500,
            font=FONT,
            color=INK,
            subtitle="Young’s Modulus vs Density — material family selection guide",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitleFont=FONT,
        ),
        background=PAGE_BG,
    )
    .resolve_scale(color="shared", fill="independent")
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelFont=FONT,
        titleFont=FONT,
        gridOpacity=0.15,
        grid=True,
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(
        titleFontSize=10,
        labelFontSize=10,
        symbolSize=100,
        padding=10,
        offset=8,
        cornerRadius=4,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
)

# Save PNG (landscape target 3200×1800)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre the chart on the target canvas with PAGE_BG.
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")

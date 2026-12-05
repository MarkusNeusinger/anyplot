"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.spatial import ConvexHull


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

# Constants
HULL_PAD = 0.15  # envelope padding beyond the outermost points, in decades
GUIDE_INDICES = [0.01, 0.1]  # constant performance indices E/rho, in GPa per (Mg/m³)
SIDE_NAME = {0: "below", -1: "above"}  # which envelope edge a label sits on: lowest (0) or highest (-1) crossing
LABEL_EDGE = {"Composites": 0, "Polymers": 0, "Elastomers": 0, "Metals": 0}  # default: above the envelope

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Handbook values at room temperature: (material, family, density in kg/m³, Young's modulus in GPa)
handbook = [
    ("Aluminum", "Metals", 2700, 69),
    ("Steel", "Metals", 7850, 210),
    ("Titanium", "Metals", 4500, 116),
    ("Copper", "Metals", 8960, 120),
    ("Nickel", "Metals", 8900, 200),
    ("Zinc", "Metals", 7140, 108),
    ("Magnesium", "Metals", 1740, 45),
    ("Brass", "Metals", 8500, 100),
    ("Bronze", "Metals", 8800, 110),
    ("Tungsten", "Metals", 19300, 411),
    ("Cast Iron", "Metals", 7200, 100),
    ("Stainless Steel", "Metals", 8000, 193),
    ("Inconel", "Metals", 8440, 205),
    ("Tin", "Metals", 7300, 50),
    ("Polyethylene", "Polymers", 950, 0.8),
    ("Polypropylene", "Polymers", 905, 1.5),
    ("PVC", "Polymers", 1400, 3.0),
    ("Nylon", "Polymers", 1140, 2.8),
    ("Polycarbonate", "Polymers", 1200, 2.4),
    ("ABS", "Polymers", 1050, 2.3),
    ("PMMA", "Polymers", 1180, 3.0),
    ("PET", "Polymers", 1380, 2.8),
    ("Polystyrene", "Polymers", 1050, 3.2),
    ("PTFE", "Polymers", 2180, 0.5),
    ("Epoxy", "Polymers", 1200, 3.0),
    ("Polyurethane", "Polymers", 1200, 1.2),
    ("Alumina", "Ceramics", 3950, 370),
    ("Silicon Carbide", "Ceramics", 3150, 410),
    ("Zirconia", "Ceramics", 6050, 205),
    ("Silicon Nitride", "Ceramics", 3200, 310),
    ("Glass", "Ceramics", 2500, 70),
    ("Porcelain", "Ceramics", 2400, 70),
    ("Boron Carbide", "Ceramics", 2520, 460),
    ("Titanium Carbide", "Ceramics", 4900, 450),
    ("Silica", "Ceramics", 2200, 72),
    ("Magnesia", "Ceramics", 3580, 300),
    ("CFRP", "Composites", 1550, 70),
    ("GFRP", "Composites", 1900, 25),
    ("Kevlar Composite", "Composites", 1380, 40),
    ("Boron-Epoxy", "Composites", 2000, 210),
    ("Glass-Mat Composite", "Composites", 1700, 12),
    ("Metal Matrix", "Composites", 2900, 110),
    ("Ceramic Matrix", "Composites", 2500, 230),
    ("Carbon-Carbon", "Composites", 1800, 60),
    ("Basalt Fiber", "Composites", 1900, 45),
    ("Natural Rubber", "Elastomers", 920, 0.0015),
    ("Silicone", "Elastomers", 1100, 0.005),
    ("Neoprene", "Elastomers", 1230, 0.003),
    ("Butyl Rubber", "Elastomers", 920, 0.0010),
    ("EPDM", "Elastomers", 860, 0.004),
    ("Nitrile Rubber", "Elastomers", 1000, 0.0045),
    ("Polyisoprene", "Elastomers", 930, 0.0013),
    ("SBR", "Elastomers", 940, 0.0025),
    ("Polyurethane Foam", "Foams", 60, 0.01),
    ("Polystyrene Foam", "Foams", 30, 0.012),
    ("PVC Foam", "Foams", 130, 0.1),
    ("Metal Foam", "Foams", 400, 1.0),
    ("Cork", "Foams", 160, 0.02),
    ("Ceramic Foam", "Foams", 300, 0.5),
    ("Phenolic Foam", "Foams", 100, 0.03),
    ("Melamine Foam", "Foams", 11, 0.001),
]
df = pd.DataFrame(handbook, columns=[MATERIAL, FAMILY, DENSITY, MODULUS])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
density_f, modulus_f, family_f = DENSITY.translate(ESCAPE), MODULUS.translate(ESCAPE), FAMILY.translate(ESCAPE)
families = df[FAMILY].unique().tolist()
family_counts = df[FAMILY].value_counts()

# Axis domains: a little outside the data in log space
x_domain = [df[DENSITY].min() / 2, df[DENSITY].max() * 1.8]
y_domain = [df[MODULUS].min() / 4, df[MODULUS].max() * 4]

# Convex-hull envelope per family in log space, pushed outward from the centroid so that every
# point sits inside; straight edges keep the points enclosed
envelope_rows = []
label_rows = []
for family in families:
    group = df[df[FAMILY] == family].dropna(subset=[DENSITY, MODULUS])
    pts = np.log10(group[[DENSITY, MODULUS]].to_numpy(dtype=float))
    centroid = pts.mean(axis=0)
    hull_pts = pts[ConvexHull(pts).vertices]
    hull_pts = hull_pts[np.argsort(np.arctan2(hull_pts[:, 1] - centroid[1], hull_pts[:, 0] - centroid[0]))]
    offsets = hull_pts - centroid
    padded = hull_pts + HULL_PAD * offsets / np.hypot(offsets[:, 0], offsets[:, 1])[:, None]
    fill_alpha = 0.10 + 0.10 * family_counts[family] / family_counts.max()
    for order, (xi, yi) in enumerate(np.vstack([padded, padded[:1]])):
        envelope_rows.append(
            {FAMILY: family, DENSITY: 10**xi, MODULUS: 10**yi, "order": order, "fill_alpha": fill_alpha}
        )

    # Family label: at the centroid's density, just outside the envelope edge above or below it
    edge_a, edge_b = padded, np.roll(padded, -1, axis=0)
    spans = (np.minimum(edge_a[:, 0], edge_b[:, 0]) <= centroid[0]) & (
        centroid[0] <= np.maximum(edge_a[:, 0], edge_b[:, 0])
    )
    t = (centroid[0] - edge_a[spans, 0]) / np.where(
        edge_b[spans, 0] == edge_a[spans, 0], 1, edge_b[spans, 0] - edge_a[spans, 0]
    )
    crossings = edge_a[spans, 1] + t * (edge_b[spans, 1] - edge_a[spans, 1])
    pick = LABEL_EDGE.get(family, -1)
    label_rows.append(
        {FAMILY: family, DENSITY: 10 ** centroid[0], MODULUS: 10 ** np.sort(crossings)[pick], "side": SIDE_NAME[pick]}
    )
df_envelope = pd.DataFrame(envelope_rows)
df_labels = pd.DataFrame(label_rows)

# Guide lines of constant E/rho: modulus [GPa] = index * density [kg/m³] / 1000, straight on log-log axes
guide_x = np.geomspace(x_domain[0], x_domain[1], 2)
guide_rows = [
    {DENSITY: d, MODULUS: index * d / 1000, "guide": f"E/ρ = {index:g}"} for index in GUIDE_INDICES for d in guide_x
]
df_guides = pd.DataFrame(guide_rows)
df_guides = df_guides[(df_guides[MODULUS] >= y_domain[0]) & (df_guides[MODULUS] <= y_domain[1])]
label_density = np.exp(np.log(x_domain[1]) - 0.12 * np.log(x_domain[1] / x_domain[0]))
df_guide_labels = pd.DataFrame(
    [
        {DENSITY: label_density, MODULUS: index * label_density / 1000, "guide": f"E/ρ = {index:g}"}
        for index in GUIDE_INDICES
    ]
)
# On-screen slope of a unit-slope log-log line: decades per pixel differ between the axes (approximate view box)
view_w, view_h = 680, 330
slope = (view_h / np.log10(y_domain[1] / y_domain[0])) / (view_w / np.log10(x_domain[1] / x_domain[0]))
guide_angle = 360 - float(np.degrees(np.arctan(slope)))  # Vega angles run clockwise within 0-360

# Scales
color_scale = alt.Scale(domain=families, range=IMPRINT_PALETTE)
x_scale = alt.Scale(type="log", domain=x_domain)
y_scale = alt.Scale(type="log", domain=y_domain)

highlight = alt.selection_point(fields=[FAMILY], on="pointerover", empty=False)

# Envelope regions
envelopes = (
    alt.Chart(df_envelope)
    .mark_line(filled=True, strokeWidth=1.5, interpolate="linear-closed")
    .encode(
        x=alt.X(density_f, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_f, type="quantitative", scale=y_scale),
        color=alt.Color(family_f, type="nominal", scale=color_scale, legend=None),
        fill=alt.Fill(family_f, type="nominal", scale=color_scale, legend=None),
        fillOpacity=alt.FillOpacity("fill_alpha", type="quantitative", legend=None),
        strokeOpacity=alt.value(0.5),
        order=alt.Order("order", type="ordinal"),
        detail=alt.Detail(family_f, type="nominal"),
    )
)

# Scatter points with interactive hover highlight
points = (
    alt.Chart(df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(density_f, type="quantitative", scale=x_scale, title=DENSITY),
        y=alt.Y(modulus_f, type="quantitative", scale=y_scale, title=MODULUS),
        color=alt.Color(
            family_f,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(title=FAMILY, orient="right", symbolOpacity=0.85),
        ),
        size=alt.condition(highlight, alt.value(120), alt.value(70)),
        opacity=alt.condition(highlight, alt.value(1.0), alt.value(0.85)),
        tooltip=[
            alt.Tooltip(MATERIAL.translate(ESCAPE), title=MATERIAL),
            alt.Tooltip(family_f, title=FAMILY),
            alt.Tooltip(density_f, title=DENSITY, format=",.0f"),
            alt.Tooltip(modulus_f, title=MODULUS, format=".3f"),
        ],
    )
    .add_params(highlight)
)

# Family labels, set on the page just outside each envelope edge
label_layers = [
    alt.Chart(df_labels[df_labels["side"] == side])
    .mark_text(fontSize=13, fontWeight="bold", font=FONT, baseline=baseline, dy=dy)
    .encode(
        x=alt.X(density_f, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_f, type="quantitative", scale=y_scale),
        text=alt.Text(family_f, type="nominal"),
        color=alt.Color(family_f, type="nominal", scale=color_scale, legend=None),
    )
    for side, baseline, dy in [("above", "bottom", -5), ("below", "top", 5)]
]

guides = (
    alt.Chart(df_guides)
    .mark_line(strokeDash=[6, 4], strokeWidth=1.3, opacity=0.5)
    .encode(
        x=alt.X(density_f, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_f, type="quantitative", scale=y_scale),
        detail=alt.Detail("guide", type="nominal"),
        color=alt.value(INK_MUTED),
    )
)

guide_labels = (
    alt.Chart(df_guide_labels)
    .mark_text(fontSize=11, fontStyle="italic", font=FONT, opacity=0.85, angle=guide_angle, dy=-9)
    .encode(
        x=alt.X(density_f, type="quantitative", scale=x_scale),
        y=alt.Y(modulus_f, type="quantitative", scale=y_scale),
        text=alt.Text("guide", type="nominal"),
        color=alt.value(INK_SOFT),
    )
)

chart = (
    alt.layer(envelopes, guides, guide_labels, points, *label_layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "scatter-ashby-material · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight=500,
            font=FONT,
            color=INK,
            subtitle="Young’s modulus vs density: material families for stiff, lightweight design",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitleFont=FONT,
        ),
    )
    .resolve_scale(color="shared", fill="independent")
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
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
        titleFontSize=11,
        labelFontSize=11,
        titleFont=FONT,
        labelFont=FONT,
        symbolSize=110,
        padding=10,
        offset=8,
        cornerRadius=4,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit to the canvas without cropping: a no-op for a chart that already lands on 3200 x 1800
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")

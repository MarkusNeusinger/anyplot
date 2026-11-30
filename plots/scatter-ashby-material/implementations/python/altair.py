"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import importlib
import os
import sys

from PIL import Image


# Drop script directory from sys.path so the `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
ConvexHull = importlib.import_module("scipy.spatial").ConvexHull

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

# Constants
HULL_PAD = 0.22  # envelope padding beyond the outermost points, in decades
GUIDE_RATIOS = [0.01, 0.1]  # constant E/rho performance indices (modulus in GPa per density in 1000 kg/m³)

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)
families = {
    "Metals": {
        "density": (2700, 8900),
        "modulus": (45, 400),
        "materials": [
            "Aluminum",
            "Steel",
            "Titanium",
            "Copper",
            "Nickel",
            "Zinc",
            "Magnesium",
            "Brass",
            "Bronze",
            "Tungsten",
            "Cast Iron",
            "Stainless Steel",
            "Inconel",
            "Tin",
        ],
    },
    "Polymers": {
        "density": (900, 1500),
        "modulus": (0.2, 4.0),
        "materials": [
            "Polyethylene",
            "Polypropylene",
            "PVC",
            "Nylon",
            "Polycarbonate",
            "ABS",
            "PMMA",
            "PET",
            "Polystyrene",
            "PTFE",
            "Epoxy",
            "Polyurethane",
        ],
    },
    "Ceramics": {
        "density": (2200, 4500),
        "modulus": (200, 450),
        "materials": [
            "Alumina",
            "Silicon Carbide",
            "Zirconia",
            "Silicon Nitride",
            "Glass",
            "Porcelain",
            "Boron Carbide",
            "Tungsten Carbide",
            "Silica",
            "Magnesia",
        ],
    },
    "Composites": {
        "density": (1400, 2200),
        "modulus": (15, 200),
        "materials": [
            "CFRP",
            "GFRP",
            "Kevlar Composite",
            "Boron-Epoxy",
            "Wood-Polymer",
            "Metal Matrix",
            "Ceramic Matrix",
            "Carbon-Carbon",
            "Basalt Fiber",
        ],
    },
    "Elastomers": {
        "density": (900, 1300),
        "modulus": (0.001, 0.1),
        "materials": [
            "Natural Rubber",
            "Silicone",
            "Neoprene",
            "Butyl Rubber",
            "EPDM",
            "Nitrile Rubber",
            "Polyisoprene",
            "SBR",
        ],
    },
    "Foams": {
        "density": (20, 500),
        "modulus": (0.001, 1.0),
        "materials": [
            "Polyurethane Foam",
            "Polystyrene Foam",
            "PVC Foam",
            "Metal Foam",
            "Cork",
            "Ceramic Foam",
            "Phenolic Foam",
            "Melamine Foam",
        ],
    },
}
rows = []
for family, props in families.items():
    d_lo, d_hi = props["density"]
    m_lo, m_hi = props["modulus"]
    for mat in props["materials"]:
        density = 10 ** np.random.uniform(np.log10(d_lo), np.log10(d_hi))
        modulus = 10 ** np.random.uniform(np.log10(m_lo), np.log10(m_hi))
        rows.append({MATERIAL: mat, FAMILY: family, DENSITY: round(density, 1), MODULUS: round(modulus, 4)})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FAMILY_F, DENSITY_F, MODULUS_F, MATERIAL_F = (c.translate(ESCAPE) for c in (FAMILY, DENSITY, MODULUS, MATERIAL))
family_order = list(df[FAMILY].dropna().unique())
family_sizes = df[FAMILY].value_counts()

# Padded convex-hull envelope per family, built in log space
envelope_rows = []
label_rows = []
for family in family_order:
    group = df[df[FAMILY] == family].dropna(subset=[DENSITY, MODULUS])
    pts = np.log10(group[[DENSITY, MODULUS]].to_numpy())
    cx, cy = pts.mean(axis=0)
    hull_pts = pts[ConvexHull(pts).vertices] if len(pts) >= 3 else pts
    hull_pts = hull_pts[np.argsort(np.arctan2(hull_pts[:, 1] - cy, hull_pts[:, 0] - cx))]
    dist = np.maximum(np.hypot(hull_pts[:, 0] - cx, hull_pts[:, 1] - cy), 1e-6)
    padded = hull_pts + HULL_PAD * (hull_pts - [cx, cy]) / dist[:, None]
    padded = np.vstack([padded, padded[:1]])  # close polygon
    fill_alpha = 0.10 + 0.10 * family_sizes[family] / family_sizes.max()
    for i, (xi, yi) in enumerate(padded):
        envelope_rows.append(
            {FAMILY: family, DENSITY: 10**xi, MODULUS: 10**yi, "pt_order": i, "fill_alpha": round(fill_alpha, 3)}
        )
    # Label sits just above the envelope's top edge, right-aligned at the envelope's right end
    label_rows.append({FAMILY: family, DENSITY: 10 ** padded[:, 0].max(), MODULUS: 10 ** padded[:, 1].max()})
df_envelope = pd.DataFrame(envelope_rows)
df_labels = pd.DataFrame(label_rows)

# Axis domains: a little beyond the envelopes
x_scale = alt.Scale(type="log", domain=[df_envelope[DENSITY].min() / 1.6, df_envelope[DENSITY].max() * 2.2])
y_scale = alt.Scale(type="log", domain=[df_envelope[MODULUS].min() / 2, df_envelope[MODULUS].max() * 2.5])
x_lo, x_hi = x_scale.domain
color_scale = alt.Scale(domain=family_order, range=IMPRINT_PALETTE)

highlight = alt.selection_point(fields=[FAMILY], on="pointerover", empty=False)

envelopes = (
    alt.Chart(df_envelope)
    .mark_line(filled=True, strokeWidth=1.5, interpolate="basis-closed")
    .encode(
        x=alt.X(DENSITY_F, type="quantitative", scale=x_scale),
        y=alt.Y(MODULUS_F, type="quantitative", scale=y_scale),
        color=alt.Color(FAMILY_F, type="nominal", scale=color_scale, legend=None),
        fill=alt.Fill(FAMILY_F, type="nominal", scale=color_scale, legend=None),
        fillOpacity="fill_alpha:Q",
        strokeOpacity=alt.value(0.45),
        order="pt_order:O",
        detail=alt.Detail(FAMILY_F, type="nominal"),
    )
)

points = (
    alt.Chart(df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(DENSITY_F, type="quantitative", scale=x_scale, title=DENSITY),
        y=alt.Y(MODULUS_F, type="quantitative", scale=y_scale, title=MODULUS),
        color=alt.Color(
            FAMILY_F,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(title=FAMILY, orient="right", symbolOpacity=0.85),
        ),
        size=alt.condition(highlight, alt.value(120), alt.value(80)),
        opacity=alt.condition(highlight, alt.value(0.95), alt.value(0.75)),
        tooltip=[
            alt.Tooltip(MATERIAL_F, type="nominal", title=MATERIAL),
            alt.Tooltip(FAMILY_F, type="nominal", title=FAMILY),
            alt.Tooltip(DENSITY_F, type="quantitative", title=DENSITY, format=",.0f"),
            alt.Tooltip(MODULUS_F, type="quantitative", title=MODULUS, format=".3f"),
        ],
    )
    .add_params(highlight)
)

# Family labels in the family color over a page-colored halo layer so they stay readable over fills
label_enc = {
    "x": alt.X(DENSITY_F, type="quantitative", scale=x_scale),
    "y": alt.Y(MODULUS_F, type="quantitative", scale=y_scale),
    "text": alt.Text(FAMILY_F, type="nominal"),
}
label_mark = {"fontSize": 12, "fontWeight": "bold", "font": FONT, "dy": -9, "align": "right", "dx": -8}
label_halo = (
    alt.Chart(df_labels)
    .mark_text(**label_mark, stroke=PAGE_BG, strokeWidth=4, strokeOpacity=0.85, color=PAGE_BG)
    .encode(**label_enc)
)
labels = (
    alt.Chart(df_labels)
    .mark_text(**label_mark)
    .encode(**label_enc, color=alt.Color(FAMILY_F, type="nominal", scale=color_scale, legend=None))
)

# Performance-index guide lines: modulus = ratio * density / 1000 is a straight line on log-log axes
guide_densities = np.logspace(np.log10(x_lo), np.log10(x_hi), 50)
guide_rows = []
for ratio in GUIDE_RATIOS:
    for d in guide_densities:
        m = ratio * d / 1000
        guide_rows.append({DENSITY: d, MODULUS: m, "guide": f"E/ρ = {ratio:g}"})
df_guides = pd.DataFrame(guide_rows)
df_guide_labels = (
    df_guides.assign(gap=(df_guides[DENSITY] - x_hi / 1.4).abs())
    .sort_values("gap")
    .groupby("guide", sort=False)
    .head(1)
)

guides = (
    alt.Chart(df_guides)
    .mark_line(strokeDash=[6, 4], strokeWidth=1.3, opacity=0.4, clip=True)
    .encode(
        x=alt.X(DENSITY_F, type="quantitative", scale=x_scale),
        y=alt.Y(MODULUS_F, type="quantitative", scale=y_scale),
        detail=alt.Detail("guide:N"),
        color=alt.value(INK_MUTED),
    )
)
guide_labels = (
    alt.Chart(df_guide_labels)
    .mark_text(fontSize=10, fontStyle="italic", font=FONT, opacity=0.75, angle=328, dy=-12, clip=True)
    .encode(
        x=alt.X(DENSITY_F, type="quantitative", scale=x_scale),
        y=alt.Y(MODULUS_F, type="quantitative", scale=y_scale),
        text=alt.Text("guide:N", type="nominal"),
        color=alt.value(INK_SOFT),
    )
)

chart = (
    alt.layer(envelopes, guides, guide_labels, points, label_halo, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            "scatter-ashby-material · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight=500,
            font=FONT,
            color=INK,
            subtitle="Young’s modulus vs density — material family selection guide",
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
        labelFont=FONT,
        titleFont=FONT,
        symbolSize=100,
        padding=10,
        offset=8,
        cornerRadius=4,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")

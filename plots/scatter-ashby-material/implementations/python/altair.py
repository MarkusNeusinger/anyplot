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

# Imprint palette: all eight positions, one per family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"

# Constants
HULL_PAD = 0.22  # envelope padding around the hull, in decades
LABEL_SIDE = {  # family: (envelope vertex, log10 shift x, log10 shift y) of its label
    "Metals": ("right", 0.12, 0.0),
    "Ceramics": ("top", -0.2, 0.0),
    "Composites": ("left", -0.2, 0.0),
}
GUIDE_INDICES = [0.01, 0.1]  # constant E/rho (GPa per kg/m³ x 1000) guide lines

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Handbook values: (material, family, density kg/m³, Young's modulus GPa)
materials = [
    ("Aluminum", "Metals", 2700, 69),
    ("Steel", "Metals", 7850, 200),
    ("Titanium", "Metals", 4500, 116),
    ("Copper", "Metals", 8960, 120),
    ("Nickel", "Metals", 8900, 200),
    ("Zinc", "Metals", 7140, 108),
    ("Magnesium", "Metals", 1740, 45),
    ("Brass", "Metals", 8500, 100),
    ("Bronze", "Metals", 8800, 110),
    ("Tungsten", "Metals", 19300, 411),
    ("Cast Iron", "Metals", 7200, 110),
    ("Stainless Steel", "Metals", 8000, 193),
    ("Inconel", "Metals", 8190, 205),
    ("Tin", "Metals", 7300, 50),
    ("Polyethylene", "Polymers", 950, 0.8),
    ("Polypropylene", "Polymers", 900, 1.5),
    ("PVC", "Polymers", 1400, 3.0),
    ("Nylon", "Polymers", 1140, 2.7),
    ("Polycarbonate", "Polymers", 1200, 2.4),
    ("ABS", "Polymers", 1050, 2.3),
    ("PMMA", "Polymers", 1180, 3.0),
    ("PET", "Polymers", 1380, 2.8),
    ("Polystyrene", "Polymers", 1050, 3.2),
    ("PTFE", "Polymers", 2200, 0.5),
    ("Epoxy", "Polymers", 1200, 3.0),
    ("Polyurethane", "Polymers", 1200, 1.0),
    ("Alumina", "Ceramics", 3950, 370),
    ("Silicon Carbide", "Ceramics", 3200, 410),
    ("Zirconia", "Ceramics", 6000, 205),
    ("Silicon Nitride", "Ceramics", 3200, 310),
    ("Glass", "Ceramics", 2500, 70),
    ("Porcelain", "Ceramics", 2400, 70),
    ("Boron Carbide", "Ceramics", 2520, 450),
    ("Tungsten Carbide", "Ceramics", 15600, 600),
    ("Silica", "Ceramics", 2200, 72),
    ("Magnesia", "Ceramics", 3580, 300),
    ("CFRP", "Composites", 1600, 70),
    ("GFRP", "Composites", 1900, 40),
    ("Kevlar Composite", "Composites", 1380, 40),
    ("Boron-Epoxy", "Composites", 2000, 210),
    ("Wood-Polymer", "Composites", 1200, 5),
    ("Metal Matrix", "Composites", 2900, 100),
    ("Ceramic Matrix", "Composites", 2700, 200),
    ("Carbon-Carbon", "Composites", 1800, 100),
    ("Basalt Fiber", "Composites", 1900, 30),
    ("Natural Rubber", "Elastomers", 920, 0.001),
    ("Silicone", "Elastomers", 1100, 0.005),
    ("Neoprene", "Elastomers", 1230, 0.004),
    ("Butyl Rubber", "Elastomers", 920, 0.002),
    ("EPDM", "Elastomers", 860, 0.005),
    ("Nitrile Rubber", "Elastomers", 1000, 0.004),
    ("Polyisoprene", "Elastomers", 930, 0.002),
    ("SBR", "Elastomers", 940, 0.003),
    ("Polyurethane Foam", "Foams", 50, 0.02),
    ("Polystyrene Foam", "Foams", 30, 0.003),
    ("PVC Foam", "Foams", 100, 0.06),
    ("Metal Foam", "Foams", 400, 0.4),
    ("Cork", "Foams", 170, 0.02),
    ("Ceramic Foam", "Foams", 300, 0.5),
    ("Phenolic Foam", "Foams", 40, 0.02),
    ("Melamine Foam", "Foams", 15, 0.01),
]
df = pd.DataFrame(materials, columns=[MATERIAL, FAMILY, DENSITY, MODULUS])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
df = df.dropna(subset=[DENSITY, MODULUS])  # a missing value draws no mark
family_order = list(df[FAMILY].unique())
family_sizes = df[FAMILY].value_counts()
max_size = family_sizes.max()

# Padded convex-hull envelope per family in log space
envelope_rows = []
label_rows = []
for family in family_order:
    group = df[df[FAMILY] == family]
    pts = np.column_stack([np.log10(group[DENSITY].to_numpy()), np.log10(group[MODULUS].to_numpy())])
    cx, cy = pts.mean(axis=0)
    hull_pts = pts[ConvexHull(pts).vertices] if len(pts) >= 3 else pts
    hull_pts = hull_pts[np.argsort(np.arctan2(hull_pts[:, 1] - cy, hull_pts[:, 0] - cx))]
    vec = hull_pts - np.array([cx, cy])
    dist = np.maximum(np.hypot(vec[:, 0], vec[:, 1]), 1e-6)[:, None]
    padded = hull_pts + HULL_PAD * vec / dist
    padded = np.vstack([padded, padded[:1]])
    fill_alpha = 0.10 + 0.10 * family_sizes[family] / max_size
    for i, (xi, yi) in enumerate(padded):
        envelope_rows.append(
            {FAMILY: family, DENSITY: 10**xi, MODULUS: 10**yi, "pt_order": i, "fill_alpha": round(fill_alpha, 3)}
        )
    # Label sits beside an envelope vertex, on the page surface, never over another family's points
    side, shift_x, shift_y = LABEL_SIDE.get(family, ("top", 0.0, 0.0))
    anchor = padded[
        {"top": np.argmax(padded[:, 1]), "left": np.argmin(padded[:, 0]), "right": np.argmax(padded[:, 0])}[side]
    ]
    label_rows.append({FAMILY: family, DENSITY: 10 ** (anchor[0] + shift_x), MODULUS: 10 ** (anchor[1] + shift_y)})
df_envelope = pd.DataFrame(envelope_rows)
df_labels = pd.DataFrame(label_rows)

# Axis domains from the envelopes, a little outside their extent
x_scale = alt.Scale(type="log", domain=[df_envelope[DENSITY].min() * 0.8, df_envelope[DENSITY].max() * 1.7])
y_scale = alt.Scale(type="log", domain=[df_envelope[MODULUS].min() * 0.7, df_envelope[MODULUS].max() * 1.8])
x_lo, x_hi = x_scale.domain
y_lo, y_hi = y_scale.domain
color_scale = alt.Scale(domain=family_order, range=IMPRINT_PALETTE)

X_FIELD, Y_FIELD, F_FIELD = DENSITY.translate(ESCAPE), MODULUS.translate(ESCAPE), FAMILY.translate(ESCAPE)
highlight = alt.selection_point(fields=[FAMILY], on="pointerover", empty=False)

envelopes = (
    alt.Chart(df_envelope)
    .mark_line(filled=True, strokeWidth=1.5, interpolate="basis-closed")
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=x_scale, title=DENSITY),
        y=alt.Y(Y_FIELD, type="quantitative", scale=y_scale, title=MODULUS),
        color=alt.Color(F_FIELD, type="nominal", scale=color_scale, legend=None),
        fill=alt.Fill(F_FIELD, type="nominal", scale=color_scale, legend=None),
        fillOpacity="fill_alpha:Q",
        strokeOpacity=alt.value(0.45),
        order="pt_order:O",
        detail=alt.Detail(F_FIELD, type="nominal"),
    )
)

points = (
    alt.Chart(df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=x_scale, title=DENSITY),
        y=alt.Y(Y_FIELD, type="quantitative", scale=y_scale, title=MODULUS),
        color=alt.Color(
            F_FIELD,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title=FAMILY, titleFontSize=10, labelFontSize=10, symbolSize=100, orient="right", symbolOpacity=0.85
            ),
        ),
        size=alt.condition(highlight, alt.value(120), alt.value(80)),
        opacity=alt.condition(highlight, alt.value(0.95), alt.value(0.75)),
        tooltip=[
            alt.Tooltip(MATERIAL, title=MATERIAL),
            alt.Tooltip(F_FIELD, type="nominal", title=FAMILY),
            alt.Tooltip(X_FIELD, type="quantitative", title=DENSITY, format=",.0f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title=MODULUS, format=".3f"),
        ],
    )
    .add_params(highlight)
)

# Family labels above their envelope, with a page-colored halo behind the family-colored text
label_base = alt.Chart(df_labels).mark_text(fontSize=12, fontWeight="bold", font=FONT, dy=-9)
label_enc = {
    "x": alt.X(X_FIELD, type="quantitative", scale=x_scale),
    "y": alt.Y(Y_FIELD, type="quantitative", scale=y_scale),
    "text": alt.Text(F_FIELD, type="nominal"),
}
label_halo = label_base.mark_text(
    fontSize=12, fontWeight="bold", font=FONT, dy=-9, stroke=PAGE_BG, strokeWidth=4, strokeOpacity=0.9
).encode(**label_enc, color=alt.value(PAGE_BG))
labels = label_base.encode(**label_enc, color=alt.Color(F_FIELD, type="nominal", scale=color_scale, legend=None))

# Guide lines of constant E/rho: straight and parallel on log-log axes
guide_d = np.logspace(np.log10(x_lo), np.log10(x_hi), 50)
guide_rows = []
for ratio in GUIDE_INDICES:
    modulus = ratio * guide_d / 1000
    keep = (modulus >= y_lo) & (modulus <= y_hi)
    guide_rows += [
        {DENSITY: d, MODULUS: m, "guide": f"E/ρ = {ratio:g}"} for d, m in zip(guide_d[keep], modulus[keep], strict=True)
    ]
df_guides = pd.DataFrame(guide_rows, columns=[DENSITY, MODULUS, "guide"])

guides = (
    alt.Chart(df_guides)
    .mark_line(strokeDash=[6, 4], strokeWidth=1.3, opacity=0.4)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=x_scale),
        y=alt.Y(Y_FIELD, type="quantitative", scale=y_scale),
        detail=alt.Detail("guide", type="nominal"),
        color=alt.value(INK_MUTED),
    )
)

# Each guide is labeled where it leaves the chart at the right edge
guide_label_rows = []
for guide, part in df_guides.groupby("guide"):
    end = part.sort_values(DENSITY).iloc[-1]
    guide_label_rows.append({DENSITY: end[DENSITY] * 0.8, MODULUS: end[MODULUS] * 0.8, "guide": guide})
df_guide_labels = pd.DataFrame(guide_label_rows)

guide_labels = (
    alt.Chart(df_guide_labels)
    .mark_text(fontSize=10, fontStyle="italic", font=FONT, opacity=0.8, angle=328, dy=-10, align="right")
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=x_scale),
        y=alt.Y(Y_FIELD, type="quantitative", scale=y_scale),
        text=alt.Text("guide", type="nominal"),
        color=alt.value(INK_SOFT),
    )
)

title_str = "scatter-ashby-material · python · altair · anyplot.ai"

chart = (
    alt.layer(envelopes, guides, guide_labels, points, label_halo, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            fontWeight=500,
            font=FONT,
            color=INK,
            subtitle="Young’s modulus vs density — material family selection guide",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitleFont=FONT,
        ),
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

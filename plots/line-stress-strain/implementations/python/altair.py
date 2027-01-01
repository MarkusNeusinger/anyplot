"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 (brand green) is the curve; 2, 4, 5 mark yield, UTS and fracture
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
OFFSET = 0.002  # the 0.2 % offset of the yield definition, in strain

# Columns: set these to your table's column names
STRAIN = "Engineering strain"  # role: strain
STRESS = "Engineering stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test: elastic -> yield plateau -> strain hardening -> necking -> fracture
rng = np.random.default_rng(42)
youngs_modulus = 210000  # MPa
yield_strength = 250  # MPa
ultimate_strength = 400  # MPa
uts_strain = 0.22
fracture_strain = 0.35
yield_end_strain = 0.02
elastic_strain = np.linspace(0, yield_strength / youngs_modulus, 60)
plateau_strain = np.linspace(elastic_strain[-1], yield_end_strain, 20)
hardening_strain = np.linspace(yield_end_strain, uts_strain, 120)
necking_strain = np.linspace(uts_strain, fracture_strain, 80)
t_hard = (hardening_strain - yield_end_strain) / (uts_strain - yield_end_strain)
t_neck = (necking_strain - uts_strain) / (fracture_strain - uts_strain)
stress_elastic = youngs_modulus * elastic_strain
stress_plateau = yield_strength + rng.normal(0, 1.5, 20)
stress_hardening = yield_strength + (ultimate_strength - yield_strength) * (1 - (1 - t_hard) ** 2)
stress_necking = ultimate_strength - (ultimate_strength - 280) * t_neck**1.5
df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain, hardening_strain, necking_strain]),
        STRESS: np.concatenate(
            [
                stress_elastic,
                stress_plateau,
                stress_hardening + rng.normal(0, 1.5, 120),
                stress_necking + rng.normal(0, 1.5, 80),
            ]
        ),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
strain, stress = df[STRAIN].to_numpy(), df[STRESS].to_numpy()
x_max, y_max = np.nanmax(strain), np.nanmax(stress)

# Elastic modulus: least-squares slope through the origin over the rows below 40 % of the peak stress
elastic = strain[: int(np.argmax(stress > 0.4 * y_max))]
modulus = float(np.sum(elastic * stress[: len(elastic)]) / np.sum(elastic**2))

# Yield: first row where the curve falls onto the line shifted by OFFSET
yield_idx = int(np.argmax(stress <= modulus * (strain - OFFSET)))
uts_idx = int(np.nanargmax(stress))
fracture_idx = len(df) - 1
yield_stress = stress[yield_idx]

key_points_df = pd.DataFrame(
    {
        STRAIN: strain[[yield_idx, uts_idx, fracture_idx]],
        STRESS: stress[[yield_idx, uts_idx, fracture_idx]],
        "Point": ["Yield point", "UTS", "Fracture"],
    }
)
point_scale = alt.Scale(
    domain=["Yield point", "UTS", "Fracture"], range=[IMPRINT_PALETTE[1], IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]]
)

# Labels, displaced from the crowded elastic zone, with leader lines to their points
label_df = pd.DataFrame(
    {
        STRAIN: [0.14 * x_max, strain[uts_idx] + 0.1 * x_max, strain[fracture_idx] - 0.01 * x_max],
        STRESS: [yield_stress + 0.33 * y_max, stress[uts_idx] + 0.05 * y_max, stress[fracture_idx] + 0.09 * y_max],
        "text": ["Yield point\n(0.2% offset)", f"UTS ({stress[uts_idx]:.0f} MPa)", "Fracture"],
        "Point": key_points_df["Point"],
    }
)
connector_df = pd.DataFrame(
    {
        STRAIN: [strain[yield_idx], 0.14 * x_max, strain[uts_idx], strain[uts_idx] + 0.055 * x_max],
        STRESS: [yield_stress, yield_stress + 0.26 * y_max, stress[uts_idx], stress[uts_idx] + 0.035 * y_max],
        "group": [0, 0, 1, 1],
    }
)

# 0.2 % offset line (parallel to the elastic slope) and the visible slope line of the modulus
offset_top = 1.12 * yield_stress
offset_df = pd.DataFrame({STRAIN: [OFFSET, OFFSET + offset_top / modulus], STRESS: [0.0, offset_top]})
slope_top = 0.75 * yield_stress
slope_df = pd.DataFrame({STRAIN: [0.0, slope_top / modulus], STRESS: [0.0, slope_top]})
modulus_conn_df = pd.DataFrame(
    {STRAIN: [0.5 * slope_top / modulus, 0.075 * x_max], STRESS: [0.5 * slope_top, 0.24 * y_max]}
)
modulus_label = pd.DataFrame({STRAIN: [0.08 * x_max], STRESS: [0.24 * y_max], "text": [f"E = {modulus:,.0f} MPa"]})
offset_label = pd.DataFrame({STRAIN: [OFFSET + 0.03 * x_max], STRESS: [0.05 * y_max], "text": ["0.2% offset"]})

# Region labels and separators
region_y = 1.13 * y_max
region_df = pd.DataFrame(
    {
        STRAIN: [(strain[yield_idx] + strain[uts_idx]) / 2, (strain[uts_idx] + x_max) / 2],
        STRESS: [region_y] * 2,
        "text": ["Strain hardening", "Necking"],
    }
)
# The elastic label sits beside the elastic segment, which hugs the stress axis
elastic_label = pd.DataFrame({STRAIN: [0.0], STRESS: [0.45 * y_max], "text": ["Elastic"]})
region_sep_df = pd.DataFrame(
    {STRAIN: [strain[uts_idx]] * 2, STRESS: [region_y - 0.04 * y_max, region_y + 0.04 * y_max]}
)

x_scale = alt.Scale(domain=[-0.015 * x_max, 1.04 * x_max], nice=False)
y_scale = alt.Scale(domain=[-0.03 * y_max, 1.17 * y_max], nice=False)
x_enc = alt.X(STRAIN.translate(ESCAPE), type="quantitative", scale=x_scale, title=STRAIN)
y_enc = alt.Y(STRESS.translate(ESCAPE), type="quantitative", scale=y_scale, title=STRESS)

title_str = "line-stress-strain · python · altair · anyplot.ai"
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[STRAIN], empty=False)

curve = (
    alt.Chart(df)
    .mark_line(strokeWidth=3.5, color=BRAND, strokeJoin="round")
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(STRAIN.translate(ESCAPE), title=STRAIN, format=".4f"),
            alt.Tooltip(STRESS.translate(ESCAPE), title=STRESS, format=".1f"),
        ],
    )
)
slope_line = alt.Chart(slope_df).mark_line(strokeWidth=3, strokeDash=[12, 4], color=BRAND).encode(x=x_enc, y=y_enc)
offset_line = (
    alt.Chart(offset_df).mark_line(strokeWidth=2.5, strokeDash=[8, 6], color=INK_SOFT).encode(x=x_enc, y=y_enc)
)
connectors = (
    alt.Chart(connector_df)
    .mark_line(strokeWidth=1.2, strokeDash=[3, 3], color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, detail="group:N")
)
modulus_conn = (
    alt.Chart(modulus_conn_df).mark_line(strokeWidth=1.2, strokeDash=[3, 3], color=BRAND).encode(x=x_enc, y=y_enc)
)
points = (
    alt.Chart(key_points_df)
    .mark_point(filled=True, size=300, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color("Point:N", scale=point_scale, legend=None),
        opacity=alt.condition(nearest, alt.value(1.0), alt.value(0.9)),
        # The nearest-point overlay reads a nominal tooltip field as undefined, so only numeric fields go here
        tooltip=[
            alt.Tooltip(STRAIN.translate(ESCAPE), title=STRAIN, format=".4f"),
            alt.Tooltip(STRESS.translate(ESCAPE), title=STRESS, format=".1f"),
        ],
    )
    .add_params(nearest)
)
point_labels = (
    alt.Chart(label_df)
    .mark_text(fontSize=13, fontWeight="bold", lineBreak="\n")
    .encode(x=x_enc, y=y_enc, text="text:N", color=alt.Color("Point:N", scale=point_scale, legend=None))
)
region_text = (
    alt.Chart(region_df)
    .mark_text(fontSize=13, fontStyle="italic", fontWeight=500, color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, text="text:N")
)
region_seps = (
    alt.Chart(region_sep_df).mark_line(strokeWidth=1, strokeDash=[4, 3], color=INK_MUTED).encode(x=x_enc, y=y_enc)
)
elastic_text = (
    alt.Chart(elastic_label)
    .mark_text(fontSize=13, align="left", dx=16, fontStyle="italic", fontWeight=500, color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, text="text:N")
)
modulus_text = (
    alt.Chart(modulus_label)
    .mark_text(fontSize=13, align="left", dx=4, fontWeight="bold", color=BRAND)
    .encode(x=x_enc, y=y_enc, text="text:N")
)
offset_text = (
    alt.Chart(offset_label)
    .mark_text(fontSize=12, align="left", fontStyle="italic", color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text="text:N")
)

chart = (
    alt.layer(
        curve,
        slope_line,
        offset_line,
        connectors,
        modulus_conn,
        points,
        point_labels,
        region_seps,
        region_text,
        elastic_text,
        modulus_text,
        offset_text,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            subtitle="Engineering stress-strain response: elastic, strain hardening and necking regions",
            subtitleFontSize=12,
            subtitleColor=INK_MUTED,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .interactive()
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

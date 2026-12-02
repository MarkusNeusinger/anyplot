"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: curve green first; red marks the activation barrier (semantic), blue the enthalpy change
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CURVE_COLOR = IMPRINT_PALETTE[0]
DH_COLOR = IMPRINT_PALETTE[2]
EA_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
REACTION_COORDINATE = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
reactant_level, transition_level, product_level = 50.0, 120.0, 20.0
progress = np.linspace(0, 1, 300)
peak_pos, sigma = 0.40, 0.11
step = 1 / (1 + np.exp(-14 * (progress - 0.55)))
step_at_peak = 1 / (1 + np.exp(-14 * (peak_pos - 0.55)))
baseline = reactant_level + (product_level - reactant_level) * step
bump = (transition_level - reactant_level - (product_level - reactant_level) * step_at_peak) * np.exp(
    -((progress - peak_pos) ** 2) / (2 * sigma**2)
)
df = pd.DataFrame({REACTION_COORDINATE: progress, ENERGY: baseline + bump})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD, Y_FIELD = REACTION_COORDINATE.translate(ESCAPE), ENERGY.translate(ESCAPE)

x_min, x_max = df[REACTION_COORDINATE].min(), df[REACTION_COORDINATE].max()
x_span = x_max - x_min
e_min, e_max = df[ENERGY].min(), df[ENERGY].max()
e_span = e_max - e_min

reactant = df[ENERGY].iloc[0]
product = df[ENERGY].iloc[-1]
peak = e_max
peak_x = df[REACTION_COORDINATE].iloc[int(df[ENERGY].idxmax())]
ea_value = peak - reactant
dh_value = product - reactant

ea_x = x_min + 0.16 * x_span
dh_x = x_min + 0.82 * x_span

x_scale = alt.Scale(domain=[x_min - 0.04 * x_span, x_max + 0.06 * x_span], nice=False)
y_scale = alt.Scale(domain=[e_min - 0.2 * e_span, e_max + 0.12 * e_span])


def xy(x, y, **extra):
    return alt.Chart(pd.DataFrame({REACTION_COORDINATE: x, ENERGY: y, **extra}))


def enc(**extra):
    return {
        "x": alt.X(X_FIELD, type="quantitative", scale=x_scale, title=REACTION_COORDINATE),
        "y": alt.Y(Y_FIELD, type="quantitative", scale=y_scale, title=ENERGY),
        **extra,
    }


# Energy curve
curve = (
    alt.Chart(df)
    .mark_line(strokeWidth=4, color=CURVE_COLOR)
    .encode(
        **enc(
            tooltip=[
                alt.Tooltip(X_FIELD, type="quantitative", title=REACTION_COORDINATE, format=".2f"),
                alt.Tooltip(Y_FIELD, type="quantitative", title=ENERGY, format=".1f"),
            ]
        )
    )
)

# Dashed reference lines at the reactant, transition-state and product levels, reaching the arrows they serve
hlines = (
    xy(
        [x_min, ea_x, x_min + 0.72 * x_span, dh_x, ea_x, peak_x + 0.06 * x_span, x_min + 0.68 * x_span, x_max],
        [reactant, reactant, reactant, reactant, peak, peak, product, product],
        group=["reactant"] * 2 + ["reactant-right"] * 2 + ["ts"] * 2 + ["product"] * 2,
    )
    .mark_line(strokeWidth=1.2, strokeDash=[8, 6], color=INK_SOFT, opacity=0.45)
    .encode(**enc(detail=alt.Detail("group", type="nominal")))
)


# Double-headed arrow: a line plus a triangle at each end
def arrow(x, low, high, color):
    line = xy([x, x], [low, high]).mark_line(strokeWidth=2.5, color=color).encode(**enc())
    heads = (
        xy([x, x], [high, low], head=["triangle-up", "triangle-down"])
        .mark_point(filled=True, size=170, color=color, opacity=1)
        .encode(
            **enc(
                shape=alt.Shape(
                    "head",
                    type="nominal",
                    scale=alt.Scale(domain=["triangle-up", "triangle-down"], range=["triangle-up", "triangle-down"]),
                    legend=None,
                )
            )
        )
    )
    return line + heads


ea_arrow = arrow(ea_x, reactant, peak, EA_COLOR)
dh_arrow = arrow(dh_x, product, reactant, DH_COLOR)

# Species labels next to the part of the curve they name
species_labels = (
    xy(
        [x_min + 0.07 * x_span, peak_x, x_min + 0.93 * x_span],
        [reactant - 0.09 * e_span, peak + 0.05 * e_span, product - 0.09 * e_span],
        label=["Reactants", "Transition State ‡", "Products"],
    )
    .mark_text(fontSize=15, fontWeight="bold", color=INK)
    .encode(**enc(text=alt.Text("label", type="nominal")))
)

# Arrow value labels, in the color of their arrow
arrow_labels = (
    xy(
        [ea_x - 0.17 * x_span, dh_x + 0.04 * x_span],
        [(reactant + peak) / 2, (reactant + product) / 2],
        label=[f"Ea = {ea_value:.0f} kJ/mol", f"ΔH = {dh_value:.0f} kJ/mol".replace("-", "−")],
        tone=[EA_COLOR, DH_COLOR],
    )
    .mark_text(fontSize=13, fontWeight="bold", align="left")
    .encode(**enc(text=alt.Text("label", type="nominal"), color=alt.Color("tone", type="nominal", scale=None)))
)

# Energy level values, muted and italic, beside their dashed lines
energy_values = (
    xy(
        [x_min + 0.02 * x_span, x_min + 0.97 * x_span, peak_x + 0.14 * x_span],
        [reactant + 0.06 * e_span, product + 0.06 * e_span, peak],
        label=[f"{reactant:.0f} kJ/mol", f"{product:.0f} kJ/mol", f"{peak:.0f} kJ/mol"],
    )
    .mark_text(fontSize=12, fontStyle="italic", color=INK_MUTED)
    .encode(**enc(text=alt.Text("label", type="nominal")))
)

chart = (
    alt.layer(hlines, curve, ea_arrow, dh_arrow, species_labels, arrow_labels, energy_values)
    .properties(
        background=PAGE_BG,
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(
            "line-reaction-coordinate · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="Exothermic Reaction · Single-Step Energy Profile",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        tickSize=4,
        titlePadding=10,
        grid=False,
    )
    .configure_title(color=INK)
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

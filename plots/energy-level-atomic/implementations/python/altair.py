""" anyplot.ai
energy-level-atomic: Atomic Energy Level Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
HC_EV_NM = 1239.84  # h*c in eV·nm: wavelength of a transition = HC_EV_NM / energy gap

SERIES_NAMES = ["Lyman (UV)", "Balmer (Visible)", "Paschen (IR)"]  # series ending on level 1, 2, 3

# Columns: set these to your table's column names
LEVEL = "Level"  # role: level
ENERGY = "Energy (eV)"  # role: energy
TRANSITION_TO = "Transition to"  # role: transition_to
WAVELENGTH = "Wavelength (nm)"  # role: wavelength

# Data: replace this block with your own table, for example df = pd.read_csv("levels.csv")
# Hydrogen atom: E_n = -13.6 / n² eV, plus the ionization limit n = ∞ at 0 eV.
hydrogen_levels = pd.DataFrame(
    {LEVEL: [f"n = {n}" for n in range(1, 7)] + ["n = ∞"], ENERGY: [-13.6 / n**2 for n in range(1, 7)] + [0.0]}
)
# Emission lines: the Lyman, Balmer and Paschen series end on level 1, 2 and 3, each from the three levels above it
emission_lines = pd.DataFrame(
    [
        (f"n = {up}", f"n = {low}", HC_EV_NM / (-13.6 / up**2 - -13.6 / low**2))
        for low in range(1, 4)
        for up in range(low + 1, low + 4)
    ],
    columns=[LEVEL, TRANSITION_TO, WAVELENGTH],
)
# One row per level, repeated once per transition that starts at it; empty where none does
df = hydrogen_levels.merge(emission_lines, on=LEVEL, how="left")

# Plot: reads only df and the constants above
# A level's rows repeat once per transition, so the level lines take one row per level
levels = df.drop_duplicates(LEVEL, ignore_index=True)
energy_of = dict(zip(levels[LEVEL], levels[ENERGY], strict=True))
ionization = levels[ENERGY].idxmax()

# One arrow per row whose transition_to names a level, from the row's level to that one
arrows = df[df[TRANSITION_TO].isin(levels[LEVEL])].copy()
arrows["y_from"] = arrows[LEVEL].map(energy_of)
arrows["y_to"] = arrows[TRANSITION_TO].map(energy_of)
arrows["emission"] = arrows["y_to"] < arrows["y_from"]
arrows["y_upper"] = np.maximum(arrows["y_from"], arrows["y_to"])
arrows["y_lower"] = np.minimum(arrows["y_from"], arrows["y_to"])
# A spectral series is named by the lower level of its transitions, counted up from the lowest level
series_name = {
    level: SERIES_NAMES[k] if k < len(SERIES_NAMES) else f"{level} series"
    for k, level in enumerate(levels.sort_values(ENERGY)[LEVEL])
}
arrows["series"] = arrows[TRANSITION_TO].where(arrows["emission"], arrows[LEVEL]).map(series_name)
arrows = arrows.sort_values("y_lower", kind="stable", ignore_index=True)
series_order = list(arrows["series"].unique())
series_scale = alt.Scale(domain=series_order, range=IMPRINT_PALETTE)

# Schematic layout: horizontal position carries no data
X_START, X_END = 1.5, 9.0
line_df = pd.DataFrame(
    {
        "label": levels[LEVEL],
        "energy": levels[ENERGY],
        "x_start": X_START,
        # Alternate the line ends of the converging upper levels so their labels stay apart
        "x_end": [X_END - 1.0 if (i >= 3 and i % 2 == 1) else X_END for i in range(len(levels))],
        "is_limit": levels.index == ionization,
    }
)

# One arrow per transition, spread left to right in series order with a gap between series
series_index = arrows["series"].map({s: k for k, s in enumerate(series_order)})
arrow_df = pd.DataFrame(
    {
        "x": 2.5 + 0.55 * pd.RangeIndex(len(arrows)) + 0.4 * series_index,
        "y_upper": arrows["y_upper"],
        "y_lower": arrows["y_lower"],
        "y_head": arrows["y_to"],
        "head": np.where(arrows["emission"], "triangle-down", "triangle-up"),
        "series": arrows["series"],
        "transition": arrows[LEVEL] + " → " + arrows[TRANSITION_TO],
    }
)
# Label anchor 35% up the arrow on the symlog scale (constant=1), clear of the level lines between the ends
symlog = arrow_df[["y_upper", "y_lower"]].apply(lambda y: np.sign(y) * np.log1p(y.abs()))
mid = symlog["y_lower"] + 0.35 * (symlog["y_upper"] - symlog["y_lower"])
arrow_df["y_mid"] = np.sign(mid) * np.expm1(mid.abs())
arrow_df["wavelength"] = arrows[WAVELENGTH]
# A transition without a wavelength keeps its arrow and gets no label
arrow_df["wl_label"] = arrow_df["wavelength"].map(lambda w: f"{w:.0f} nm", na_action="ignore")
# Wavelength labels sit just right of their arrow; on a short arrow (on the symlog axis) they hang below its head
arrow_df["x_label"] = arrow_df["x"] + 0.22
arrow_df["is_short"] = (arrow_df["y_upper"] - arrow_df["y_lower"]) < 0.5 * levels[ENERGY].abs().max() / 4

# Symlog scale spreads the converging upper levels and compresses the n=1 to n=2 gap
y_scale = alt.Scale(type="symlog", constant=1, domain=[levels[ENERGY].min() * 1.1, levels[ENERGY].max() + 0.3])
y_axis = alt.Axis(
    titleFontSize=14, labelFontSize=11, titlePadding=10, values=levels[ENERGY].tolist(), format=".2f", gridOpacity=0.12
)
x_scale = alt.Scale(domain=[X_START - 0.3, X_END + 1.0])

# Layer 1: energy levels, thin so the colored arrows read as the primary story
energy_lines = (
    alt.Chart(line_df[~line_df["is_limit"]])
    .mark_rule(strokeWidth=1.5, color=INK_SOFT)
    .encode(
        x=alt.X("x_start:Q", scale=x_scale, axis=None),
        x2="x_end:Q",
        y=alt.Y("energy:Q", title=ENERGY, scale=y_scale, axis=y_axis),
        tooltip=[alt.Tooltip("label:N", title=LEVEL), alt.Tooltip("energy:Q", title=ENERGY, format=".2f")],
    )
)

# Layer 2: ionization limit, dashed
ion_line = (
    alt.Chart(line_df[line_df["is_limit"]])
    .mark_rule(strokeWidth=1.5, strokeDash=[8, 5], color=INK_SOFT)
    .encode(x="x_start:Q", x2="x_end:Q", y="energy:Q")
)

# Layer 3: level labels at the line ends
level_labels = (
    alt.Chart(line_df)
    .mark_text(align="left", baseline="middle", fontSize=12, dx=8, fontWeight="bold", color=INK)
    .encode(x="x_end:Q", y="energy:Q", text="label:N")
)

# Layer 4: arrow shafts
arrow_shafts = (
    alt.Chart(arrow_df)
    .mark_rule(strokeWidth=3.0, opacity=0.9)
    .encode(
        x="x:Q",
        y="y_upper:Q",
        y2="y_lower:Q",
        color=alt.Color(
            "series:N",
            scale=series_scale,
            legend=alt.Legend(
                title="Spectral series",
                orient="top-left",
                offset=5,
                padding=10,
                titleFontSize=11,
                labelFontSize=11,
                symbolSize=150,
            ),
        ),
        tooltip=["transition:N", "series:N", alt.Tooltip("wl_label:N", title="Wavelength")],
    )
)

# Layer 5: arrowheads on the target level, pointing down for emission and up for absorption
arrowheads = (
    alt.Chart(arrow_df)
    .mark_point(filled=True, size=200, opacity=0.9)
    .encode(
        x="x:Q",
        y="y_head:Q",
        shape=alt.Shape("head:N", scale=None),
        color=alt.Color("series:N", scale=series_scale, legend=None),
    )
)

# Layer 6: wavelength labels beside each arrow
wl_style = {"fontSize": 10, "angle": 90, "color": INK_MUTED, "fontStyle": "italic"}
wl_beside = (
    alt.Chart(arrow_df[~arrow_df["is_short"]])
    .mark_text(**wl_style)
    .encode(x="x_label:Q", y="y_mid:Q", text="wl_label:N")
)
wl_below = (
    alt.Chart(arrow_df[arrow_df["is_short"]])
    .mark_text(align="left", dx=16, **wl_style)
    .encode(x="x_label:Q", y="y_lower:Q", text="wl_label:N")
)

chart = (
    alt.layer(energy_lines, ion_line, level_labels, arrow_shafts, arrowheads, wl_beside, wl_below)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "energy-level-atomic · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="Hydrogen atom emission lines · energy levels: −13.6/n² eV",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.12, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

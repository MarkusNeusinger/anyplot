""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: demand and supply take the first two positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def money(value):
    """Dollar amount with three significant digits and a word for its size."""
    for size, word in ((1e9, " billion"), (1e6, " million"), (1e3, " thousand")):
        if abs(value) >= size:
            return f"${value / size:#.3g}{word}"
    return f"${value:#.3g}"


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Container volume (TEU per week)"  # role: quantity
PRICE = "Freight rate (dollars per TEU)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("freight_market.csv")
volume = np.linspace(0, 14000, 150)
thousand_teu = volume / 1000
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: volume, PRICE: 4000 - 230 * thousand_teu}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: volume, PRICE: 500 + 12 * thousand_teu**2}),
        pd.DataFrame({CURVE: "Supply (port congestion)", QUANTITY: volume, PRICE: 900 + 12 * thousand_teu**2}),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
Q_FIELD, P_FIELD, C_FIELD = (name.translate(ESCAPE) for name in (QUANTITY, PRICE, CURVE))

curves = df.dropna(subset=[CURVE, QUANTITY, PRICE]).sort_values(QUANTITY, kind="stable")
names = list(curves[CURVE].unique())
slopes = {name: np.polyfit(rows[QUANTITY], rows[PRICE], 1)[0] for name, rows in curves.groupby(CURVE, sort=False)}
demand = next((n for n in names if slopes[n] < 0), None)
supply = next((n for n in names if slopes[n] > 0), None)

# Each further curve is a shift of the original with the same slope sign and keeps its color
parent = {n: demand if slopes[n] < 0 else supply for n in names}
originals = [n for n in names if n in (demand, supply)] + [n for n in names if parent[n] is None]
parent.update({n: n for n in originals})
color_of = {n: IMPRINT_PALETTE[i] for i, n in enumerate(originals)}
curves = curves.assign(shifted=[parent[n] != n for n in curves[CURVE]])


def crossing(falling, rising):
    """Interpolated crossing of two curves drawn on the same quantities, or None."""
    table = curves.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=True)[[falling, rising]].dropna()
    q, gap = table.index.to_numpy(float), (table[falling] - table[rising]).to_numpy()
    hits = np.flatnonzero((gap[:-1] >= 0) & (gap[1:] < 0))
    if not len(hits):
        return None
    i = hits[0]
    t = gap[i] / (gap[i] - gap[i + 1])
    return q[i] + t * (q[i + 1] - q[i]), table[falling].iloc[i] + t * (
        table[falling].iloc[i + 1] - table[falling].iloc[i]
    )


q_max = curves[QUANTITY].max()
p_max = curves[PRICE].max()
x_scale = alt.Scale(domain=[0, q_max * 1.3], nice=False, zero=True)
y_scale = alt.Scale(domain=[0, p_max * 1.08], nice=False, zero=True)
x_enc = alt.X(Q_FIELD, type="quantitative", title=QUANTITY, scale=x_scale, axis=alt.Axis(format=",.0f"))
y_enc = alt.Y(P_FIELD, type="quantitative", title=PRICE, scale=y_scale, axis=alt.Axis(format="$,.0f"))
colors = alt.Scale(domain=names, range=[color_of[parent[n]] for n in names])

lines = (
    alt.Chart(curves)
    .mark_line(strokeWidth=3.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(C_FIELD, type="nominal", scale=colors, legend=None),
        strokeDash=alt.StrokeDash(
            "shifted", type="nominal", scale=alt.Scale(domain=[False, True], range=[[1, 0], [10, 6]]), legend=None
        ),
        detail=alt.Detail(C_FIELD, type="nominal"),
        tooltip=[
            alt.Tooltip(C_FIELD, title=CURVE),
            alt.Tooltip(Q_FIELD, title=QUANTITY, format=",.0f"),
            alt.Tooltip(P_FIELD, title=PRICE, format="$,.0f"),
        ],
    )
)

# Direct labels at the right end of every curve
ends = curves.groupby(CURVE, sort=False).tail(1)
end_labels = (
    alt.Chart(ends)
    .mark_text(align="left", baseline="middle", dx=10, fontSize=13, fontWeight="bold")
    .encode(
        x=x_enc,
        y=y_enc,
        text=alt.Text(C_FIELD, type="nominal"),
        color=alt.Color(C_FIELD, type="nominal", scale=colors, legend=None),
    )
)

layers = [lines, end_labels]
equilibrium = crossing(demand, supply) if demand and supply else None
if equilibrium:
    q_eq, p_eq = equilibrium

    # Surplus areas between each original curve and the equilibrium price, from the price axis to q_eq
    for name, top_is_curve in ((demand, True), (supply, False)):
        rows = curves[curves[CURVE] == name]
        rows = pd.concat([rows[rows[QUANTITY] < q_eq], pd.DataFrame({QUANTITY: [q_eq], PRICE: [p_eq]})])
        area = np.trapezoid(rows[PRICE] - p_eq, rows[QUANTITY]) * (1 if top_is_curve else -1)
        layers.append(
            alt.Chart(rows)
            .mark_area(color=color_of[name], opacity=0.28, interpolate="linear")
            .encode(x=x_enc, y=y_enc, y2=alt.datum(p_eq))
        )
        label_p = p_eq + (rows[PRICE].iloc[0] - p_eq) * 0.2
        title = "Consumer surplus" if top_is_curve else "Producer surplus"
        layers.append(
            alt.Chart(pd.DataFrame({QUANTITY: [0], PRICE: [label_p]}))
            .mark_text(align="left", dx=18, fontSize=14, color=INK, lineBreak="\n", lineHeight=19, fontWeight="bold")
            .encode(x=x_enc, y=y_enc, text=alt.datum(f"{title}\n{money(area)} per week"))
        )

    # Dashed guides from the equilibrium to both axes
    guide = {"color": INK_SOFT, "strokeDash": [6, 4], "strokeWidth": 1.8}
    layers += [
        alt.Chart().mark_rule(**guide).encode(x=alt.datum(q_eq), y=alt.datum(0), y2=alt.datum(p_eq)),
        alt.Chart().mark_rule(**guide).encode(x=alt.datum(0), x2=alt.datum(q_eq), y=alt.datum(p_eq)),
    ]

    # Equilibrium marker, labelled at the foot of its quantity guide
    eq_text = f"Equilibrium\n{q_eq:,.0f} TEU per week at ${p_eq:,.0f} per TEU"
    layers += [
        alt.Chart(pd.DataFrame({QUANTITY: [q_eq], PRICE: [p_eq]}))
        .mark_point(shape="circle", size=280, filled=True, color=INK, opacity=1)
        .encode(x=x_enc, y=y_enc),
        alt.Chart(pd.DataFrame({QUANTITY: [q_eq], PRICE: [0]}))
        .mark_text(
            align="left", baseline="bottom", dx=12, dy=-30, fontSize=13, color=INK, lineBreak="\n", lineHeight=18
        )
        .encode(x=x_enc, y=y_enc, text=alt.datum(eq_text)),
    ]

    # Each shifted curve: a hollow marker on its crossing with the other original, labelled above via a leader
    for name in names:
        if parent[name] != name and parent[name] in (demand, supply):
            other = supply if parent[name] == demand else demand
            shift = crossing(name, other) if parent[name] == demand else crossing(other, name)
            if shift:
                q_s, p_s = shift
                p_label = p_s + (p_max * 1.08 - p_s) * 0.6
                shift_text = f"{name}\n{q_s:,.0f} TEU per week at ${p_s:,.0f} per TEU"
                layers += [
                    alt.Chart()
                    .mark_rule(color=INK_SOFT, strokeWidth=1.5)
                    .encode(x=alt.datum(q_s), y=alt.datum(p_s), y2=alt.datum(p_label)),
                    alt.Chart(pd.DataFrame({QUANTITY: [q_s], PRICE: [p_s]}))
                    .mark_point(
                        shape="circle",
                        size=280,
                        filled=False,
                        fill=PAGE_BG,
                        fillOpacity=1,
                        stroke=INK,
                        strokeWidth=3,
                        opacity=1,
                    )
                    .encode(x=x_enc, y=y_enc),
                    alt.Chart(pd.DataFrame({QUANTITY: [q_s], PRICE: [p_label]}))
                    .mark_text(
                        align="right",
                        baseline="bottom",
                        dx=2,
                        dy=-20,
                        fontSize=13,
                        color=INK,
                        lineBreak="\n",
                        lineHeight=18,
                    )
                    .encode(x=x_enc, y=y_enc, text=alt.datum(shift_text)),
                ]

title = "Container Freight Market · line-supply-demand · python · altair · anyplot.ai"
chart = (
    alt.layer(*layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * 67 / len(title)), fontWeight=600, anchor="start"),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        ticks=False,
        grid=False,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
        titleFontWeight="normal",
        labelPadding=6,
    )
    .configure_axisY(grid=True, gridColor=INK, gridOpacity=0.12)
    .configure_title(color=INK)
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

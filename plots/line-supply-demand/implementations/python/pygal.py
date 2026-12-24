"""anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: demand takes position 1, supply position 2
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")


# Constants
def nice_step(span, ticks):
    """A 1-2-5 tick step that gives about `ticks` ticks over `span`."""
    raw = span / ticks
    magnitude = 10 ** math.floor(math.log10(raw))
    return next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw)


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand tonnes per month)"  # role: quantity
PRICE = "Price (dollars per tonne)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("sea_salt_market.csv")
# Sea salt from solar evaporation ponds: a rainy summer slows evaporation and lifts the supply curve
quantity = np.linspace(0, 60, 151)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: quantity, PRICE: 96 - 2.2 * quantity + 0.012 * quantity**2}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: quantity, PRICE: 12 + 0.6 * quantity + 0.01 * quantity**2}),
        pd.DataFrame(
            {CURVE: "Supply after a rainy summer", QUANTITY: quantity, PRICE: 42 + 0.6 * quantity + 0.01 * quantity**2}
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
curves = [c for c in df[CURVE].dropna().drop_duplicates() if c in table.columns]
lines = {c: table[c].dropna() for c in curves}
falls = {c: len(lines[c]) > 1 and lines[c].iloc[0] > lines[c].iloc[-1] for c in curves}
demand = next((c for c in curves if falls[c]), None)
supply = next((c for c in curves if not falls[c]), None)
shifted = [c for c in curves if c not in (demand, supply)]
unit_q = QUANTITY.split("(")[-1].rstrip(")") if "(" in QUANTITY else QUANTITY
unit_p = PRICE.split("(")[-1].rstrip(")") if "(" in PRICE else PRICE


def crossing(falling, rising):
    """Quantity and price where a falling and a rising curve cross, interpolated between rows; None if they don't."""
    if falling is None or rising is None:
        return None
    pair = table[[falling, rising]].dropna()
    q, d, s = pair.index.to_numpy(float), pair[falling].to_numpy(), pair[rising].to_numpy()
    gap = d - s
    hits = np.flatnonzero((gap[:-1] >= 0) & (gap[1:] <= 0))
    if len(hits) == 0:
        return None
    i = int(hits[0])
    t = gap[i] / (gap[i] - gap[i + 1]) if gap[i] != gap[i + 1] else 0.0
    return q[i] + t * (q[i + 1] - q[i]), d[i] + t * (d[i + 1] - d[i])


# Axis ranges and label offsets in data units
q_max = float(table.index.max())
p_top = float(np.nanmax(table.to_numpy())) * 1.12
dq, dp = q_max / 60, p_top / 60

# Series in drawing order: (title, points, options, color); text anchors sit left above their label
series, markers, annotations = [], [], []
for curve, color in ((demand, IMPRINT_PALETTE[0]), (supply, IMPRINT_PALETTE[1])):
    if curve is not None:
        line = lines[curve]
        series.append((curve, list(zip(line.index, line, strict=True)), {"stroke_style": {"width": 9}}, color))
if demand is not None:
    annotations.append({"value": (0.4 * dq, lines[demand].iloc[0] + 7 * dp), "label": demand})
if supply is not None:
    annotations.append({"value": (q_max - 5.5 * dq, lines[supply].iloc[-1] + 3.3 * dp), "label": supply})

equilibrium = crossing(demand, supply)
if equilibrium is not None:
    eq_q, eq_p = equilibrium
    # Surplus areas: rows left of the equilibrium, closed along the price guide
    left = table[table.index < eq_q]
    cs_q = np.append(left[demand].dropna().index.to_numpy(float), eq_q)
    cs_p = np.append(left[demand].dropna().to_numpy(), eq_p)
    ps_q = np.append(left[supply].dropna().index.to_numpy(float), eq_q)
    ps_p = np.append(left[supply].dropna().to_numpy(), eq_p)
    consumer_surplus = np.trapezoid(cs_p - eq_p, cs_q)
    producer_surplus = np.trapezoid(eq_p - ps_p, ps_q)
    fill = {"fill": True, "stroke_style": {"width": 0}}
    series[:0] = [
        ("Consumer surplus", [(0.0, eq_p), *zip(cs_q, cs_p, strict=True), (0.0, eq_p)], fill, IMPRINT_PALETTE[0]),
        ("Producer surplus", [(0.0, eq_p), *zip(ps_q, ps_p, strict=True), (0.0, eq_p)], fill, IMPRINT_PALETTE[1]),
    ]
    guides = {"stroke_style": {"width": 4, "dasharray": "18, 14"}}
    series.append(("Equilibrium guides", [(0.0, eq_p), (eq_q, eq_p), (eq_q, 0.0)], guides, INK))
    markers.append({"value": (eq_q, eq_p), "label": ""})
    # Text sits about 1.4 dp below its anchor and the price grid has a line every 25, so each
    # block is placed between grid lines
    annotations += [
        {"value": (eq_q - 3.6 * dq, eq_p + 6.9 * dp), "label": "Equilibrium"},
        {"value": (eq_q / 12, eq_p + 15.6 * dp), "label": "Consumer surplus"},
        {"value": (eq_q / 12, eq_p + 13.5 * dp), "label": f"${consumer_surplus:,.0f}k per month"},
        {"value": (eq_q / 10, eq_p - 1.6 * dp), "label": "Producer surplus"},
        {"value": (eq_q / 10, eq_p - 3.7 * dp), "label": f"${producer_surplus:,.0f}k per month"},
        {"value": (0.36 * eq_q, eq_p + 3.6 * dp), "label": f"Price {eq_p:.1f} {unit_p}"},
        {"value": (eq_q + 0.2 * dq, 5 * dp), "label": f"Quantity {eq_q:.1f} {unit_q}"},
    ]

for curve in shifted:
    line = lines[curve]
    color = IMPRINT_PALETTE[0] if falls[curve] else IMPRINT_PALETTE[1]
    dashed = {"stroke_style": {"width": 7, "dasharray": "34, 20"}}
    series.append((curve, list(zip(line.index, line, strict=True)), dashed, color))
    annotations.append({"value": (q_max - 20 * dq, line.iloc[-1] + 2.8 * dp), "label": curve})
    shift = crossing(curve, supply) if falls[curve] else crossing(demand, curve)
    if shift is not None:
        sq, sp = shift
        # Hollow dot (ink ring, page-colored core) on a short leader to its label
        series.append(("Leader", [(sq, sp + 1.2 * dp), (sq, sp + 8.8 * dp)], {"stroke_style": {"width": 3}}, INK))
        ring = [{"value": (sq, sp), "label": ""}]
        series.append(("New equilibrium ring", ring, {"stroke": False, "show_dots": True, "dots_size": 20}, INK))
        series.append(("New equilibrium core", ring, {"stroke": False, "show_dots": True, "dots_size": 11}, PAGE_BG))
        annotations += [
            {"value": (sq + 0.4 * dq, sp + 16.1 * dp), "label": "New equilibrium"},
            {"value": (sq + 0.4 * dq, sp + 13.9 * dp), "label": f"{sq:.1f} {unit_q}"},
            {"value": (sq + 0.4 * dq, sp + 11.6 * dp), "label": f"at {sp:.1f} {unit_p}"},
        ]

series.append(("Equilibrium", markers, {"stroke": False, "show_dots": True, "dots_size": 20}, INK))
series.append(("Labels", annotations, {"stroke": False, "show_dots": True, "dots_size": 0}, INK))

# Style: one color per series, in the order they are added
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(color for *_, color in series),
    value_colors=tuple(INK for _ in series),
    opacity=".26",
    opacity_hover=".38",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_label_font_size=42,
    tooltip_font_size=36,
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width="inherit",  # each series sets its own width through stroke_style
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="Sea Salt Market · line-supply-demand · python · pygal · anyplot.ai",
    x_title=QUANTITY,
    y_title=PRICE,
    show_legend=False,
    print_labels=True,
    xrange=(0, q_max),
    range=(0, p_top),
    include_x_axis=True,
    show_x_guides=False,
    show_y_guides=True,
    allow_interruptions=True,
    margin_bottom=40,
    margin_right=80,
    spacing=30,
)
chart.x_labels = list(np.arange(0, q_max * 1.0001, nice_step(q_max, 8)))
chart.y_labels = list(np.arange(0, p_top, nice_step(p_top, 6)))
for title, points, options, _ in series:
    chart.add(
        title,
        points,
        fill=options.get("fill", False),
        stroke=options.get("stroke", True),
        show_dots=options.get("show_dots", False),
        dots_size=options.get("dots_size", 3),
        stroke_style=options.get("stroke_style"),
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())

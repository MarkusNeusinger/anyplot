""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os
import re

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: demand takes position 1, supply position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AREA_UNIT = "thousand $ per month"  # price unit (dollars per m³) × quantity unit (thousand m³ per month)

# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand m³ per month)"  # role: quantity
PRICE = "Price (dollars per m³)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("concrete_market.csv")
q = np.linspace(0, 60, 121)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: q, PRICE: 190 - 3.2 * q + 0.012 * q**2}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: q, PRICE: 35 + 1.2 * q + 0.008 * q**2}),
        pd.DataFrame({CURVE: "Demand in a housing boom", QUANTITY: q, PRICE: 215 - 3.2 * q + 0.012 * q**2}),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
curves = list(dict.fromkeys(df[CURVE].dropna()))
wide = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
slopes = {c: np.polyfit(wide[c].dropna().index, wide[c].dropna(), 1)[0] if wide[c].count() > 1 else 0.0 for c in curves}
demand = min(curves, key=slopes.get)
supply = max((c for c in curves if c != demand), key=slopes.get, default=demand)
shifted = [c for c in curves if c not in (demand, supply)]
falling = [demand] + [c for c in shifted if slopes[c] < 0]
rising = [c for c in curves if c not in falling]
partner = {c: (supply if c in falling else demand) for c in shifted}


def crossing(curve_a, curve_b):
    """Quantity and price where two curves meet, interpolated between rows (nearest approach if they never cross)."""
    a, b = wide[curve_a].dropna(), wide[curve_b].dropna()
    qs, ps = a.index.to_numpy(), a.to_numpy()
    gap = ps - np.interp(qs, b.index.to_numpy(), b.to_numpy())
    flips = np.flatnonzero(np.diff(np.sign(gap)) != 0)
    if len(flips) == 0:
        k = int(np.argmin(np.abs(gap)))
        return qs[k], ps[k]
    k = int(flips[0])
    t = gap[k] / (gap[k] - gap[k + 1])
    return qs[k] + t * (qs[k + 1] - qs[k]), ps[k] + t * (ps[k + 1] - ps[k])


qe, pe = crossing(demand, supply)

# Surplus areas: the curves clipped at the equilibrium quantity, the crossing itself added as the last row
left = wide[[demand, supply]].dropna()
left = left[left.index < qe]
area_q = np.append(left.index.to_numpy(), qe)
area_d = np.append(left[demand].to_numpy(), pe)
area_s = np.append(left[supply].to_numpy(), pe)
consumer = np.trapezoid(area_d - pe, area_q)
producer = np.trapezoid(pe - area_s, area_q)
areas = pd.DataFrame({QUANTITY: area_q, "demand": area_d, "supply": area_s, "price": pe})

unit_q = re.search(r"\((.*)\)", QUANTITY)
unit_p = re.search(r"\((.*)\)", PRICE)
unit_q = unit_q.group(1) if unit_q else ""
unit_p = unit_p.group(1) if unit_p else ""

colors = dict.fromkeys(falling, IMPRINT_PALETTE[0])
colors.update(dict.fromkeys(rising, IMPRINT_PALETTE[1]))
linetypes = {c: ("dashed" if c in shifted else "solid") for c in curves}

q_max = df[QUANTITY].max()
p_max = df[PRICE].max()

# Curve names at the right end of each curve
ends = df.loc[df.groupby(CURVE, sort=False)[QUANTITY].idxmax()]

# Equilibria of the shifted curves with the other original curve
shift_points = pd.DataFrame([(c, *crossing(c, partner[c])) for c in shifted], columns=[CURVE, QUANTITY, PRICE])

equilibrium = pd.DataFrame({QUANTITY: [qe], PRICE: [pe]})
guides = pd.DataFrame({"x": [qe, 0], "y": [pe, pe], "xend": [qe, qe], "yend": [0, pe]})

title = "Ready-Mix Concrete Market · line-supply-demand · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_ribbon(aes(x=QUANTITY, ymin="price", ymax="demand"), data=areas, fill=colors[demand], alpha=0.22, size=0)
    + geom_ribbon(aes(x=QUANTITY, ymin="supply", ymax="price"), data=areas, fill=colors[supply], alpha=0.28, size=0)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=guides, color=INK_SOFT, linetype="dashed", size=0.7
    )
    + geom_line(aes(x=QUANTITY, y=PRICE, color=CURVE, linetype=CURVE), data=df, size=1.6)
    + geom_point(aes(x=QUANTITY, y=PRICE), data=equilibrium, color=INK, fill=PAGE_BG, shape=21, size=5, stroke=1.6)
    + geom_text(
        aes(x=QUANTITY, y=PRICE, label=CURVE, color=CURVE),
        data=ends,
        hjust=0,
        nudge_x=q_max * 0.015,
        size=6,
        fontface="bold",
    )
    + geom_text(
        x=qe + q_max * 0.025,
        y=pe * 0.55,
        label=f"Equilibrium\n{qe:.1f} {unit_q}\nat {pe:.1f} {unit_p}",
        hjust=0,
        vjust=1,
        size=5.5,
        color=INK,
        fontface="bold",
    )
    + geom_text(
        x=qe * 0.3,
        y=pe + (area_d[0] - pe) * 0.3,
        label=f"Consumer surplus\n{consumer:,.0f} {AREA_UNIT}",
        size=5.5,
        color=INK,
    )
    + geom_text(
        x=qe * 0.3,
        y=pe - (pe - area_s[0]) * 0.32,
        label=f"Producer surplus\n{producer:,.0f} {AREA_UNIT}",
        size=5.5,
        color=INK,
    )
    + scale_color_manual(values=colors)
    + scale_linetype_manual(values=linetypes)
    + scale_x_continuous(limits=[0, q_max * 1.42], expand=[0, 0])
    + scale_y_continuous(limits=[0, p_max * 1.08], expand=[0, 0])
    + labs(title=title, x=QUANTITY, y=PRICE)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=title_size),
        legend_position="none",
    )
)

for c, cq, cp in shift_points.itertuples(index=False):
    plot += geom_point(x=cq, y=cp, color=colors[c], fill=PAGE_BG, shape=21, size=4.5, stroke=1.4)
    plot += geom_text(
        x=cq + q_max * 0.05, y=cp, label=f"{cq:.1f} {unit_q}, {cp:.1f} {unit_p}", hjust=0, size=5, color=INK
    )

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")

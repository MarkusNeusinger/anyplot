""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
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
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: demand and supply take the first two positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SURPLUS_ALPHA = 0.28
QUANTITY_UNIT = "k tickets"  # written after a quantity value
PRICE_UNIT = "$"  # written before a price value
SURPLUS_UNIT = "thousand $ per month"  # quantity unit × price unit

# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand tickets per month)"  # role: quantity
PRICE = "Price ($ per ticket)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("market.csv")
# Guided tours of an excavation site: visitors' demand, the guide company's supply,
# and the supply after the site licenses fewer guides
tickets = np.linspace(0, 40, 121)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: tickets, PRICE: 54 - 1.2 * tickets}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: tickets, PRICE: 6 + 0.8 * tickets}),
        pd.DataFrame({CURVE: "Supply, fewer guides", QUANTITY: tickets, PRICE: 14 + 0.8 * tickets}),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
curves = df[CURVE].dropna().unique().tolist()
wide = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
q = wide.index.to_numpy(dtype=float)


def crossing(a, b):
    """Interpolated first crossing (quantity, price) of curves a and b, or None where they never cross."""
    pair = wide[[a, b]].dropna()
    x, gap = pair.index.to_numpy(dtype=float), (pair[a] - pair[b]).to_numpy(dtype=float)
    hits = np.flatnonzero(np.sign(gap[:-1]) != np.sign(gap[1:]))
    if hits.size == 0:
        return None
    i = int(hits[0])
    qx = x[i] + (x[i + 1] - x[i]) * gap[i] / (gap[i] - gap[i + 1])
    return qx, float(np.interp(qx, x, pair[a].to_numpy(dtype=float)))


# A falling curve is demand, a rising one supply; the first of each kind is the original
slope = {c: np.polyfit(wide[c].dropna().index, wide[c].dropna(), 1)[0] if wide[c].count() > 1 else 0.0 for c in curves}
demand = next((c for c in curves if slope[c] < 0), None)
supply = next((c for c in curves if slope[c] > 0), None)
original = {c: demand if slope[c] < 0 else supply for c in curves}
partner = {demand: supply, supply: demand}
equilibrium = crossing(demand, supply) if demand is not None and supply is not None else None

colors = [IMPRINT_PALETTE[0] if slope[c] < 0 else IMPRINT_PALETTE[1] for c in curves]
linetypes = ["solid" if c in (demand, supply) else "dashed" for c in curves]

q_max, p_max = np.nanmax(q), np.nanmax(wide.to_numpy())
ends = df.loc[df.dropna(subset=[CURVE, QUANTITY, PRICE]).groupby(CURVE, sort=False)[QUANTITY].idxmax()]
x_pad, y_pad = q_max * 0.012, p_max * 0.025

plot = ggplot(df, aes(x=QUANTITY, y=PRICE, color=CURVE, linetype=CURVE))

if equilibrium is not None:
    q_eq, p_eq = equilibrium

    # Surplus areas from the price axis to the equilibrium quantity, with the crossing as the last row
    q_area = np.append(q[q < q_eq], q_eq)
    d_area = np.interp(q_area, wide[demand].dropna().index, wide[demand].dropna())
    s_area = np.interp(q_area, wide[supply].dropna().index, wide[supply].dropna())
    consumer_surplus = np.trapezoid(d_area - p_eq, q_area)
    producer_surplus = np.trapezoid(p_eq - s_area, q_area)
    areas = pd.DataFrame({QUANTITY: q_area, "demand": d_area, "supply": s_area, "eq": p_eq})

    # Producer surplus label sits below the supply curve, with a leader up into its area
    ps_x = q_eq * 0.5
    ps_floor = float(np.interp(ps_x, q_area, s_area))
    ps_tip = (ps_floor + p_eq) / 2
    ps_text_y = ps_floor * 0.55

    plot = plot + [
        geom_ribbon(
            aes(x=QUANTITY, ymin="eq", ymax="demand"),
            data=areas,
            fill=IMPRINT_PALETTE[0],
            alpha=SURPLUS_ALPHA,
            inherit_aes=False,
        ),
        geom_ribbon(
            aes(x=QUANTITY, ymin="supply", ymax="eq"),
            data=areas,
            fill=IMPRINT_PALETTE[1],
            alpha=SURPLUS_ALPHA,
            inherit_aes=False,
        ),
        annotate("segment", x=q_eq, xend=q_eq, y=0, yend=p_eq, color=INK_SOFT, linetype="dashed", size=0.6),
        annotate("segment", x=0, xend=q_eq, y=p_eq, yend=p_eq, color=INK_SOFT, linetype="dashed", size=0.6),
    ]

plot = plot + geom_line(size=1.4)

if equilibrium is not None:
    plot = plot + [
        annotate("point", x=q_eq, y=p_eq, color=PAGE_BG, fill=INK, size=4.5, stroke=1.0),
        # Equilibrium values beside the marker and at the ends of the guides
        annotate(
            "text",
            x=q_eq + x_pad * 1.5,
            y=p_eq + y_pad,
            label=f"Equilibrium\n{q_eq:.1f}{QUANTITY_UNIT} at {PRICE_UNIT}{p_eq:.2f}",
            ha="left",
            va="bottom",
            size=8.5,
            color=INK,
            fontweight="bold",
        ),
        annotate(
            "text",
            x=x_pad,
            y=p_eq + y_pad * 0.4,
            label=f"{PRICE_UNIT}{p_eq:.2f}",
            ha="left",
            va="bottom",
            size=8,
            color=INK,
        ),
        annotate(
            "text",
            x=q_eq + x_pad,
            y=y_pad * 0.6,
            label=f"{q_eq:.1f}{QUANTITY_UNIT}",
            ha="left",
            va="bottom",
            size=8,
            color=INK,
        ),
        # Surplus names and sizes: consumer surplus inside its area, producer surplus by its leader
        annotate(
            "text",
            x=q_eq * 0.25,
            y=p_eq + (d_area[0] - p_eq) * 0.45,
            label=f"Consumer surplus\n{consumer_surplus:,.0f} {SURPLUS_UNIT}",
            size=8.5,
            color=INK,
            ha="center",
            va="center",
        ),
        annotate("segment", x=ps_x, xend=ps_x, y=ps_tip, yend=ps_text_y, color=INK, size=0.5),
        annotate("point", x=ps_x, y=ps_tip, color=INK, size=1.2),
        annotate(
            "text",
            x=ps_x,
            y=ps_text_y,
            label=f"Producer surplus\n{producer_surplus:,.0f} {SURPLUS_UNIT}",
            size=8.5,
            color=INK,
            ha="center",
            va="top",
        ),
    ]

    # Shifted curves get their own marker on the crossing with the other original curve
    shift_rows = []
    for c in curves:
        if c not in (demand, supply):
            hit = crossing(c, partner[original[c]])
            if hit is not None:
                shift_rows.append((c, *hit))
    shift_eq = pd.DataFrame(shift_rows, columns=[CURVE, QUANTITY, PRICE])
    shift_eq["label"] = [f"{qx:.1f}{QUANTITY_UNIT} at {PRICE_UNIT}{px:.2f}" for _, qx, px in shift_rows]
    if len(shift_eq):
        plot = plot + [
            geom_segment(
                aes(x=QUANTITY, xend=QUANTITY, y=0, yend=PRICE),
                data=shift_eq,
                color=INK_SOFT,
                linetype="dotted",
                size=0.5,
                inherit_aes=False,
            ),
            geom_point(
                aes(x=QUANTITY, y=PRICE),
                data=shift_eq,
                color=INK,
                fill=PAGE_BG,
                size=3.5,
                stroke=1.2,
                inherit_aes=False,
            ),
            geom_text(
                aes(x=QUANTITY, y=PRICE, label="label"),
                data=shift_eq,
                ha="right",
                va="bottom",
                nudge_x=-x_pad * 1.5,
                nudge_y=y_pad * 0.6,
                size=8,
                color=INK,
                inherit_aes=False,
            ),
        ]

plot = (
    plot
    # Curve names at their right ends
    + geom_text(
        aes(x=QUANTITY, y=PRICE, label=CURVE, color=CURVE),
        data=ends,
        ha="left",
        va="center",
        nudge_x=x_pad,
        size=8.5,
        fontweight="bold",
        inherit_aes=False,
    )
    + scale_color_manual(values=colors, limits=curves)
    + scale_linetype_manual(values=linetypes, limits=curves)
    + scale_x_continuous(limits=(0, q_max * 1.3), expand=(0, 0))
    + scale_y_continuous(limits=(0, p_max * 1.08), expand=(0, 0))
    + labs(title="Excavation Site Tours · line-supply-demand · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=11, color=INK, weight="bold"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)

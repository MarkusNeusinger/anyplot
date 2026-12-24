""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: plotly 7.1.0 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: demand takes position 1, supply position 2, a shifted curve its original's hue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
QUANTITY_UNIT = "thousand L/month"
PRICE_UNIT = "$/L"
SURPLUS_UNIT = "thousand $ per month"  # thousand litres per month × dollars per litre
SURPLUS_ALPHA = 0.28


def rgba(hex_color, alpha):
    """Hex colour to an rgba() string with the given opacity."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


def crossing(q, p_a, p_b):
    """First quantity and price where two curves on the same quantities cross, linearly interpolated."""
    ok = ~(np.isnan(p_a) | np.isnan(p_b))
    q, gap, p_a = q[ok], (p_a - p_b)[ok], p_a[ok]
    hits = np.flatnonzero(np.sign(gap[:-1]) * np.sign(gap[1:]) <= 0)
    if len(hits) == 0:
        return None
    i = hits[0]
    t = 0.0 if gap[i] == gap[i + 1] else gap[i] / (gap[i] - gap[i + 1])
    return q[i] + t * (q[i + 1] - q[i]), p_a[i] + t * (p_a[i + 1] - p_a[i])


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand liters per month)"  # role: quantity
PRICE = "Price (dollars per liter)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("helium_market.csv")
# Liquid helium sold to university cryogenics labs; an outage at a gas plant raises the supply curve
quantity = np.linspace(0, 60, 121)
curves = {
    "Demand": 36 - 0.6 * quantity + 0.003 * quantity**2,
    "Supply": 6 + 0.25 * quantity,
    "Supply after plant outage": 12 + 0.25 * quantity,
}
df = pd.DataFrame(
    {
        CURVE: np.repeat(list(curves), len(quantity)),
        QUANTITY: np.tile(quantity, len(curves)),
        PRICE: np.concatenate(list(curves.values())),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
q = table.index.to_numpy(dtype=float)
names = list(table.columns)
prices = {name: table[name].to_numpy(dtype=float) for name in names}
q_max = np.nanmax(q)
p_top = np.nanmax(table.to_numpy(dtype=float))

fig = go.Figure()

# Original equilibrium and the two surplus areas (first curve = demand, second = supply)
equilibrium = crossing(q, prices[names[0]], prices[names[1]]) if len(names) > 1 else None
if equilibrium is not None:
    q_eq, p_eq = equilibrium
    q_seg = np.append(q[q < q_eq], q_eq)
    # Consumer surplus is labelled inside its area; producer surplus below the supply curve with a leader line,
    # because a shifted supply curve may cross the narrow producer-surplus triangle
    for name, sign, label, leader in (
        (names[0], 1, "Consumer surplus", None),
        (names[1], -1, "Producer surplus", (90, 75)),
    ):
        curve_seg = np.interp(q_seg, q[~np.isnan(prices[name])], prices[name][~np.isnan(prices[name])])
        area = np.trapezoid(sign * (curve_seg - p_eq), q_seg)
        color = IMPRINT_PALETTE[names.index(name)]
        fig.add_trace(
            go.Scatter(
                x=np.concatenate([q_seg, q_seg[::-1]]),
                y=np.concatenate([curve_seg, np.full(len(q_seg), p_eq)]),
                fill="toself",
                fillcolor=rgba(color, SURPLUS_ALPHA),
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        label_q = q_eq * 0.3
        label_p = (p_eq + np.interp(label_q, q_seg, curve_seg)) / 2
        fig.add_annotation(
            x=label_q,
            y=label_p,
            text=f"<b>{label}</b><br>{area:,.0f} {SURPLUS_UNIT}",
            showarrow=leader is not None,
            ax=leader[0] if leader else 0,
            ay=leader[1] if leader else 0,
            arrowhead=2,
            arrowwidth=1.5,
            arrowcolor=INK_SOFT,
            font=dict(size=13, color=INK),
            align="center",
        )

# Curves, each named at its right end; a third or later curve is a shift of the original with the same slope sign
slope_sign = {name: np.sign(np.nanmean(np.diff(prices[name]))) for name in names}
for i, name in enumerate(names):
    shifted = i >= 2
    original = (0 if slope_sign[name] == slope_sign[names[0]] else 1) if shifted else i
    color = IMPRINT_PALETTE[original]
    fig.add_trace(
        go.Scatter(
            x=q,
            y=prices[name],
            mode="lines",
            name=name,
            line=dict(
                color=color, width=4.5 if not shifted else 3.5, dash="dash" if shifted else "solid", simplify=False
            ),
            opacity=0.75 if shifted else 1.0,
            hovertemplate=f"{name}<br>%{{x:.1f}} {QUANTITY_UNIT}<br>%{{y:.2f}} {PRICE_UNIT}<extra></extra>",
        )
    )
    last = np.flatnonzero(~np.isnan(prices[name]))[-1]
    fig.add_annotation(
        x=q[last],
        y=prices[name][last],
        text=f"<b>{name}</b>",
        showarrow=False,
        xanchor="left",
        xshift=10,
        font=dict(size=14, color=color),
    )

    # A shifted curve gets its own marked equilibrium with the other original curve
    if shifted:
        partner = names[1 - original]
        shifted_eq = crossing(q, prices[name], prices[partner])
        if shifted_eq is not None:
            fig.add_trace(
                go.Scatter(
                    x=[shifted_eq[0]],
                    y=[shifted_eq[1]],
                    mode="markers",
                    marker=dict(size=15, color=PAGE_BG, line=dict(color=INK, width=3)),
                    hovertemplate=f"{name} equilibrium<br>%{{x:.1f}} {QUANTITY_UNIT}<br>%{{y:.2f}} {PRICE_UNIT}"
                    "<extra></extra>",
                    showlegend=False,
                )
            )
            fig.add_annotation(
                x=shifted_eq[0],
                y=shifted_eq[1],
                text=f"New equilibrium<br>{shifted_eq[0]:.1f} {QUANTITY_UNIT} at {shifted_eq[1]:.2f} {PRICE_UNIT}",
                showarrow=True,
                ax=50,
                ay=-70,
                arrowhead=0,
                arrowwidth=1.5,
                arrowcolor=INK_SOFT,
                align="left",
                font=dict(size=13, color=INK_SOFT),
            )

# Equilibrium marker, dashed guides to both axes and the values at their ends
if equilibrium is not None:
    fig.add_trace(
        go.Scatter(
            x=[0, q_eq, q_eq],
            y=[p_eq, p_eq, 0],
            mode="lines",
            line=dict(color=INK, width=2, dash="dash"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[q_eq],
            y=[p_eq],
            mode="markers",
            marker=dict(size=18, color=INK, line=dict(color=PAGE_BG, width=2.5)),
            hovertemplate=f"Equilibrium<br>%{{x:.1f}} {QUANTITY_UNIT}<br>%{{y:.2f}} {PRICE_UNIT}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_annotation(
        x=q_eq,
        y=p_eq / 2,
        text=f"<b>Equilibrium</b><br>{q_eq:.1f} {QUANTITY_UNIT}<br>{p_eq:.2f} {PRICE_UNIT}",
        showarrow=False,
        xanchor="left",
        yanchor="middle",
        xshift=14,
        align="left",
        font=dict(size=13, color=INK),
    )
    fig.add_annotation(
        x=q_eq,
        y=0,
        text=f"<b>{q_eq:.1f}</b>",
        showarrow=False,
        yanchor="bottom",
        yshift=4,
        xanchor="left",
        xshift=6,
        font=dict(size=12, color=INK),
    )
    fig.add_annotation(
        x=0,
        y=p_eq,
        text=f"<b>{p_eq:.2f}</b>",
        showarrow=False,
        xanchor="left",
        yanchor="bottom",
        xshift=6,
        yshift=2,
        font=dict(size=12, color=INK),
    )

# Style
title = "Liquid Helium Market · line-supply-demand · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=80, r=190, t=60, b=60),
    title=dict(text=title, font=dict(size=round(16 * min(1.0, 67 / len(title))), color=INK), x=0.5),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    showlegend=False,
    hoverlabel=dict(bgcolor=ELEVATED_BG, bordercolor=INK_SOFT, font=dict(color=INK)),
    xaxis=dict(
        title=dict(text=QUANTITY, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[0, q_max * 1.02],
        showgrid=False,
        linecolor=INK_SOFT,
        zeroline=False,
        showline=True,
        ticks="",
    ),
    yaxis=dict(
        title=dict(text=PRICE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[0, p_top * 1.08],
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zeroline=False,
        showline=True,
        ticks="",
    ),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

""" anyplot.ai
tree-decision: Decision Tree Visualization with Probabilities
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette / chrome (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — node type colors (positions 1→3)
C_DECISION = "#009E73"  # brand green — decision nodes (first series)
C_CHANCE = "#4467A3"  # blue — chance nodes
C_TERMINAL = "#BD8233"  # ochre — terminal/payoff nodes
C_PRUNED = INK_MUTED  # theme-adaptive muted — pruned elements

# Constants
DECISION, CHANCE, TERMINAL = "decision", "chance", "terminal"  # node kinds the plot type defines

# Columns: set these to your table's column names
NODE_ID = "node_id"  # role: node_id
NODE_TYPE = "node_type"  # role: node_type
PARENT_ID = "parent_id"  # role: parent_id
BRANCH_LABEL = "branch_label"  # role: branch_label
PROBABILITY = "probability"  # role: probability
PAYOFF = "payoff"  # role: payoff
EMV = "emv"  # role: emv
PRUNED = "pruned"  # role: pruned
X = "layout_x"  # role: extra
Y = "layout_y"  # role: extra


def usd(value):
    """Signed payoff in thousands: +$500K, −$50K, $0K."""
    return f"{'−' if value < 0 else '+' if value > 0 else ''}${abs(value):,.0f}K"


# Data: two-stage product launch investment decision; replace with your own tree table
df = pd.DataFrame(
    [
        # node_id, type, parent, branch label, probability, payoff, emv, pruned, x, y
        ("D1", "decision", None, None, None, None, 280, False, 0.0, 0.50),
        ("C1", "chance", "D1", "Launch Product", None, None, 280, False, 0.35, 0.79),
        ("T1", "terminal", "C1", "High Demand", 0.6, 500, None, False, 0.72, 0.88),
        ("T2", "terminal", "C1", "Low Demand", 0.4, -50, None, False, 0.72, 0.68),
        ("C2", "chance", "D1", "License Tech", None, None, 170, True, 0.35, 0.33),
        ("T3", "terminal", "C2", "Accepted", 0.7, 200, None, True, 0.72, 0.46),
        ("T4", "terminal", "C2", "Rejected", 0.3, 100, None, True, 0.72, 0.20),
        ("T5", "terminal", "D1", "Do Nothing", None, 0, None, True, 0.35, 0.06),
    ],
    columns=[NODE_ID, NODE_TYPE, PARENT_ID, BRANCH_LABEL, PROBABILITY, PAYOFF, EMV, PRUNED, X, Y],
)

# Plot
tree = df.dropna(subset=[NODE_ID]).drop_duplicates(subset=[NODE_ID]).astype({NODE_ID: str, PARENT_ID: object})
tree[PARENT_ID] = tree[PARENT_ID].map(lambda v: None if pd.isna(v) else str(v))
root = tree.loc[tree[PARENT_ID].isna(), NODE_ID].iloc[0]
tree = tree.set_index(NODE_ID)
rows = tree.astype(object).where(tree.notna(), None)
nodes = rows.to_dict("index")
positions = {nid: (n[X], n[Y]) for nid, n in nodes.items() if n[X] is not None and n[Y] is not None}
parents = set(tree[PARENT_ID].dropna())
# Node kind from the tree structure: the root decides, nodes with children are chances, the rest are outcomes
kind = {nid: DECISION if nid == root else CHANCE if nid in parents else TERMINAL for nid in nodes}

# Canvas geometry in CSS px, so node shapes can be true circles and squares in data units
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 80, "r": 40, "t": 100, "b": 60}
X_RANGE = [df[X].min() - 0.08, df[X].max() + 0.23]
Y_RANGE = [df[Y].min() - 0.11, df[Y].max() + 0.12]
PX_PER_X = (WIDTH - MARGIN["l"] - MARGIN["r"]) / (X_RANGE[1] - X_RANGE[0])
PX_PER_Y = (HEIGHT - MARGIN["t"] - MARGIN["b"]) / (Y_RANGE[1] - Y_RANGE[0])
NODE_RADIUS_PX = 28
node_rx = NODE_RADIUS_PX / PX_PER_X
node_ry = NODE_RADIUS_PX / PX_PER_Y

fig = go.Figure()

# Draw edges (branches)
for nid, n in nodes.items():
    if n[PARENT_ID] is None or nid not in positions or n[PARENT_ID] not in positions:
        continue
    p_x, p_y = positions[n[PARENT_ID]]
    c_x, c_y = positions[nid]
    edge_color = C_PRUNED if n[PRUNED] else C_DECISION
    dash = "dash" if n[PRUNED] else "solid"
    line_width = 2.5 if n[PRUNED] else 4
    opacity = 0.5 if n[PRUNED] else 1.0

    hover_parts = [f"<b>{n[BRANCH_LABEL] or ''}</b>"]
    if n[PROBABILITY] is not None:
        hover_parts.append(f"Probability: {n[PROBABILITY]:.0%}")
    if n[PAYOFF] is not None:
        hover_parts.append(f"Payoff: {usd(n[PAYOFF])}")
    if n[PRUNED]:
        hover_parts.append("<i>Pruned (suboptimal)</i>")
    edge_hover = "<br>".join(hover_parts)

    fig.add_trace(
        go.Scatter(
            x=[p_x, c_x],
            y=[p_y, c_y],
            mode="lines",
            line={"color": edge_color, "width": line_width, "dash": dash},
            opacity=opacity,
            hoverinfo="text",
            hovertext=[edge_hover, edge_hover],
            showlegend=False,
        )
    )

    # Branch label on the outer side of its own branch: the lowest of several siblings below, the others above;
    # the text extends away from the branch so the line never runs through it
    t = 0.5 if n[PARENT_ID] == root else 0.65
    mid_x = p_x + (c_x - p_x) * t
    mid_y = p_y + (c_y - p_y) * t
    label_text = n[BRANCH_LABEL] or ""
    if n[PROBABILITY] is not None:
        label_text = f"{n[BRANCH_LABEL]} (p={n[PROBABILITY]})"
    text_color = C_PRUNED if n[PRUNED] else INK
    siblings = tree.loc[tree[PARENT_ID] == n[PARENT_ID], Y]
    above = not (len(siblings) > 1 and c_y == siblings.min())
    ascending = c_y > p_y

    fig.add_annotation(
        x=mid_x,
        y=mid_y,
        text=f"<b>{label_text}</b>",
        showarrow=False,
        font={"size": 14, "color": text_color, "family": "Arial, sans-serif"},
        xanchor="right" if above == ascending else "left",
        yanchor="bottom" if above else "top",
        yshift=6 if above else -6,
    )

# Pruned double-strike marks
for nid, n in nodes.items():
    if not n[PRUNED] or n[PARENT_ID] is None or nid not in positions or n[PARENT_ID] not in positions:
        continue
    p_x, p_y = positions[n[PARENT_ID]]
    c_x, c_y = positions[nid]
    mark_x = p_x + (c_x - p_x) * 0.18
    mark_y = p_y + (c_y - p_y) * 0.18
    fig.add_annotation(
        x=mark_x, y=mark_y, text="//", showarrow=False, font={"size": 18, "color": "#AE3030", "family": "Arial Black"}
    )

# Draw nodes — decision (rect), chance (circle), terminal (triangle)
for nid, n in nodes.items():
    if nid not in positions:
        continue
    n_x, n_y = positions[nid]
    if n[PRUNED]:
        node_color = C_PRUNED
    elif kind[nid] == DECISION:
        node_color = C_DECISION
    elif kind[nid] == CHANCE:
        node_color = C_CHANCE
    else:
        node_color = C_TERMINAL
    # Pruned terminals fade; shapes stay opaque so the EMV text keeps its contrast
    marker_opacity = 0.65 if n[PRUNED] else 1.0

    hover_parts = [f"<b>{nid}</b> — {kind[nid].title()} Node"]
    if n[EMV] is not None:
        hover_parts.append(f"EMV: <b>${n[EMV]:,.0f}K</b>")
    if n[PAYOFF] is not None:
        hover_parts.append(f"Payoff: <b>{usd(n[PAYOFF])}</b>")
    if n[PROBABILITY] is not None:
        hover_parts.append(f"Probability: {n[PROBABILITY]:.0%}")
    if n[BRANCH_LABEL]:
        hover_parts.append(f"Branch: {n[BRANCH_LABEL]}")
    if n[PRUNED]:
        hover_parts.append("<i>Pruned (suboptimal path)</i>")
    elif kind[nid] != TERMINAL:
        hover_parts.append("<i>Optimal path</i>")
    node_hover = "<br>".join(hover_parts)

    if kind[nid] == DECISION:
        fig.add_shape(
            type="rect",
            x0=n_x - node_rx,
            y0=n_y - node_ry,
            x1=n_x + node_rx,
            y1=n_y + node_ry,
            fillcolor=node_color,
            line={"color": PAGE_BG, "width": 2.5},
            xref="x",
            yref="y",
        )
    elif kind[nid] == CHANCE:
        fig.add_shape(
            type="circle",
            x0=n_x - node_rx,
            y0=n_y - node_ry,
            x1=n_x + node_rx,
            y1=n_y + node_ry,
            fillcolor=node_color,
            line={"color": PAGE_BG, "width": 2.5},
            xref="x",
            yref="y",
        )
    else:
        # Terminal node: right-pointing triangle
        fig.add_trace(
            go.Scatter(
                x=[n_x],
                y=[n_y],
                mode="markers",
                marker={
                    "size": 52,
                    "color": node_color,
                    "symbol": "triangle-right",
                    "line": {"color": PAGE_BG, "width": 2.5},
                    "opacity": marker_opacity,
                },
                hoverinfo="text",
                hovertext=[node_hover],
                hoverlabel={"bgcolor": node_color, "font_size": 13, "font_color": PAGE_BG},
                showlegend=False,
            )
        )

    # Invisible scatter for hover on decision/chance nodes (shapes don't support hover)
    if kind[nid] != TERMINAL:
        fig.add_trace(
            go.Scatter(
                x=[n_x],
                y=[n_y],
                mode="markers",
                marker={"size": 50, "color": "rgba(0,0,0,0)", "symbol": "square"},
                hoverinfo="text",
                hovertext=[node_hover],
                hoverlabel={"bgcolor": node_color, "font_size": 13, "font_color": PAGE_BG},
                showlegend=False,
            )
        )

    # EMV label inside decision/chance nodes
    if n[EMV] is not None:
        # Fixed text colors that keep contrast on each node fill in both themes
        # (the pruned grey fill is opaque, so the page color contrasts with it in both themes)
        emv_text_color = PAGE_BG if n[PRUNED] else "#FAF8F1" if kind[nid] == CHANCE else "#1A1A17"
        fig.add_annotation(
            x=n_x,
            y=n_y,
            text=f"<b>${n[EMV]:.0f}K</b>",
            showarrow=False,
            font={"size": 14, "color": emv_text_color, "family": "Arial, sans-serif"},
        )

    # Payoff label to the right of terminal nodes
    if n[PAYOFF] is not None:
        payoff_color = C_PRUNED if n[PRUNED] else INK
        fig.add_annotation(
            x=n_x,
            y=n_y,
            text=f"<b>{usd(n[PAYOFF])}</b>",
            showarrow=False,
            font={"size": 14, "color": payoff_color, "family": "Arial, sans-serif"},
            xanchor="left",
            xshift=34,
        )

# Legend entries
for legend_name, legend_color, legend_symbol in [
    ("Decision Node", C_DECISION, "square"),
    ("Chance Node", C_CHANCE, "circle"),
    ("Terminal Node", C_TERMINAL, "triangle-right"),
]:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": 14, "color": legend_color, "symbol": legend_symbol, "line": {"color": PAGE_BG, "width": 1}},
            name=legend_name,
            showlegend=True,
        )
    )

fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="lines",
        line={"color": C_PRUNED, "width": 3, "dash": "dash"},
        name="Pruned Branch",
        showlegend=True,
    )
)

# Title — scaled font for length > 67 chars
title_main = "Product Launch Decision · tree-decision · python · plotly · anyplot.ai"
n_chars = len(title_main)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

subtitle_color = INK_SOFT
title_full = (
    f"{title_main}"
    f"<br><sup style='color:{subtitle_color}; font-size:12px'>"
    f"Optimal path: Launch Product · EMV $280K · Pruned branches marked with //</sup>"
)

# Style
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    title={
        "text": title_full,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False, "range": X_RANGE},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False, "range": Y_RANGE},
    legend={
        "font": {"size": 10, "family": "Arial, sans-serif", "color": INK_SOFT},
        "orientation": "h",
        "xref": "container",
        "yref": "container",
        "x": 0.5,
        "y": 0.89,
        "xanchor": "center",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    hoverlabel={"font_size": 13},
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

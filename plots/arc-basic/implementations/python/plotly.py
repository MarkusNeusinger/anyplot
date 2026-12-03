"""anyplot.ai
arc-basic: Basic Arc Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: marks ramp for the ordered connection strengths
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
STRENGTH = {1: "Weak", 2: "Medium", 3: "Strong"}  # ordered tiers, low to high
WIDTHS = {1: 3.5, 2: 4.5, 3: 6.0}
ALPHAS = {1: 1.0, 2: 0.85, 3: 0.7}  # opacity falls from the ramp's low end to its high end


def ramp_rgba(stops, t, alpha):
    """Colour at position t (0..1) of a [position, hex] ramp, as an rgba() string."""
    pos = [p for p, _ in stops]
    rgb = [np.interp(t, pos, [int(c[1:][i : i + 2], 16) for _, c in stops]) for i in (0, 2, 4)]
    return f"rgba({rgb[0]:.0f}, {rgb[1]:.0f}, {rgb[2]:.0f}, {alpha})"


# Columns: set these to your table's column names
SOURCE = "From"  # role: source
TARGET = "To"  # role: target
WEIGHT = "Interaction strength"  # role: weights

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Character interactions in a Sherlock Holmes story; rows are ordered so that
# characters first appear along the line in story order.
df = pd.DataFrame(
    [
        ("Holmes", "Watson", 3),
        ("Watson", "Hudson", 2),
        ("Holmes", "Lestrade", 3),
        ("Hudson", "Mycroft", 1),
        ("Lestrade", "Moriarty", 2),
        ("Mycroft", "Moran", 2),
        ("Moriarty", "Irene", 2),
        ("Holmes", "Mary", 1),
        ("Hudson", "Gregson", 2),
        ("Watson", "Mycroft", 2),
        ("Lestrade", "Irene", 1),
        ("Moran", "Gregson", 2),
    ],
    columns=[SOURCE, TARGET, WEIGHT],
)

# Plot: reads only df and the constants above
nodes = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
pos = {name: i for i, name in enumerate(nodes)}
conn_count = pd.concat([df[SOURCE], df[TARGET]]).value_counts()
levels = sorted(df[WEIGHT].unique())
level_t = {w: i / max(len(levels) - 1, 1) for i, w in enumerate(levels)}
arc_color = {w: ramp_rgba(SEQ_MARKS, level_t[w], ALPHAS.get(w, 0.8)) for w in levels}
arc_width = {w: WIDTHS.get(w, 4.5) for w in levels}

HEIGHT_PER_STEP = 0.41  # arc height per node step along the line
spans = (df[TARGET].map(pos) - df[SOURCE].map(pos)).abs()
y_top = spans.max() * HEIGHT_PER_STEP * 1.083
t = np.linspace(0, 1, 200)

fig = go.Figure()
for (src, tgt, weight), span in zip(df[[SOURCE, TARGET, WEIGHT]].itertuples(index=False), spans, strict=True):
    x_arc = pos[src] + t * (pos[tgt] - pos[src])
    y_arc = span * HEIGHT_PER_STEP * 4 * t * (1 - t)
    fig.add_trace(
        go.Scatter(
            x=x_arc,
            y=y_arc,
            mode="lines",
            line={"width": arc_width[weight], "color": arc_color[weight], "simplify": False},
            hovertemplate=(
                f"<b>{src} — {tgt}</b><br>{WEIGHT}: <b>{weight}</b> "
                f"({STRENGTH.get(weight, '')})<br>Distance: {span} positions<extra></extra>"
            ),
            showlegend=False,
        )
    )

# Legend-only traces, strongest first
for weight in reversed(levels):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="lines",
            line={"width": arc_width[weight], "color": arc_color[weight]},
            name=f"{STRENGTH.get(weight, weight)} ({weight})",
        )
    )

# Nodes on the baseline
fig.add_trace(
    go.Scatter(
        x=list(range(len(nodes))),
        y=np.zeros(len(nodes)),
        mode="markers+text",
        marker={"size": 20, "color": ELEVATED_BG, "line": {"width": 2.5, "color": INK}},
        text=nodes,
        textposition="bottom center",
        textfont={"size": 14, "color": INK},
        customdata=conn_count.reindex(nodes).to_numpy(),
        hovertemplate="<b>%{text}</b><br>Connections: %{customdata}<extra></extra>",
        showlegend=False,
    )
)
fig.add_shape(type="line", x0=-0.4, x1=len(nodes) - 0.6, y0=0, y1=0, line={"width": 1.5, "color": INK_SOFT})

# Style
title_text = "Character Interactions · arc-basic · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title_text))) if len(title_text) > 67 else 16
title_html = (
    f"<b>{title_text}</b>"
    f"<br><span style='font-size:11px;color:{INK_MUTED};font-weight:normal'>"
    f"Story narrative · {len(nodes)} characters · {len(df)} connections</span>"
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template="plotly_white",
    font={"color": INK},
    title={
        "text": title_html,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "range": [-0.55, len(nodes) - 0.45],
    },
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False, "range": [-0.41, y_top]},
    hovermode="closest",
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 16, "font_color": INK, "bordercolor": INK_SOFT},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    legend={
        "title": {"text": "Connection strength", "font": {"size": 14, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.98,
        "xanchor": "right",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={
        "displaylogo": False,
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
        "toImageButtonOptions": {"width": 3200, "height": 1800, "scale": 1},
    },
)

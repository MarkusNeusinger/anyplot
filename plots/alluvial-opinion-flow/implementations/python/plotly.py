"""anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Ordered Likert levels: discrete steps of the imprint_div marks ramp, bad pole -> grey midpoint -> good pole
BAD_POLE = "#AE3030"
GOOD_POLE = "#009E73"
MIDPOINT = "#6B6A63" if THEME == "light" else "#686762"

# Constants
# Flows that stay in their category are more opaque than changers; the dark page needs more of both
STABLE_OPACITY = 0.55 if THEME == "light" else 0.75
CHANGER_OPACITY = 0.35 if THEME == "light" else 0.5

# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
SOURCE = "Source opinion"  # role: source_category
TARGET = "Target opinion"  # role: target_category
RESPONDENTS = "Respondents"  # role: flow_count
NEXT_WAVE = "Next wave"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# 1000 respondents tracking opinions on a new app design across 4 quarterly waves;
# polarization pattern: Neutral shrinks as the extremes grow
categories = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
waves = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
# (source_cat_idx, target_cat_idx, count) for each transition between consecutive waves
transitions = [
    [
        (0, 0, 130),
        (0, 1, 20),
        (1, 0, 25),
        (1, 1, 200),
        (1, 2, 25),
        (2, 1, 20),
        (2, 2, 230),
        (2, 3, 35),
        (2, 4, 15),
        (3, 2, 10),
        (3, 3, 165),
        (3, 4, 25),
        (4, 3, 5),
        (4, 4, 95),
    ],
    [
        (0, 0, 135),
        (0, 1, 20),
        (1, 0, 30),
        (1, 1, 185),
        (1, 2, 25),
        (2, 1, 15),
        (2, 2, 195),
        (2, 3, 40),
        (2, 4, 15),
        (3, 2, 10),
        (3, 3, 170),
        (3, 4, 25),
        (4, 3, 5),
        (4, 4, 130),
    ],
    [
        (0, 0, 150),
        (0, 1, 15),
        (1, 0, 35),
        (1, 1, 160),
        (1, 2, 25),
        (2, 1, 10),
        (2, 2, 160),
        (2, 3, 45),
        (2, 4, 15),
        (3, 2, 10),
        (3, 3, 175),
        (3, 4, 30),
        (4, 3, 5),
        (4, 4, 165),
    ],
]
df = pd.DataFrame(
    [
        {WAVE: waves[w], NEXT_WAVE: waves[w + 1], SOURCE: categories[s], TARGET: categories[t], RESPONDENTS: n}
        for w, flows in enumerate(transitions)
        for s, t, n in flows
    ]
)

# Plot: reads only df and the constants above
waves = list(dict.fromkeys([*df[WAVE], *df[NEXT_WAVE]]))
categories = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
n_waves, n_cats = len(waves), len(categories)


def mix(a, b, t):
    """Linear RGB blend of two hex colors: a at t=0, b at t=1."""
    return "#" + "".join(f"{round(int(a[k : k + 2], 16) * (1 - t) + int(b[k : k + 2], 16) * t):02X}" for k in (1, 3, 5))


# Categories run top to bottom from the good pole to the bad pole, through the grey midpoint
positions = [i / max(n_cats - 1, 1) for i in range(n_cats)]
cat_colors = {
    cat: mix(GOOD_POLE, MIDPOINT, 2 * p) if p <= 0.5 else mix(MIDPOINT, BAD_POLE, 2 * p - 1)
    for cat, p in zip(categories, positions, strict=True)
}

# Respondents per category and wave: outgoing flows, the last wave from the incoming ones
totals = df.groupby([WAVE, SOURCE], sort=False)[RESPONDENTS].sum().to_dict()
last_in = df[df[NEXT_WAVE] == waves[-1]].groupby(TARGET)[RESPONDENTS].sum().to_dict()
wave_totals = [[int(totals.get((w, c), 0)) for c in categories] for w in waves[:-1]]
wave_totals.append([int(last_in.get(c, 0)) for c in categories])

# Node arrays — wave-major order; y range [0.10, 0.90] gives each node enough height
node_idx = {(w, c): w_i * n_cats + c_i for w_i, w in enumerate(waves) for c_i, c in enumerate(categories)}
node_x = [0.05 + (w_i / (n_waves - 1)) * 0.80 for w_i in range(n_waves) for _ in categories]
node_y = [0.10 + (c_i / (n_cats - 1)) * 0.80 for _ in waves for c_i in range(n_cats)]
node_labels = [str(n) for row in wave_totals for n in row]
node_colors = [cat_colors[c] for _ in waves for c in categories]

# Link arrays — stable respondents (same category) are more opaque than changers
is_stable = (df[SOURCE] == df[TARGET]).fillna(False).astype(bool)
link_colors = [
    f"rgba({int(h[1:3], 16)},{int(h[3:5], 16)},{int(h[5:7], 16)},{STABLE_OPACITY if st else CHANGER_OPACITY})"
    for h, st in zip(df[SOURCE].map(cat_colors), is_stable, strict=True)
]
link_customdata = [
    [src, wave, tgt, nxt, "Stable" if st else "Changed"]
    for src, wave, tgt, nxt, st in zip(df[SOURCE], df[WAVE], df[TARGET], df[NEXT_WAVE], is_stable, strict=True)
]

fig = go.Figure(
    data=[
        go.Sankey(
            arrangement="snap",
            textfont={"size": 14, "color": INK},
            node={
                "pad": 18,
                "thickness": 30,
                "line": {"color": PAGE_BG, "width": 2},
                "label": node_labels,
                "color": node_colors,
                "x": node_x,
                "y": node_y,
                "hovertemplate": "<b>%{label}</b><br>Respondents: %{value:,}<extra></extra>",
            },
            link={
                "source": [node_idx[(w, c)] for w, c in zip(df[WAVE], df[SOURCE], strict=True)],
                "target": [node_idx[(w, c)] for w, c in zip(df[NEXT_WAVE], df[TARGET], strict=True)],
                "value": df[RESPONDENTS].tolist(),
                "color": link_colors,
                "customdata": link_customdata,
                "hovertemplate": (
                    "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                    "→ <b>%{customdata[2]}</b> (%{customdata[3]})<br>"
                    "Respondents: <b>%{value:,}</b><br>"
                    "Status: %{customdata[4]}<extra></extra>"
                ),
            },
        )
    ]
)

# Title — scaled fontsize for the long mandated title (floor 11px, default 16px)
TITLE = "Opinion Polarization · alluvial-opinion-flow · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(TITLE)))

# Subtitle: the category with the steepest relative decline, computed from the wave totals
first, last = pd.Series(wave_totals[0], index=categories), pd.Series(wave_totals[-1], index=categories)
decline = (first - last) / first.where(first > 0)
shrinking = decline.idxmax()
extremes_grew = last.iloc[0] > first.iloc[0] and last.iloc[-1] > first.iloc[-1]
subtitle = f"New app design: {shrinking} fell {decline[shrinking]:.0%}" + (
    f" as views polarized over {n_waves} quarters" if extremes_grew else f" from {waves[0]} to {waves[-1]}"
)
fig.add_annotation(
    x=0.5,
    y=1.12,
    xref="paper",
    yref="paper",
    text=subtitle,
    showarrow=False,
    font={"size": 14, "color": INK_SOFT},
    xanchor="center",
)

# Wave column headers directly above their node columns
for w_i, wave in enumerate(waves):
    fig.add_annotation(
        x=node_x[w_i * n_cats] + 0.02,
        y=1.04,
        xref="paper",
        yref="paper",
        text=f"<b>{wave}</b>",
        showarrow=False,
        font={"size": 15, "color": INK},
        xanchor="center",
    )

# Heading of the net-change column, same height and size as the wave headers, left-aligned with the numbers
fig.add_annotation(
    x=1.01,
    y=1.04,
    xref="paper",
    yref="paper",
    text=f"<b>{waves[0][:2]}→{waves[-1][:2]}</b>",
    showarrow=False,
    font={"size": 15, "color": INK},
    xanchor="left",
)

# Net change per category (first to last wave) on the right, highlighting the polarization trend
# Sankey y=0 is top, y=1 is bottom — invert to paper coordinates (y=0 bottom, y=1 top)
for c_i, cat in enumerate(categories):
    delta = int(last[cat] - first[cat])
    fig.add_annotation(
        x=1.01,
        y=1.0 - node_y[c_i],
        xref="paper",
        yref="paper",
        text=f"<b>{'+' if delta > 0 else ''}{delta}</b>",
        showarrow=False,
        font={"size": 18, "color": mix(cat_colors[cat], INK, 0.3)},
        xanchor="left",
    )

# Legend via invisible scatter traces
for cat, color in cat_colors.items():
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": 16, "color": color, "symbol": "square"},
            name=cat,
            showlegend=True,
        )
    )

fig.update_layout(
    autosize=False,
    title={"text": TITLE, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.985},
    font={"size": 14, "color": INK},
    template="plotly_white",
    margin={"l": 60, "r": 80, "t": 85, "b": 100},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    legend={
        "orientation": "h",
        "yanchor": "top",
        "y": -0.05,
        "xanchor": "center",
        "x": 0.5,
        "font": {"size": 14, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    xaxis={"visible": False},
    yaxis={"visible": False},
)

# Save — square canvas: 600×600 × scale=4 → 2400×2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
P_FLOOR = 0.001  # corrected P values below this read "P < 0.001", never 0


def hex_to_rgba(hex_color, alpha):
    """Hex colour to an rgba() string with the given opacity."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


# Columns: set these to your table's column names
SEASON = "Season of visit"  # role: group
SPEND = "Daily spend per visitor (EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("visitor_spend.csv")
rng = np.random.default_rng(42)
season_means = {"Winter": 122, "Spring": 135, "Summer": 156, "Autumn": 130}
season_sizes = {"Winter": 18, "Spring": 22, "Summer": 26, "Autumn": 20}
rows = []
for season, mean in season_means.items():
    spend = rng.normal(mean, 18, season_sizes[season]).round(1)
    rows += [(season, value) for value in spend]
rows += [("Summer", 224.5), ("Winter", 71.0)]  # a luxury stay and a budget hostel guest
df = pd.DataFrame(rows, columns=[SEASON, SPEND])

# Plot: reads only df and the constants above
clean = df.dropna(subset=[SEASON, SPEND])
groups = list(clean[SEASON].drop_duplicates())
samples = [clean.loc[clean[SEASON] == g, SPEND].to_numpy(dtype=float) for g in groups]

# Pairwise t tests with the SD pooled over all groups, BH-corrected over every pair tested
pairs = list(combinations(range(len(groups)), 2))
dof = sum(len(s) for s in samples) - len(samples)
pooled_var = sum(((s - s.mean()) ** 2).sum() for s in samples) / max(dof, 1)
raw_p = []
for i, j in pairs:
    se = np.sqrt(pooled_var * (1 / len(samples[i]) + 1 / len(samples[j])))
    raw_p.append(2 * stats.t.sf(abs(samples[i].mean() - samples[j].mean()) / se, max(dof, 1)))
adj_p = stats.false_discovery_control(raw_p, method="bh") if pairs else []

# Bracket levels: pairs sorted by span, each placed on the lowest level free across its span
levels = []
pair_level = {}
for i, j in sorted(pairs, key=lambda p: (p[1] - p[0], p[0])):
    level = next((k for k, used in enumerate(levels) if all(b < i or a > j for a, b in used)), len(levels))
    if level == len(levels):
        levels.append([])
    levels[level].append((i, j))
    pair_level[(i, j)] = level

# Bracket geometry in screen pixels, converted to data units so labels never touch the next level
data_min, data_max = clean[SPEND].min(), clean[SPEND].max()
low = data_min - (data_max - data_min) * 0.03
width_px, height_px = 600, 600
margin = dict(l=80, r=30, t=75, b=85)
plot_px = height_px - margin["t"] - margin["b"]
# step = label height + tick + clearance, so a label under another bracket's tick never meets it
label_px, gap_px, tick_px, top_px = 10, 12, 4, 16
step_px = label_px + 1 + tick_px + 4
bracket_px = gap_px + max(len(levels) - 1, 0) * step_px + top_px
unit = (data_max - low) / (plot_px - bracket_px)
base = data_max + gap_px * unit
step = step_px * unit
tick = tick_px * unit
top = data_max + bracket_px * unit

fig = go.Figure()
for i, (group, values) in enumerate(zip(groups, samples, strict=True)):
    color = IMPRINT_PALETTE[i]
    fig.add_trace(
        go.Box(
            x=np.full(len(values), i),
            y=values,
            name=str(group),
            boxpoints="outliers",
            width=0.55,
            fillcolor=hex_to_rgba(color, 0.35),
            line=dict(color=color, width=2.5),
            marker=dict(color=color, size=9, line=dict(color=INK_SOFT, width=1)),
            hovertemplate=f"{group}<br>%{{y:.1f}}<extra></extra>",
        )
    )

for (i, j), p in zip(pairs, adj_p, strict=True):
    y = base + pair_level[(i, j)] * step
    label = f"P < {P_FLOOR:g}" if p < P_FLOOR else f"P = {p:.3f}"
    fig.add_trace(
        go.Scatter(
            x=[i, i, j, j],
            y=[y - tick, y, y, y - tick],
            mode="lines",
            line=dict(color=INK, width=2),
            showlegend=False,
            hovertemplate=f"{groups[i]} vs {groups[j]}<br>BH-corrected {label}<extra></extra>",
        )
    )
    fig.add_annotation(
        x=(i + j) / 2, y=y, text=label, showarrow=False, yanchor="bottom", yshift=1, font=dict(size=label_px, color=INK)
    )

title = "Visitor Spend by Season<br>box-significance-brackets · python · plotly · anyplot.ai"
caption = (
    f"Two-sided t tests with the SD pooled over all {len(groups)} groups;<br>"
    f"P values Benjamini-Hochberg corrected over all {len(pairs)} pairs"
)
fig.add_annotation(
    x=0,
    y=-50 / plot_px,
    xref="paper",
    yref="paper",
    xanchor="left",
    yanchor="top",
    text=caption,
    showarrow=False,
    font=dict(size=11, color=INK_SOFT),
)

fig.update_layout(
    autosize=False,
    width=width_px,
    height=height_px,
    margin=margin,
    title=dict(text=title, font=dict(size=15, color=INK), x=0.5, xanchor="center"),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    showlegend=False,
    xaxis=dict(
        title=dict(text=SEASON, font=dict(size=12, color=INK)),
        tickmode="array",
        tickvals=list(range(len(groups))),
        ticktext=[str(g) for g in groups],
        tickfont=dict(size=10, color=INK_SOFT),
        range=[-0.6, len(groups) - 0.4],
        showgrid=False,
        linecolor=INK_SOFT,
        zeroline=False,
    ),
    yaxis=dict(
        title=dict(text=SPEND, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[low, top],
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zeroline=False,
    ),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=width_px, height=height_px, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

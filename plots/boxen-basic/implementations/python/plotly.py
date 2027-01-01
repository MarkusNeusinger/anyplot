""" anyplot.ai
boxen-basic: Basic Boxen Plot (Letter-Value Plot)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 is the single series colour
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
N_LEVELS = 7  # letter-value levels: quartiles, eighths, sixteenths, ...
MAX_OUTLIERS = 100  # outlier points drawn per category

# Columns: set these to your table's column names
ENDPOINT = "Server endpoint"  # role: category
RESPONSE = "Response time (ms)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
rng = np.random.default_rng(42)
n_points = 5000
df = pd.DataFrame(
    {
        ENDPOINT: np.repeat(["API Gateway", "Auth Service", "Data Query", "File Upload"], n_points),
        RESPONSE: np.concatenate(
            [
                rng.lognormal(mean=4, sigma=0.5, size=int(n_points * 0.9)),
                rng.uniform(200, 500, size=int(n_points * 0.1)),
                rng.exponential(scale=30, size=n_points) + 10,
                rng.normal(loc=100, scale=20, size=int(n_points * 0.7)),
                rng.normal(loc=250, scale=30, size=int(n_points * 0.3)),
                rng.gamma(shape=2, scale=50, size=int(n_points * 0.85)),
                rng.uniform(400, 800, size=int(n_points * 0.15)),
            ]
        ),
    }
)

# Plot: reads only df and the constants above
groups = list(df.groupby(ENDPOINT, sort=False))
brand_rgb = np.array([int(BRAND[i : i + 2], 16) for i in (1, 3, 5)])
base_rgb = np.array([int(ELEVATED_BG[i : i + 2], 16) for i in (1, 3, 5)])
alphas = np.linspace(1.0, 0.2, N_LEVELS)
# One opaque shade per level: the brand colour blended toward the legend panel, so boxes and swatches match
level_colors = ["#" + "".join(f"{round(c):02X}" for c in a * brand_rgb + (1 - a) * base_rgb) for a in alphas]
level_labels = [f"{(1 - 0.5**k) * 100:.4g}%" for k in range(1, N_LEVELS + 1)]
level_labels[0] += " (IQR)"
max_width = 0.7
jitter_rng = np.random.default_rng(7)  # horizontal spread and subsampling of the outlier points only

fig = go.Figure()
bounds_by_group = []
for _, rows in groups:
    values = rows[RESPONSE].to_numpy()
    # Letter values: level k spans the quantiles 1/2^(k+1) and 1 - 1/2^(k+1)
    bounds_by_group.append(
        (values, [np.quantile(values, [0.5 ** (k + 1), 1 - 0.5 ** (k + 1)]) for k in range(1, N_LEVELS + 1)])
    )

# One bar trace per level (floating bars via base), outermost first so the inner boxes sit on top
for k in range(N_LEVELS, 0, -1):
    lowers = np.array([b[k - 1][0] for _, b in bounds_by_group])
    uppers = np.array([b[k - 1][1] for _, b in bounds_by_group])
    fig.add_trace(
        go.Bar(
            x=list(range(len(groups))),
            y=uppers - lowers,
            base=lowers,
            width=max_width * (1 - (k - 1) * 0.15),
            marker={"color": level_colors[k - 1], "line": {"color": INK_SOFT, "width": 0.75}},
            name=level_labels[k - 1],
            legendrank=k,
            customdata=np.column_stack([lowers, uppers]),
            hovertemplate="%{x}<br>"
            + level_labels[k - 1]
            + ": %{customdata[0]:.0f} to %{customdata[1]:.0f} ms<extra></extra>",
        )
    )

# Median marks: one line segment per category in a single trace
medians = [np.median(v) for v, _ in bounds_by_group]
fig.add_trace(
    go.Scatter(
        x=[x for pos in range(len(groups)) for x in (pos - max_width / 2, pos + max_width / 2, None)],
        y=[y for m in medians for y in (m, m, None)],
        mode="lines",
        line={"color": INK, "width": 2.5},
        name="Median",
        legendrank=100,
        hoverinfo="skip",
    )
)

# Observations beyond the deepest letter value
for pos, (name, _) in enumerate(groups):
    values, bounds = bounds_by_group[pos]
    low, high = bounds[-1]
    outliers = values[(values < low) | (values > high)]
    if len(outliers) > MAX_OUTLIERS:
        outliers = jitter_rng.choice(outliers, MAX_OUTLIERS, replace=False)
    fig.add_trace(
        go.Scatter(
            x=pos + jitter_rng.uniform(-0.08, 0.08, size=len(outliers)),
            y=outliers,
            mode="markers",
            marker={"color": BRAND, "size": 6, "opacity": 0.7},
            showlegend=False,
            hovertemplate=f"{name}: %{{y:.0f}} ms<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 120, "t": 70, "b": 60},
    title={
        "text": "boxen-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": ENDPOINT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": list(range(len(groups))),
        "ticktext": [name for name, _ in groups],
        "range": [-0.6, len(groups) - 0.4],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": RESPONSE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    barmode="overlay",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "title": {"text": "Quantile level", "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

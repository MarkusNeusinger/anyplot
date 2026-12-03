""" anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # observations + bias line
ACCENT = IMPRINT_PALETTE[1]  # limits of agreement

# Constants
LOA_Z = 1.96  # 95% limits of agreement: mean difference ± 1.96 SD
UNIT = "mg/dL"

# Columns: set these to your table's column names
METHOD1 = "Lab reference"  # role: method1
METHOD2 = "Handheld meter"  # role: method2

# Data: replace this block with your own table, for example df = pd.read_csv("glucose.csv")
np.random.seed(73)
n_samples = 95
lab = np.random.lognormal(np.log(115), 0.3, n_samples)
handheld = lab - 3.2 + np.random.normal(0, 8, n_samples)
df = pd.DataFrame({METHOD1: lab, METHOD2: handheld})

# Plot: reads only df and the constants above
means = (df[METHOD1] + df[METHOD2]) / 2
differences = df[METHOD1] - df[METHOD2]
mean_diff = differences.mean()
std_diff = differences.std(ddof=1)
upper_loa = mean_diff + LOA_Z * std_diff
lower_loa = mean_diff - LOA_Z * std_diff

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=means,
        y=differences,
        mode="markers",
        marker={"size": 14, "color": BRAND, "opacity": 0.65, "line": {"width": 1.5, "color": PAGE_BG}},
        name="Observations",
        hovertemplate="Mean: %{x:.1f}<br>Difference: %{y:.1f}<extra></extra>",
    )
)

# Mean difference (bias) and the two limits of agreement
fig.add_hline(y=mean_diff, line={"color": BRAND, "width": 3}, layer="below")
fig.add_hline(y=upper_loa, line={"color": ACCENT, "width": 2.5, "dash": "dash"}, layer="below")
fig.add_hline(y=lower_loa, line={"color": ACCENT, "width": 2.5, "dash": "dash"}, layer="below")

# Value labels at the right end of each line, outside the data area
for label_text, label_y, label_color in (
    (f"Mean: {mean_diff:+.1f}".replace("-", "−"), mean_diff, BRAND),
    (f"+1.96 SD: {upper_loa:+.1f}".replace("-", "−"), upper_loa, ACCENT),
    (f"−1.96 SD: {lower_loa:+.1f}".replace("-", "−"), lower_loa, ACCENT),
):
    fig.add_annotation(
        xref="x domain",
        yref="y",
        x=1.0,
        y=label_y,
        xanchor="left",
        yanchor="middle",
        text=label_text,
        showarrow=False,
        font={"size": 13, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=label_color,
        borderwidth=1.5,
        borderpad=4,
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "bland-altman-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": f"Mean of {METHOD1} and {METHOD2} ({UNIT})", "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": f"Difference: {METHOD1} − {METHOD2} ({UNIT})", "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 90, "r": 130, "t": 70, "b": 80},
    hovermode="closest",
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

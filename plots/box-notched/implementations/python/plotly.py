"""anyplot.ai
box-notched: Notched Box Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint style guide — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ARM = "Treatment Arm"  # role: category
PAIN_REDUCTION = "Pain Reduction (VAS points)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
# Clinical trial pain-reduction scores across a placebo-controlled dose-escalation
# study with a standard-care comparator arm.
rng = np.random.default_rng(42)
arm_params = {
    "Placebo": (72, 8, 9),
    "Low Dose": (78, 22, 11),
    "Medium Dose": (85, 35, 13),
    "High Dose": (64, 48, 14),
    "Standard Care": (70, 30, 12),
}
# Extra outliers: placebo non-responders (pain worsened) and dose super-responders
extra_outliers = {"Placebo": [-25, -18], "High Dose": [92, 88], "Standard Care": [-10]}
arm_labels, scores = [], []
for arm, (n, mean, sd) in arm_params.items():
    values = np.append(rng.normal(mean, sd, n), extra_outliers.get(arm, []))
    arm_labels += [arm] * len(values)
    scores += list(values)
df = pd.DataFrame({ARM: arm_labels, PAIN_REDUCTION: scores})


# Plot
groups = {arm: rows[PAIN_REDUCTION].to_numpy() for arm, rows in df.groupby(ARM, sort=False)}
arms = list(groups)

fig = go.Figure()
for i, (arm, values) in enumerate(groups.items()):
    fig.add_trace(
        go.Box(
            y=values,
            x=[arm] * len(values),
            name=arm,
            boxpoints="outliers",
            notched=True,
            notchwidth=0.5,
            whiskerwidth=0.6,
            quartilemethod="linear",
            marker=dict(
                color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], size=10, opacity=0.85, line=dict(color=INK, width=1)
            ),
            line=dict(color=INK, width=2),
            fillcolor=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
            opacity=0.82,
            hovertemplate=f"<b>{arm}</b><br>Pain reduction: %{{y:.1f}} pts<extra></extra>",
        )
    )


# Notch half-width: 1.57 * IQR / sqrt(n), the 95% CI band around the median
def notch_interval(values):
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    half = 1.57 * (q3 - q1) / np.sqrt(len(values))
    return median - half, median + half


# Visual hypothesis test: bracket the arms with the lowest and highest median
# whenever their notches (95% CI around the median) don't overlap - the core
# reason a notched box plot exists.
ranked = sorted(arms, key=lambda arm: np.median(groups[arm]))
low_arm, high_arm = ranked[0], ranked[-1]
notches_overlap = notch_interval(groups[low_arm])[1] >= notch_interval(groups[high_arm])[0]

if len(arms) > 1 and not notches_overlap:
    data_span = df[PAIN_REDUCTION].max() - df[PAIN_REDUCTION].min()
    bracket_y = max(groups[low_arm].max(), groups[high_arm].max()) + 0.06 * data_span
    tick = 0.02 * data_span
    low_x, high_x = arms.index(low_arm), arms.index(high_arm)
    for x0, x1 in [(low_x, low_x), (high_x, high_x), (low_x, high_x)]:
        fig.add_shape(
            type="line",
            xref="x",
            yref="y",
            x0=x0,
            x1=x1,
            y0=bracket_y - tick if x0 == x1 else bracket_y,
            y1=bracket_y,
            line=dict(color=INK_SOFT, width=1.5),
        )
    fig.add_annotation(
        x=(low_x + high_x) / 2,
        y=bracket_y,
        xref="x",
        yref="y",
        yshift=14,
        text="Notches don't overlap → medians differ (p < 0.05)",
        showarrow=False,
        font=dict(size=11, color=INK_SOFT),
    )

# Two-line tick labels surface sample size per arm, tying the chart back to the
# spec's "notch reliability improves with n > 20" note.
tick_text = [f"{arm}<br>n={len(groups[arm])}" for arm in arms]

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="box-notched · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=ARM, font=dict(size=12, color=INK)),
        tickmode="array",
        tickvals=list(range(len(arms))),
        ticktext=tick_text,
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=False,
        linecolor=INK_SOFT,
    ),
    yaxis=dict(
        title=dict(text=PAIN_REDUCTION, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=False,
    margin=dict(l=80, r=40, t=60, b=60),
)

# Save - hard target 3200x1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

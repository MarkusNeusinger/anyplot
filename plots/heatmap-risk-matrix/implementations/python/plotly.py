"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKER_SYMBOLS = ["square", "circle", "diamond", "triangle-up", "cross", "star", "hexagon", "x"]

# Constants
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"]  # rating 1..5
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # rating 1..5
# Risk zones by score = likelihood x impact: (upper score bound, name, score range text, flat cell color, text on it)
ZONES = [
    (4, "Low", "1–4", "#009E73", "#1A1A17"),  # Imprint brand green
    (9, "Medium", "5–9", "#DDCC77", "#1A1A17"),  # Imprint amber anchor
    (16, "High", "10–16", "#BD8233", "#1A1A17"),  # Imprint ochre, the closest member to orange
    (25, "Critical", "20–25", "#AE3030", "#FAF8F1"),  # Imprint matte red
]
ZONE_BORDER = [1.0, 1.5, 2.0, 3.0]  # marker outline width per zone: severity encoded redundantly
# Jitter offsets inside a cell, by number of risks sharing it
JITTER = {
    1: [(0, 0.15)],
    2: [(0, 0.36), (0, -0.38)],  # the lower risk's name sits above its marker
    3: [(-0.22, 0.16), (0.22, 0.16), (0, -0.18)],
    4: [(-0.20, 0.16), (0.20, 0.16), (-0.20, -0.16), (0.20, -0.16)],
}

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    [
        ("Supply Chain", 3, 4, "Operational"),
        ("Data Breach", 2, 5, "Technical"),
        ("Budget Overrun", 4, 3, "Financial"),
        ("Staff Turnover", 3, 3, "Operational"),
        ("Regulatory", 2, 4, "Financial"),
        ("System Outage", 3, 5, "Technical"),
        ("Scope Creep", 5, 2, "Operational"),
        ("Vendor Failure", 2, 3, "Financial"),
        ("Cyber Attack", 4, 5, "Technical"),
        ("Market Shift", 3, 2, "Financial"),
        ("Tech Debt", 5, 3, "Technical"),
        ("Compliance Gap", 2, 4, "Operational"),
    ],
    columns=[RISK, LIKELIHOOD, IMPACT, CATEGORY],
)

# Plot
n_lik, n_imp = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)


def zone_of(score):
    """Index of the risk zone a score falls in."""
    return next((k for k, zone in enumerate(ZONES) if score <= zone[0]), len(ZONES) - 1)


# Risks without a rating have no cell to sit in
df = df.dropna(subset=[LIKELIHOOD, IMPACT])
categories = list(dict.fromkeys(df[CATEGORY]))
category_color = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(categories)}
category_symbol = {c: MARKER_SYMBOLS[i % len(MARKER_SYMBOLS)] for i, c in enumerate(categories)}

# Position within a shared cell, for jitter
cell = [df[LIKELIHOOD], df[IMPACT]]
shared = df.groupby(cell)[RISK].transform("size")
position = df.groupby(cell).cumcount()

fig = go.Figure()

# Colored cell backgrounds with theme-adaptive borders and a score label per cell
for i in range(1, n_lik + 1):
    for j in range(1, n_imp + 1):
        score = i * j
        _, _, _, color, ink_on_cell = ZONES[zone_of(score)]
        fig.add_shape(
            type="rect",
            x0=j - 0.5,
            x1=j + 0.5,
            y0=i - 0.5,
            y1=i + 0.5,
            fillcolor=color,
            line={"color": PAGE_BG, "width": 3},
            layer="below",
        )
        fig.add_annotation(
            x=j + 0.40,
            y=i - 0.49,
            text=f"<b>{score}</b>",
            showarrow=False,
            font={"size": 10, "color": ink_on_cell, "family": "Arial"},
            xanchor="right",
            yanchor="bottom",
        )

# Risk markers: constant size, outline width encodes zone severity
seen = set()
for risk, lik, imp, cat, n, idx in zip(
    df[RISK], df[LIKELIHOOD], df[IMPACT], df[CATEGORY], shared, position, strict=True
):
    lik, imp = int(lik), int(imp)
    jx, jy = JITTER[min(n, 4)][idx % min(n, 4)]
    score = lik * imp
    zone = ZONES[zone_of(score)]
    legend_entry = cat not in seen  # only the first risk of a category enters the legend
    seen.add(cat)

    # Names sit under their marker, inside the cell and clear of the score number in the corner
    label = str(risk).replace(" ", "<br>", 1) if len(str(risk)) > 9 else str(risk)  # long names break onto two lines

    fig.add_annotation(
        x=imp + jx,
        y=lik + jy,
        text=f"<b>{label}</b>",
        showarrow=False,
        yshift=11 if jy < 0 else -11,  # fixed gap to the marker edge, above for a lower marker
        xanchor="center",
        yanchor="bottom" if jy < 0 else "top",
        font={"size": 10, "color": zone[4], "family": "Arial"},
    )
    fig.add_trace(
        go.Scatter(
            x=[imp + jx],
            y=[lik + jy],
            mode="markers",
            marker={
                "size": 14,
                "color": category_color[cat],
                "line": {"color": INK, "width": ZONE_BORDER[zone_of(score)]},
                "symbol": category_symbol[cat],
                "opacity": 0.88,
            },
            name=cat,
            legendgroup=cat,
            showlegend=legend_entry,
            hovertemplate=(
                f"<b>{risk}</b><br>"
                f"{LIKELIHOOD}: {LIKELIHOOD_LEVELS[min(lik, n_lik) - 1]}<br>"
                f"{IMPACT}: {IMPACT_LEVELS[min(imp, n_imp) - 1]}<br>"
                f"Risk Score: {score} ({zone[1]})<br>"
                f"{CATEGORY}: {cat}<extra></extra>"
            ),
        )
    )

# Zone legend entries
for _, zone_name, zone_range, color, _ in ZONES:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": 16, "color": color, "symbol": "square"},
            name=f"{zone_name} ({zone_range})",
            legendgroup="zones",
            legendgrouptitle={"text": "Risk Zones", "font": {"size": 10, "color": INK_SOFT}},
        )
    )

# Layout: square canvas (2400×2400): 600×600 logical × scale 4
title_text = "heatmap-risk-matrix · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    title={
        "text": (
            f"{title_text}<br>"
            f"<sup style='color:{INK_MUTED};font-weight:normal'>"
            f"Enterprise Risk Assessment — Likelihood vs Impact Matrix</sup>"
        ),
        "font": {"size": 16, "color": INK, "family": "Arial"},
        "x": 0.5,
        "xanchor": "center",
        "yanchor": "top",
        "y": 0.965,
    },
    xaxis={
        "title": {"text": f"{IMPACT} Severity →", "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickvals": list(range(1, n_imp + 1)),
        "ticktext": IMPACT_LEVELS,
        "tickfont": {"size": 10, "color": INK_SOFT, "family": "Arial"},
        "range": [0.35, n_imp + 0.65],
        "showgrid": False,
        "zeroline": False,
        "fixedrange": True,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": f"{LIKELIHOOD} →", "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickvals": list(range(1, n_lik + 1)),
        "ticktext": LIKELIHOOD_LEVELS,
        "tickfont": {"size": 10, "color": INK_SOFT, "family": "Arial"},
        "range": [0.35, n_lik + 0.65],
        "showgrid": False,
        "zeroline": False,
        "fixedrange": True,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 1.01,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "tracegroupgap": 8,
        "itemsizing": "constant",
    },
    margin={"l": 95, "r": 135, "t": 56, "b": 72},
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"size": 11, "family": "Arial", "color": INK}},
)

# Save: square canvas, 2400×2400 (600×600 logical × scale 4)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

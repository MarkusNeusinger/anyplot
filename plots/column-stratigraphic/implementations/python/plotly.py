"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
INK_RGB = "26,26,23" if THEME == "light" else "240,239,232"

# Imprint palette, canonical order (brand green first)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constant data-mark styling (kept identical across themes so the column reads the same)
PATTERN_FG = "rgba(26,26,23,0.5)"
BAR_EDGE = "rgba(26,26,23,0.55)"

# Constants: fill patterns approximating FGDC/USGS symbols (dots, dashes, plus grid, diagonals, cross-hatch),
# assigned to lithologies in LITHOLOGY_ORDER (then any further ones in order of appearance),
# as (plotly pattern shape, pattern size)
PATTERNS = [(".", 9), ("-", 7), ("+", 9), ("/", 7), ("x", 11)]
LITHOLOGY_ORDER = ["Sandstone", "Shale", "Limestone", "Siltstone", "Conglomerate"]
# Schematic column geometry on the hidden x axis: centre, bar width, label gaps
COLUMN_X = 1.0
COLUMN_WIDTH = 0.6
LABEL_GAP = 0.08

# Column constants
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age
DEPTH = "Depth (m)"  # role: extra

# Data: synthetic sedimentary section with invented formation names
df = pd.DataFrame(
    [
        (0, 15, "Conglomerate", "Kettledrum Cgl", "Eocene"),
        (15, 30, "Siltstone", "Fort Juniper Fm", "Paleocene"),
        (30, 50, "Shale", "Lockstep Fm", "Late Cretaceous"),
        (50, 62, "Sandstone", "Fiddlehead Ss", "Late Cretaceous"),
        (62, 78, "Shale", "Plumline Sh", "Late Cretaceous"),
        (78, 100, "Limestone", "Noonstone Fm", "Late Cretaceous"),
        (100, 125, "Shale", "Cinderpath Sh", "Late Cretaceous"),
        (125, 148, "Limestone", "Goldcrest Ls", "Late Cretaceous"),
        (148, 170, "Shale", "Gravelpit Sh", "Late Cretaceous"),
        (170, 195, "Sandstone", "Doorstep Fm", "Late Cretaceous"),
    ],
    columns=[TOP, BOTTOM, LITHOLOGY, FORMATION, AGE],
)

# Plot
lithologies = [lith for lith in LITHOLOGY_ORDER if lith in set(df[LITHOLOGY])]
lithologies += [lith for lith in df[LITHOLOGY].unique() if lith not in lithologies]
styles = {
    lith: {
        "color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        "shape": PATTERNS[i % len(PATTERNS)][0],
        "size": PATTERNS[i % len(PATTERNS)][1],
    }
    for i, lith in enumerate(lithologies)
}

# Age periods in stratigraphic order, spanning the depth of their layers
periods = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max")).reset_index()

col_x0 = COLUMN_X - COLUMN_WIDTH / 2
col_x1 = COLUMN_X + COLUMN_WIDTH / 2
shade_x0 = col_x0 - 0.08
shade_x1 = col_x1 + 0.08
depth_min = df[TOP].min()
depth_max = df[BOTTOM].max()
pad = (depth_max - depth_min) * 0.015

fig = go.Figure()

# Subtle age-period background shading, deepening with each younger period (top -> bottom)
for i, period in periods.iterrows():
    fig.add_shape(
        type="rect",
        x0=shade_x0,
        x1=shade_x1,
        y0=period["top"],
        y1=period["bottom"],
        fillcolor=f"rgba({INK_RGB},{0.035 + 0.025 * i:.3f})",
        line={"width": 0},
        layer="below",
    )

# Age boundary lines (heavier dotted lines at period transitions)
for boundary_depth in periods["top"].iloc[1:]:
    fig.add_shape(
        type="line",
        x0=shade_x0,
        x1=shade_x1,
        y0=boundary_depth,
        y1=boundary_depth,
        line={"color": INK_SOFT, "width": 2, "dash": "dot"},
        layer="above",
    )

# Layer bars with a single-line formation label to the right of the column
for _, layer in df.iterrows():
    style = styles[layer[LITHOLOGY]]
    thickness = layer[BOTTOM] - layer[TOP]

    fig.add_trace(
        go.Bar(
            x=[COLUMN_X],
            y=[thickness],
            base=layer[TOP],
            orientation="v",
            marker={
                "color": style["color"],
                "pattern": {"shape": style["shape"], "size": style["size"], "solidity": 0.6, "fgcolor": PATTERN_FG},
                "line": {"color": BAR_EDGE, "width": 1.5},
            },
            width=COLUMN_WIDTH,
            showlegend=False,
            hovertemplate=(
                f"<b>{layer[FORMATION]}</b><br>"
                f"Lithology: {layer[LITHOLOGY]}<br>"
                f"Depth: {layer[TOP]}-{layer[BOTTOM]} m<br>"
                f"Thickness: {thickness} m<br>"
                f"Age: {layer[AGE]}"
                "<extra></extra>"
            ),
        )
    )

    fig.add_annotation(
        x=shade_x1 + LABEL_GAP,
        y=(layer[TOP] + layer[BOTTOM]) / 2,
        text=f"<b>{layer[FORMATION]}</b>  <i>{layer[LITHOLOGY]}</i>",
        showarrow=False,
        font={"size": 11, "color": INK},
        xanchor="left",
        yanchor="middle",
    )

# Age period labels on the left side, clear of the depth axis line
for _, period in periods.iterrows():
    fig.add_annotation(
        x=shade_x0 - LABEL_GAP / 2,
        y=(period["top"] + period["bottom"]) / 2,
        text=f"<b>{period[AGE]}</b>",
        showarrow=False,
        font={"size": 11, "color": INK_SOFT},
        xanchor="right",
        yanchor="middle",
    )

# Legend proxy traces for lithology types with pattern swatches
for lith, style in styles.items():
    fig.add_trace(
        go.Bar(
            x=[None],
            y=[None],
            marker={
                "color": style["color"],
                "pattern": {"shape": style["shape"], "size": style["size"], "solidity": 0.6, "fgcolor": PATTERN_FG},
                "line": {"color": BAR_EDGE, "width": 1},
            },
            name=lith,
            showlegend=True,
        )
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "column-stratigraphic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    yaxis={
        "title": {"text": DEPTH, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [depth_max + pad, depth_min - pad],
        "dtick": 20,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "side": "left",
    },
    xaxis={
        "showticklabels": False,
        "showgrid": False,
        "zeroline": False,
        "range": [shade_x0 - 0.45, 2.2],
        "fixedrange": True,
    },
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    barmode="overlay",
    bargap=0,
    legend={
        "title": {"text": f"<b>{LITHOLOGY}</b>", "font": {"size": 13, "color": INK}},
        "font": {"size": 11, "color": INK_SOFT},
        "x": 1.01,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 150, "t": 80, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

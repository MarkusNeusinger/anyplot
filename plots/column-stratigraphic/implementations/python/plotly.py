"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PATTERN_FG = "rgba(26,26,23,0.5)"  # pattern strokes and bar edges stay identical across themes
BAR_EDGE = "rgba(26,26,23,0.55)"
# Lithology symbols approximating FGDC/USGS map symbols: (fill pattern, pattern size, Imprint color position)
LITHOLOGY_STYLE = {
    "Sandstone": (".", 9, 0),
    "Shale": ("-", 7, 1),
    "Limestone": ("+", 9, 2),
    "Siltstone": ("/", 7, 3),
    "Conglomerate": ("x", 11, 5),
}
FALLBACK_SHAPES = ["|", "\\", "."]
BAR_X = 1.0  # schematic column position and width
BAR_WIDTH = 0.6
AGE_ALPHA_START = 0.035  # age shading deepens with each younger period (top -> bottom)
AGE_ALPHA_STEP = 0.025

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age

# Data: replace this block with your own table, for example df = pd.read_csv("section.csv")
# Synthetic sedimentary section based on Western Interior Seaway formations
df = pd.DataFrame(
    {
        TOP: [0, 15, 30, 50, 62, 78, 100, 125, 148, 170],
        BOTTOM: [15, 30, 50, 62, 78, 100, 125, 148, 170, 195],
        LITHOLOGY: [
            "Sandstone",
            "Shale",
            "Limestone",
            "Shale",
            "Siltstone",
            "Limestone",
            "Sandstone",
            "Conglomerate",
            "Shale",
            "Sandstone",
        ],
        FORMATION: [
            "Dakota Fm",
            "Graneros Sh",
            "Greenhorn Ls",
            "Carlile Sh",
            "Niobrara Fm",
            "Fort Hays Ls",
            "Fox Hills Ss",
            "Lance Fm",
            "Fort Union Fm",
            "Wasatch Fm",
        ],
        AGE: ["Late Cretaceous"] * 6 + ["Maastrichtian"] * 2 + ["Paleocene", "Eocene"],
    }
)

# Plot
# Fill style per lithology: known symbols first, then a pattern and palette color by order of appearance
styles = {}
for i, lithology in enumerate(df[LITHOLOGY].drop_duplicates()):
    shape, size, color_pos = LITHOLOGY_STYLE.get(lithology, (FALLBACK_SHAPES[i % len(FALLBACK_SHAPES)], 9, i))
    styles[lithology] = {
        "color": IMPRINT_PALETTE[color_pos % len(IMPRINT_PALETTE)],
        "pattern": {"shape": shape, "size": size, "solidity": 0.6, "fgcolor": PATTERN_FG},
    }


# Consecutive layers of one age form a period group
age_groups = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max")).reset_index()
depth_min, depth_max = df[TOP].min(), df[BOTTOM].max()
pad = (depth_max - depth_min) * 0.015
shade_x0, shade_x1 = BAR_X - 0.38, BAR_X + 0.38

fig = go.Figure()

# Subtle age-period background shading
for i, group in age_groups.iterrows():
    fig.add_shape(
        type="rect",
        x0=shade_x0,
        x1=shade_x1,
        y0=group["top"],
        y1=group["bottom"],
        fillcolor=f"rgba({INK_RGB},{AGE_ALPHA_START + AGE_ALPHA_STEP * i:.3f})",
        line={"width": 0},
        layer="below",
    )

# Age boundary lines (heavier dotted lines at period transitions)
for boundary_depth in age_groups["top"].iloc[1:]:
    fig.add_shape(
        type="line",
        x0=shade_x0,
        x1=shade_x1,
        y0=boundary_depth,
        y1=boundary_depth,
        line={"color": INK_SOFT, "width": 2, "dash": "dot"},
        layer="above",
    )

# Layer bars
for _, layer in df.iterrows():
    style = styles[layer[LITHOLOGY]]
    thickness = layer[BOTTOM] - layer[TOP]
    mid_depth = (layer[TOP] + layer[BOTTOM]) / 2

    fig.add_trace(
        go.Bar(
            x=[BAR_X],
            y=[thickness],
            base=layer[TOP],
            orientation="v",
            marker={"color": style["color"], "pattern": style["pattern"], "line": {"color": BAR_EDGE, "width": 1.5}},
            width=BAR_WIDTH,
            showlegend=False,
            hovertemplate=(
                f"<b>{layer[FORMATION]}</b><br>"
                f"{LITHOLOGY}: {layer[LITHOLOGY]}<br>"
                f"Depth: {layer[TOP]}-{layer[BOTTOM]} m<br>"
                f"Thickness: {thickness} m<br>"
                f"{AGE}: {layer[AGE]}"
                "<extra></extra>"
            ),
        )
    )

    # Formation name + lithology label (right of the column)
    fig.add_annotation(
        x=shade_x1 + 0.08,
        y=mid_depth,
        text=f"<b>{layer[FORMATION]}</b><br><i>{layer[LITHOLOGY]}</i>",
        showarrow=False,
        font={"size": 11, "color": INK},
        xanchor="left",
        yanchor="middle",
    )

# Age period labels on the left side
for _, group in age_groups.iterrows():
    fig.add_annotation(
        x=shade_x0 - 0.08,
        y=(group["top"] + group["bottom"]) / 2,
        text=f"<b>{group[AGE]}</b>",
        showarrow=False,
        font={"size": 11, "color": INK_SOFT},
        xanchor="right",
        yanchor="middle",
    )

# Legend for lithology types with pattern swatches
for lithology, style in styles.items():
    fig.add_trace(
        go.Bar(
            x=[None],
            y=[None],
            marker={"color": style["color"], "pattern": style["pattern"], "line": {"color": BAR_EDGE, "width": 1}},
            name=lithology,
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
        "title": {"text": "Depth (m)", "font": {"size": 12, "color": INK}},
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
        "range": [BAR_X - 0.7, BAR_X + 1.2],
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
        "x": 0.99,
        "y": 0.99,
        "xanchor": "right",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 140, "r": 40, "t": 80, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

"""anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# DNA sequence logo colors, matching biological convention: A green, C blue, G ochre, T red
DNA_COLORS = {"A": "#009E73", "C": "#4467A3", "G": "#BD8233", "T": "#AE3030"}

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Letter"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("motif.csv")
# Transcription factor binding site motif, 10 positions; each row of the matrix is A, C, G, T frequencies
pwm = [
    [0.05, 0.80, 0.05, 0.10],
    [0.10, 0.15, 0.10, 0.65],
    [0.02, 0.96, 0.01, 0.01],
    [0.25, 0.25, 0.25, 0.25],
    [0.70, 0.05, 0.15, 0.10],
    [0.10, 0.10, 0.70, 0.10],
    [0.001, 0.001, 0.001, 0.997],
    [0.60, 0.15, 0.15, 0.10],
    [0.10, 0.10, 0.65, 0.15],
    [0.15, 0.55, 0.10, 0.20],
]
df = pd.DataFrame(
    [(p + 1, letter, f) for p, row in enumerate(pwm) for letter, f in zip("ACGT", row, strict=True)],
    columns=[POSITION, LETTER, FREQUENCY],
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=POSITION, columns=LETTER, values=FREQUENCY, sort=False)
letters = list(table.columns)
positions = list(table.index)
freqs = table.to_numpy()

# Information content: IC = log2(alphabet size) + sum(f * log2(f)) bits, 2 bits at most for DNA
max_bits = np.log2(len(letters))
safe = np.where(freqs > 0, freqs, 1.0)
info_content = np.maximum(0.0, max_bits + np.nansum(freqs * np.log2(safe), axis=1))

# Letter heights = frequency * information content at each position
letter_heights = freqs * info_content[:, np.newaxis]

# SVG glyph paths in normalized 0-1 unit square (x: 0=left, 1=right; y: 0=bottom, 1=top)


def ring_points(rx, ry, start, stop, n=40):
    """Points of an ellipse centred in the unit square, from angle start to stop (degrees, y up)."""
    t = np.radians(np.linspace(start, stop, n))
    return list(zip(0.5 + rx * np.cos(t), 0.5 + ry * np.sin(t), strict=True))


def to_path(points):
    """Closed SVG path through points."""
    return "M " + " L ".join(f"{x:.4f} {y:.4f}" for x, y in points) + " Z"


# C: elliptical ring open to the right, touching y=0 and y=1 exactly so it fills its slot
C_OUTER, C_INNER = (0.45, 0.5), (0.25, 0.3)
C_PATH = to_path(ring_points(*C_OUTER, 40, 320) + ring_points(*C_INNER, 320, 40))
# G: the same ring continued up to the right-hand middle, with the crossbar joined to the lower arm in one outline
G_PATH = to_path(
    ring_points(*C_OUTER, 40, 360) + [(0.95, 0.58), (0.52, 0.58), (0.52, 0.45)] + ring_points(*C_INNER, 350.4, 40)
)
GLYPH_PATHS = {
    # A: apex at top (y=1), legs at bottom (y=0), crossbar at y≈0.3, inner hole above crossbar
    "A": "M 0.5 1 L 0.05 0 L 0.25 0 L 0.35 0.3 L 0.65 0.3 L 0.75 0 L 0.95 0 L 0.5 1 Z "
    "M 0.4 0.48 L 0.6 0.48 L 0.55 0.62 L 0.45 0.62 Z",
    "C": C_PATH,
    "G": G_PATH,
    # T: crossbar at top (y=0.76–1), stem extends down to y=0
    "T": "M 0.05 1 L 0.05 0.76 L 0.38 0.76 L 0.38 0 L 0.62 0 L 0.62 0.76 L 0.95 0.76 L 0.95 1 Z",
}

fig = go.Figure()
BAR_HALF_W = 0.38
colors = {letter: DNA_COLORS.get(letter, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, letter in enumerate(letters)}

for pos, position in enumerate(positions):
    sorted_idx = np.argsort(letter_heights[pos])
    y_bottom = 0.0

    for idx in sorted_idx:
        h = float(letter_heights[pos][idx])
        if not h >= 0.005:
            continue
        letter = letters[idx]

        # Invisible bar carries hover tooltip for the nucleotide at this position
        fig.add_trace(
            go.Bar(
                x=[position],
                y=[h],
                base=y_bottom,
                width=BAR_HALF_W * 2,
                marker={"color": "rgba(0,0,0,0)", "line": {"width": 0}},
                showlegend=False,
                hovertemplate=(
                    f"<b>{POSITION} {position}</b><br>"
                    f"Nucleotide: {letter}<br>"
                    f"{FREQUENCY}: {freqs[pos][idx]:.0%}<br>"
                    f"Height: {h:.3f} bits<extra></extra>"
                ),
            )
        )

        # Transform normalized glyph path into data coordinates: numbers alternate x, y
        out, k, x0 = [], 0, position - BAR_HALF_W
        for token in GLYPH_PATHS.get(letter, GLYPH_PATHS["T"]).split():
            if token.isalpha():
                out.append(token)
                k = 0
                continue
            if k % 2 == 0:
                out.append(f"{x0 + float(token) * 2 * BAR_HALF_W:.4f}")
            else:
                out.append(f"{y_bottom + float(token) * h:.4f}")
            k += 1

        fig.add_shape(
            type="path",
            path=" ".join(out),
            fillcolor=colors[letter],
            line={"width": 0.3, "color": colors[letter]},
            layer="above",
            xref="x",
            yref="y",
        )
        y_bottom += h

# Legend entries (one square marker per nucleotide)
for letter in letters:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"size": 18, "color": colors[letter], "symbol": "square"},
            name=f"  {letter}  ",
            showlegend=True,
        )
    )

title_text = "sequence-logo-basic · python · plotly · anyplot.ai"
n = len(title_text)
title_size = max(11, round(16 * (67 / n if n > 67 else 1.0)))

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template=None,
    barmode="overlay",
    bargap=0,
    title={
        "text": title_text,
        "font": {"size": title_size, "family": "Arial, Helvetica, sans-serif", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": POSITION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": positions,
        "showline": True,
        "linewidth": 1.5,
        "linecolor": INK_SOFT,
        "mirror": False,
        "showgrid": False,
        "zeroline": False,
        "ticks": "outside",
        "ticklen": 6,
        "tickwidth": 1.2,
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Information content (bits)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, max_bits * 1.075],
        "showline": True,
        "linewidth": 1.5,
        "linecolor": INK_SOFT,
        "mirror": False,
        "gridwidth": 0.5,
        "gridcolor": GRID,
        "zeroline": True,
        "zerolinewidth": 1.5,
        "zerolinecolor": INK_SOFT,
        "ticks": "outside",
        "ticklen": 6,
        "tickwidth": 1.2,
        "tickcolor": INK_SOFT,
        "dtick": 0.5,
    },
    legend={
        "font": {"size": 10, "family": "Arial Black, Impact, sans-serif", "color": INK_SOFT},
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.04,
        "xanchor": "center",
        "x": 0.5,
        "bgcolor": "rgba(0,0,0,0)",
        "tracegroupgap": 20,
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hoverlabel={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "font": {"size": 12, "family": "Arial, sans-serif", "color": INK},
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

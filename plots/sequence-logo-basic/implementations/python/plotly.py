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


# Glyph outlines as polygons in a 0-1 unit square (x: 0=left, 1=right; y: 0=bottom, 1=top).
# A hole is a ring wound the opposite way, so the fill leaves it open.
def arc(rx, ry, start, stop, n=40):
    angle = np.radians(np.linspace(start, stop, n))
    return list(zip(0.5 + rx * np.cos(angle), 0.5 + ry * np.sin(angle), strict=True))


C_OUTER = arc(0.49, 0.5, 38, 322)
C_INNER = arc(0.27, 0.31, 322, 38)
G_OUTER = arc(0.49, 0.5, 38, 350)
G_INNER = arc(0.27, 0.31, 350, 38)
G_BAR_Y = G_INNER[0][1]
GLYPHS = {
    "A": [
        [(0.5, 1), (0.03, 0), (0.24, 0), (0.34, 0.26), (0.66, 0.26), (0.76, 0), (0.97, 0)],
        [(0.41, 0.43), (0.5, 0.74), (0.59, 0.43)],
    ],
    "C": [C_OUTER + C_INNER],
    "G": [G_OUTER + [(G_OUTER[-1][0], 0.57), (0.52, 0.57), (0.52, G_BAR_Y)] + G_INNER],
    "T": [[(0.04, 1), (0.04, 0.78), (0.38, 0.78), (0.38, 0), (0.62, 0), (0.62, 0.78), (0.96, 0.78), (0.96, 1)]],
}

fig = go.Figure()
BAR_HALF_W = 0.38
colors = {letter: DNA_COLORS.get(letter, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, letter in enumerate(letters)}

# Legend entries: one filled swatch per nucleotide, grouped with that letter's glyphs
for letter in letters:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="lines",
            fill="toself",
            fillcolor=colors[letter],
            line={"width": 0, "color": colors[letter]},
            name=letter,
            legendgroup=letter,
        )
    )

for pos, position in enumerate(positions):
    sorted_idx = np.argsort(letter_heights[pos])
    y_bottom = 0.0

    for idx in sorted_idx:
        h = float(letter_heights[pos][idx])
        if not h >= 0.005:
            continue
        letter = letters[idx]

        # Scale each ring of the glyph into data coordinates; None lifts the pen between rings
        x_out, y_out = [], []
        for ring in GLYPHS.get(letter, GLYPHS["T"]):
            for gx, gy in ring + ring[:1]:
                x_out.append(position - BAR_HALF_W + gx * 2 * BAR_HALF_W)
                y_out.append(y_bottom + gy * h)
            x_out.append(None)
            y_out.append(None)

        fig.add_trace(
            go.Scatter(
                x=x_out,
                y=y_out,
                mode="lines",
                fill="toself",
                fillcolor=colors[letter],
                line={"width": 0.4, "color": colors[letter]},
                hoveron="fills",
                legendgroup=letter,
                showlegend=False,
                name=letter,
                hovertemplate=(
                    f"<b>{POSITION} {position}</b><br>"
                    f"Nucleotide: {letter}<br>"
                    f"{FREQUENCY}: {freqs[pos][idx]:.0%}<br>"
                    f"Height: {h:.3f} bits<extra></extra>"
                ),
            )
        )
        y_bottom += h

title_text = "sequence-logo-basic · python · plotly · anyplot.ai"
n = len(title_text)
title_size = max(11, round(16 * (67 / n if n > 67 else 1.0)))

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template=None,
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
        "font": {"size": 12, "family": "Arial Black, Impact, sans-serif", "color": INK_SOFT},
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.04,
        "xanchor": "center",
        "x": 0.5,
        "bgcolor": "rgba(0,0,0,0)",
        "itemwidth": 30,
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

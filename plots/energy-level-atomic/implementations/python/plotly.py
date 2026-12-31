"""anyplot.ai
energy-level-atomic: Atomic Energy Level Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
HC_EV_NM = 1239.84  # photon energy times wavelength, eV·nm
IONIZATION = 0.0  # energy of the ionization limit (n → ∞), eV
CROWDED = 0.05  # levels within this share of the ground-state depth of the limit are labelled together
GREEK = "αβγδεζηθικλμνξοπρστυφχψω"  # the lines of a series by growing energy gap
# Spectral regions by wavelength in nm, each below its upper bound, with the arrow color of the region. Semantic
# exception of the style guide: UV purple, visible green, infrared red.
REGIONS = [
    (400, "Ultraviolet", IMPRINT_PALETTE[1]),
    (700, "Visible", IMPRINT_PALETTE[0]),
    (float("inf"), "Infrared", IMPRINT_PALETTE[4]),
]
# Hydrogen's named spectral series in the order of the level their lines share, from the ground state up: name and
# line-label prefix (Ly-α, Hα, Pa-α); a series on a higher level is named after that level
HYDROGEN_SERIES = [("Lyman", "Ly-"), ("Balmer", "H"), ("Paschen", "Pa-"), ("Brackett", "Br-"), ("Pfund", "Pf-")]
ARROW_SPACING = 0.06  # schematic horizontal gap between neighboring arrows of a series
LINE_LEFT, LINE_RIGHT = 0.14, 0.88  # schematic extent of each level line
SERIES_LEFT, SERIES_RIGHT = 0.145, 0.895  # schematic band the series share, one equal column each

# Columns: set these to your table's column names
LEVEL = "Level"  # role: level
ENERGY = "Energy (eV)"  # role: energy
TRANSITION_TO = "Transition to"  # role: transition_to
WAVELENGTH = "Wavelength (nm)"  # role: wavelength

# Data: hydrogen levels, E_n = -13.6 / n² eV, with the emission lines of the Lyman, Balmer and Paschen series;
# replace with your own table, one row per level and one more per further transition that starts at it
energy_of = {n: -13.6 / n**2 for n in range(1, 7)}
ends_on = {1: [None], 2: [1], 3: [1, 2], 4: [1, 2, 3], 5: [2, 3], 6: [2]}  # the levels each level's lines run down to
rows = [(n, m) for n, targets in ends_on.items() for m in targets]
df = pd.DataFrame(
    {
        LEVEL: [f"n = {n}" for n, _ in rows],
        ENERGY: [energy_of[n] for n, _ in rows],
        TRANSITION_TO: [None if m is None else f"n = {m}" for _, m in rows],
        WAVELENGTH: [None if m is None else HC_EV_NM / (energy_of[n] - energy_of[m]) for n, m in rows],
    }
)

# Plot: reads only df and the constants above
level_energy = df.groupby(LEVEL, sort=False)[ENERGY].first()  # one energy per level, in the table's order
energies = dict(zip(range(1, len(level_energy) + 1), level_energy, strict=True))
levels = dict(zip(range(1, len(level_energy) + 1), level_energy.index, strict=True))
depth = IONIZATION - df[ENERGY].min()  # ground-state depth sets all vertical offsets
crowded = [n for n, e in energies.items() if e > IONIZATION - CROWDED * depth]
crowded_label = ", ".join(levels[n] for n in crowded)

fig = go.Figure()

# Energy level lines
for n, energy in energies.items():
    fig.add_trace(
        go.Scatter(
            x=[LINE_LEFT, LINE_RIGHT],
            y=[energy, energy],
            mode="lines",
            line={"color": INK_SOFT, "width": 1.5},
            showlegend=False,
            hovertemplate=f"<b>{levels[n]}</b><br>E = {energy:.2f} eV<extra></extra>",
        )
    )

# Ionization limit: dashed muted line
fig.add_trace(
    go.Scatter(
        x=[LINE_LEFT, LINE_RIGHT],
        y=[IONIZATION, IONIZATION],
        mode="lines",
        line={"color": INK_MUTED, "width": 2, "dash": "dash"},
        showlegend=False,
        hovertemplate=f"<b>Ionization Limit</b><br>E = {IONIZATION:g} eV  (n → ∞)<extra></extra>",
    )
)

# Separated levels get their own labels on both sides; the crowded ones share one label, led to their lines
for n, energy in energies.items():
    if n in crowded:
        continue
    fig.add_annotation(
        x=LINE_RIGHT + 0.02,
        y=energy,
        text=f"<b>{levels[n]}</b>",
        showarrow=False,
        font={"size": 12, "color": INK_SOFT},
        xanchor="left",
        yanchor="middle",
    )
    fig.add_annotation(
        x=LINE_LEFT - 0.02,
        y=energy,
        text=f"<b>{energy:.2f}</b> eV",
        showarrow=False,
        font={"size": 12, "color": INK_MUTED},
        xanchor="right",
        yanchor="middle",
    )
if crowded:
    fig.add_annotation(
        x=LINE_RIGHT + 0.005,
        y=sum(energies[n] for n in crowded) / len(crowded),
        ax=44,
        ay=-6,
        text=f"<b>{crowded_label}</b>",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1,
        arrowcolor=INK_MUTED,
        font={"size": 11, "color": INK_SOFT},
        xanchor="left",
        yanchor="middle",
    )
fig.add_annotation(
    x=LINE_LEFT - 0.02,
    y=IONIZATION,
    text=f"<b>{IONIZATION:g}</b> eV",
    showarrow=False,
    font={"size": 12, "color": INK_MUTED},
    xanchor="right",
    yanchor="middle",
)
fig.add_annotation(
    x=LINE_RIGHT,
    y=IONIZATION,
    yshift=3,
    text="<i>Ionization limit</i>",
    showarrow=False,
    font={"size": 12, "color": INK_MUTED},
    xanchor="right",
    yanchor="bottom",
)

# Transitions: every row with a target level is one arrow, colored by the spectral region of its wavelength. The
# lines that share their lower level form a series in its own column of the diagram: the series nearest the ground
# state first, its lines by growing energy gap (α, β, ...)
energy_at = level_energy.dropna().to_dict()
ranked = sorted(energy_at.values())
lines = []
for level, target, wavelength in df[[LEVEL, TRANSITION_TO, WAVELENGTH]].itertuples(index=False):
    e_from, e_to = energy_at.get(level), energy_at.get(target)
    if e_from is None or e_to is None:
        continue  # a row without a transition, or one to a level the table does not place
    region, color = next(
        ((name, color) for bound, name, color in REGIONS if pd.notna(wavelength) and wavelength < bound),
        (None, INK_SOFT),
    )
    lines.append(
        {
            "lower": target if e_to < e_from else level,
            "path": f"{level} → {target}",
            "e_from": e_from,
            "e_to": e_to,
            "gap": abs(e_from - e_to),
            "wavelength": wavelength,
            "region": region,
            "color": color,
        }
    )
lines.sort(key=lambda line: (energy_at[line["lower"]], line["gap"]))
series = {}
for line in lines:
    series.setdefault(line["lower"], []).append(line)
centers = {
    lower: SERIES_LEFT + (i + 0.5) * (SERIES_RIGHT - SERIES_LEFT) / len(series) for i, lower in enumerate(series)
}
names = {}
for lower in series:
    rank = ranked.index(energy_at[lower])  # how many levels lie below the shared level
    names[lower] = HYDROGEN_SERIES[rank] if rank < len(HYDROGEN_SERIES) else (lower, "")

for lower, members in series.items():
    prefix = names[lower][1]
    for k, line in enumerate(members):
        x = centers[lower] + (k - (len(members) - 1) / 2) * ARROW_SPACING
        e_from, e_to, wavelength = line["e_from"], line["e_to"], line["wavelength"]
        # The shaft starts on the line it leaves and the tip ends on the line it reaches; an emission points down, an
        # absorption up. The shaft is a data-space line, so its ends are exactly on the two levels; the annotation adds
        # only the arrowhead, its tip on the level reached, and its own tail hides under the shaft
        fig.add_trace(
            go.Scatter(
                x=[x, x],
                y=[e_from, e_to],
                mode="lines",
                line={"color": line["color"], "width": 2.5},
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_annotation(
            x=x,
            y=e_to,
            ax=x,
            ay=(e_from + e_to) / 2,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.6,
            arrowwidth=2.5,
            standoff=0,
            arrowcolor=line["color"],
            text="",
        )
        mid = (e_from + e_to) / 2
        label = f"{prefix}{GREEK[k]}" if pd.isna(wavelength) else f"{prefix}{GREEK[k]} {wavelength:.0f} nm"
        # Vertical labels keep neighboring arrows apart: the ground-state series' labels run beside their arrow, the
        # shorter series hang in the empty space below the second level's line
        if energy_at[lower] == ranked[0]:
            lx, ly, anchor = x - 0.016, mid, "middle"
        else:
            lx, ly, anchor = x, ranked[1] - 0.03 * depth, "top"
        fig.add_annotation(
            x=lx, y=ly, text=label, textangle=-90, showarrow=False, font={"size": 11, "color": INK_SOFT}, yanchor=anchor
        )
        line.update(x=x, mid=mid)

# Invisible hover targets at transition midpoints for HTML interactivity
for lower, members in series.items():
    name = names[lower][0]
    fig.add_trace(
        go.Scatter(
            x=[line["x"] for line in members],
            y=[line["mid"] for line in members],
            mode="markers",
            marker={"size": 30, "opacity": 0},
            showlegend=False,
            hovertext=[
                f"<b>{name} Series</b><br>{line['path']}<br>λ = {line['wavelength']:.1f} nm<br>ΔE = {line['gap']:.2f} eV"
                for line in members
            ],
            hoverinfo="text",
        )
    )

# Series captions under their columns, below the ground state: the series' name and the spectral regions of its lines
for lower, members in series.items():
    name = names[lower][0]
    regions = " / ".join(dict.fromkeys(line["region"] for line in members if line["region"]))
    fig.add_annotation(
        x=centers[lower],
        y=0,
        yref="paper",
        yshift=-6,
        yanchor="top",
        text=f"<b>{name}</b><br><i>{regions}</i>",
        showarrow=False,
        font={"size": 13, "color": INK},
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "energy-level-atomic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"visible": False, "range": [0, 1], "fixedrange": True},
    yaxis={
        "title": {"text": ENERGY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [IONIZATION - 1.04 * depth, IONIZATION + 0.06 * depth],
        "zeroline": False,
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 120, "r": 140, "t": 60, "b": 64},
    showlegend=False,
)

# Save: canonical 3200×1800 landscape canvas
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

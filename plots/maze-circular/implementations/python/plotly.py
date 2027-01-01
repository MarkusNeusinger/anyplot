"""anyplot.ai
maze-circular: Circular Maze Puzzle
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ACCENT = IMPRINT_PALETTE[0]

# Data: the maze is generated from these parameters (seed, sectors per ring from the goal ring outward)
SEED = 42
SECTORS = [6, 12, 12, 24, 24, 24, 24]
NUM_RINGS = len(SECTORS)
GOAL_RING_R = 2.0  # outer radius of the goal ring; every other ring is one unit wide
rng = np.random.default_rng(SEED)

# Geometry in ring units: ring k spans r_in[k]..r_out[k]; ring 0 is the disc around the goal
r_out = [GOAL_RING_R + k for k in range(NUM_RINGS)]
r_in = [0.0] + r_out[:-1]
OUTER_R = r_out[-1]

# Passages. radial_open[r][s]: no wall between sector s and s+1 of ring r.
# arc_open[r][j]: opening in the circle between ring r and r+1, one sector of ring r+1 wide.
# Sector counts nest exactly (each sector of a ring holds a whole number of the next ring's sectors),
# so an opening always joins exactly two cells.
radial_open = [np.zeros(n, dtype=bool) for n in SECTORS]
arc_open = [np.zeros(SECTORS[r + 1], dtype=bool) for r in range(NUM_RINGS - 1)]

# Depth-first carve over the rings outside the goal ring, starting at the entry cell: a spanning tree
entry_cell = (NUM_RINGS - 1, 0)
parent = {entry_cell: None}
stack = [entry_cell]
while stack:
    r, s = stack[-1]
    n = SECTORS[r]
    options = [(r, (s + 1) % n, radial_open[r], s), (r, (s - 1) % n, radial_open[r], (s - 1) % n)]
    if r >= 2:
        options.append((r - 1, s // (n // SECTORS[r - 1]), arc_open[r - 1], s))
    if r < NUM_RINGS - 1:
        per_cell = SECTORS[r + 1] // n
        options += [(r + 1, s * per_cell + i, arc_open[r], s * per_cell + i) for i in range(per_cell)]
    fresh = [o for o in options if (o[0], o[1]) not in parent]
    if not fresh:
        stack.pop()
        continue
    nr, ns, flags, idx = fresh[rng.integers(len(fresh))]
    flags[idx] = True
    parent[(nr, ns)] = (r, s)
    stack.append((nr, ns))

# Goal ring: its six sectors share the goal disc, joined except for one closed radial wall that keeps
# clear of the GOAL label below the star. It has exactly one opening, away from that label.
radial_open[0][:] = True
radial_open[0][rng.choice([0, 1, 2, 5])] = False
ring1_centers = (np.arange(SECTORS[1]) + 0.5) * 360 / SECTORS[1]
away_from_label = np.abs(ring1_centers - 270) > 45
goal_gate = int(rng.choice(np.flatnonzero(away_from_label)))
arc_open[0][goal_gate] = True

# The unique route, read back from the carve tree: entry cell -> ... -> ring-1 cell at the goal opening
route_cells = [(1, goal_gate)]
while parent[route_cells[-1]] is not None:
    route_cells.append(parent[route_cells[-1]])
route_cells.reverse()

# Plot: reads only the passages and geometry above
WALL_W = 3
ARROW_TAIL_R = OUTER_R + 1.1
GOAL_DISC_R = 0.3 * GOAL_RING_R
r_mid = [(a + b) / 2 for a, b in zip(r_in, r_out, strict=True)]
entry_angle = np.pi / SECTORS[-1]

# Route as polar waypoints: along a ring's middle, across a wall only at an opening, radially through it
theta = entry_angle
waypoints = [(ARROW_TAIL_R, theta), (r_mid[-1], theta)]
for (ar, a_s), (br, b_s) in zip(route_cells, route_cells[1:], strict=False):
    n_a, n_b = SECTORS[ar], SECTORS[br]
    if ar == br:
        theta += 2 * np.pi / n_a * (1 if b_s == (a_s + 1) % n_a else -1)
        waypoints.append((r_mid[ar], theta))
        continue
    shift = 2 * np.pi * ((b_s + 0.5) / n_b - (a_s + 0.5) / n_a)
    cross = theta + shift if n_b > n_a else theta
    if cross != theta:
        waypoints.append((r_mid[ar], cross))
    waypoints.append((r_mid[br], cross))
    theta += shift
    if theta != cross:
        waypoints.append((r_mid[br], theta))
waypoints.append((0.0, theta))
legs = [
    (np.linspace(r0, r1, 40), np.linspace(t0, t1, 40))
    for (r0, t0), (r1, t1) in zip(waypoints, waypoints[1:], strict=False)
]
route_r = np.concatenate([leg[0] for leg in legs])
route_t = np.concatenate([leg[1] for leg in legs])


def arc_runs(radius, is_open):
    """Polyline of a circle's closed arcs; NaN breaks the line at every opening."""
    n = len(is_open)
    first = int(np.argmax(is_open)) + 1
    xs, ys = [], []
    for step in range(n):
        j = (first + step) % n
        if is_open[j]:
            xs.append(np.nan)
            ys.append(np.nan)
            continue
        t = np.linspace(j, j + 1, 24) * 2 * np.pi / n
        xs.extend(radius * np.cos(t))
        ys.extend(radius * np.sin(t))
    return xs, ys


# Walls: circles between rings, spokes between sectors, and the heavier outer boundary with the entry gap
ring_x, ring_y = [], []
for k in range(NUM_RINGS - 1):
    xs, ys = arc_runs(r_out[k], arc_open[k])
    ring_x += xs + [np.nan]
    ring_y += ys + [np.nan]
entry_gap = np.zeros(SECTORS[-1], dtype=bool)
entry_gap[0] = True
outer_x, outer_y = arc_runs(OUTER_R, entry_gap)

spoke_x, spoke_y = [], []
for k in range(NUM_RINGS):
    for s in np.flatnonzero(~radial_open[k]):
        t = (s + 1) * 2 * np.pi / SECTORS[k]
        inner = GOAL_DISC_R if k == 0 else r_in[k]
        spoke_x += [inner * np.cos(t), r_out[k] * np.cos(t), np.nan]
        spoke_y += [inner * np.sin(t), r_out[k] * np.sin(t), np.nan]

fig = go.Figure()
for x, y, width in [(ring_x, ring_y, WALL_W), (spoke_x, spoke_y, WALL_W), (outer_x, outer_y, WALL_W + 1)]:
    fig.add_trace(
        go.Scatter(x=x, y=y, mode="lines", line={"color": INK, "width": width}, showlegend=False, hoverinfo="skip")
    )

# Goal disc, then the route (hidden until its legend entry is clicked), then the star on top
disc_t = np.linspace(0, 2 * np.pi, 80)
fig.add_trace(
    go.Scatter(
        x=GOAL_DISC_R * np.cos(disc_t),
        y=GOAL_DISC_R * np.sin(disc_t),
        mode="lines",
        fill="toself",
        fillcolor=ACCENT,
        line={"color": ACCENT, "width": 2},
        showlegend=False,
        hoverinfo="skip",
    )
)
fig.add_trace(
    go.Scatter(
        x=route_r * np.cos(route_t),
        y=route_r * np.sin(route_t),
        mode="lines",
        name="Show Solution",
        line={"color": IMPRINT_PALETTE[1], "width": 4, "dash": "dot"},
        visible="legendonly",
        hovertemplate=f"Solution route, {len(route_cells)} cells from START to the goal<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=[0.0],
        y=[0.0],
        mode="markers",
        marker={"symbol": "star", "size": 26, "color": PAGE_BG, "line": {"color": PAGE_BG, "width": 1}},
        showlegend=False,
        hovertemplate=f"Goal: centre of the maze, {NUM_RINGS} rings in<extra></extra>",
    )
)

# Entry arrow and labels
tip = (OUTER_R * np.cos(entry_angle), OUTER_R * np.sin(entry_angle))
tail = (ARROW_TAIL_R * np.cos(entry_angle), ARROW_TAIL_R * np.sin(entry_angle))
label_font = {"size": 14, "color": ACCENT, "family": "Arial, Helvetica, sans-serif"}
fig.add_annotation(
    x=tip[0],
    y=tip[1],
    ax=tail[0],
    ay=tail[1],
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.2,
    arrowwidth=3,
    arrowcolor=ACCENT,
)
fig.add_annotation(
    x=tail[0] + 0.2, y=tail[1], text="START", xanchor="left", showarrow=False, xref="x", yref="y", font=label_font
)
fig.add_annotation(x=0.0, y=-0.62 * GOAL_RING_R, text="GOAL", showarrow=False, xref="x", yref="y", font=label_font)

# Style: square canvas, maze two thirds of its width, axes scaled to equal units
MARGIN = {"l": 10, "r": 10, "t": 50, "b": 20}
CANVAS = 600
px_per_unit = (CANVAS / 3) / OUTER_R
half_x = (CANVAS - MARGIN["l"] - MARGIN["r"]) / 2 / px_per_unit
half_y = (CANVAS - MARGIN["t"] - MARGIN["b"]) / 2 / px_per_unit
hidden_axis = {"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False}
fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
    margin=MARGIN,
    title={
        "text": "maze-circular · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={**hidden_axis, "range": [-half_x, half_x], "scaleanchor": "y", "scaleratio": 1},
    yaxis={**hidden_axis, "range": [-half_y, half_y]},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=True,
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 16},
        "x": 0,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

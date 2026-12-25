"""anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
CONE_FILL = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.08)"

# Imprint palette: position 1 (brand green) belongs to the moving observer alone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[3]  # ochre: the light lines
EVENT_COLOR = IMPRINT_PALETTE[4]  # red: single events
WORLDLINE_COLORS = IMPRINT_PALETTE[1:3] + IMPRINT_PALETTE[5:]  # the rest for other worldlines

# Constants
BETA = 0.6  # speed of the moving observer as a fraction of c, moving toward +x
GAMMA = 1 / np.sqrt(1 - BETA**2)
ON_LINE = 1e-6  # distance below which a point counts as lying on a line
WORLDLINE = "worldline"  # the spec's kind for one point of a moving object's path
EVENT = "event"  # the spec's kind for a single point


def to_moving(x, ct):
    """Lorentz transform into the moving observer's frame: (x, ct) -> (x', ct')."""
    return GAMMA * (x - BETA * ct), GAMMA * (ct - BETA * x)


def from_moving(xp, ctp):
    """Inverse Lorentz transform: (x', ct') -> (x, ct)."""
    return GAMMA * (xp + BETA * ctp), GAMMA * (ctp + BETA * xp)


# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
X = "Position x (light-years)"  # role: x
CT = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("tour.csv")
# A touring band's ship leaves the Earth studio at 0.6 c; the new album premieres at two
# concert halls at the same ship time, and a relay buoy later rebroadcasts the encore.
df = pd.DataFrame(
    {
        OBJECT: [
            "Earth studio",
            "Earth studio",
            "Lyra Hall",
            "Lyra Hall",
            "Tour ship Cadenza",
            "Tour ship Cadenza",
            "Orion Dome premiere",
            "Lyra Hall premiere",
            "Encore relay buoy",
        ],
        KIND: [WORLDLINE] * 6 + [EVENT] * 3,
        STEP: [1, 2, 1, 2, 1, 2, 1, 1, 1],
        X: [0.0, 0.0, 6.0, 6.0, 0.0, 4.2, -2.0, 6.0, 1.5],
        CT: [-3.0, 7.0, -3.0, 7.0, 0.0, 7.0, 0.4, 5.2, 5.5],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(STEP, kind="stable")
xp_all, ctp_all = to_moving(df[X], df[CT])
df = df.assign(xp=xp_all, ctp=ctp_all)
worldlines = df[df[KIND] == WORLDLINE]
events = df[df[KIND] == EVENT]

# One shared range on both axes, so a unit of x and of ct are equally long on the page
lo = min(np.nanmin(df[[X, CT]].to_numpy()), 0.0)
hi = max(np.nanmax(df[[X, CT]].to_numpy()), 0.0)
pad = 0.15 * (hi - lo)
lo, hi = lo - pad, hi + pad
lo = min(lo, -0.3 * (hi - lo))  # keep room for the past below the origin
reach = 2 * (hi - lo)  # long enough to cross the whole plot from the origin
raw_step = (hi - lo) / 15
magnitude = 10 ** np.floor(np.log10(raw_step))
step = magnitude * min(f for f in (1, 2, 5, 10) if f * magnitude >= raw_step)  # round 1-2-5 tick step

fig = go.Figure()

# Light cone: future and past in one neutral tint, elsewhere unfilled
for sign in (1, -1):
    fig.add_trace(
        go.Scatter(
            x=[0, -reach, reach, 0],
            y=[0, sign * reach, sign * reach, 0],
            fill="toself",
            fillcolor=CONE_FILL,
            line={"width": 0},
            mode="lines",
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Upright axes x and ct through the origin, in the neutral ink
for ax_x, ax_y in (([-reach, reach], [0, 0]), ([0, 0], [-reach, reach])):
    fig.add_trace(
        go.Scatter(x=ax_x, y=ax_y, mode="lines", line={"color": INK, "width": 1.5}, hoverinfo="skip", showlegend=False)
    )

# Light lines x = ct and x = -ct
for sign in (1, -1):
    fig.add_trace(
        go.Scatter(
            x=[-reach, reach],
            y=[-sign * reach, sign * reach],
            mode="lines",
            line={"color": LIGHT_COLOR, "width": 2.5},
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Tilted axes of the moving observer: ct' is x = BETA*ct, x' is ct = BETA*x
fig.add_trace(
    go.Scatter(
        x=[-BETA * reach, BETA * reach],
        y=[-reach, reach],
        mode="lines",
        line={"color": BRAND, "width": 1.5},
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=[-reach, reach],
        y=[-BETA * reach, BETA * reach],
        mode="lines",
        line={"color": BRAND, "width": 1.5},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Tilted-axis ticks: one unit of x' or ct' is sqrt((1+b^2)/(1-b^2)) times longer on the page
units = np.arange(np.floor(lo / step), np.ceil(hi / step) + 1) * step
tick_x, tick_ct = from_moving(units, np.zeros_like(units))
on_x_axis = (tick_x > lo) & (tick_x < hi) & (tick_ct > lo) & (tick_ct < hi) & (units != 0)
fig.add_trace(
    go.Scatter(
        x=tick_x[on_x_axis],
        y=tick_ct[on_x_axis],
        mode="markers+text",
        marker={"symbol": "line-ns", "size": 9, "line": {"color": BRAND, "width": 2}},
        text=[f"{u:g}" if round(u / step) % 2 == 0 else "" for u in units[on_x_axis]],
        textposition="bottom right",
        textfont={"color": BRAND, "size": 10},
        hoverinfo="skip",
        showlegend=False,
    )
)
tick_x, tick_ct = from_moving(np.zeros_like(units), units)
on_ct_axis = (tick_x > lo) & (tick_x < hi) & (tick_ct > lo) & (tick_ct < hi) & (units != 0)
fig.add_trace(
    go.Scatter(
        x=tick_x[on_ct_axis],
        y=tick_ct[on_ct_axis],
        mode="markers+text",
        marker={"symbol": "line-ew", "size": 9, "line": {"color": BRAND, "width": 2}},
        text=[f"{u:g}" if round(u / step) % 2 == 0 else "" for u in units[on_ct_axis]],
        textposition="middle right",
        textfont={"color": BRAND, "size": 10},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Worldlines: the one on the ct' axis is the moving observer and takes the brand green
other = 0
for name, rows in worldlines.groupby(OBJECT, sort=False):
    is_observer = bool(np.all(np.abs(rows[X] - BETA * rows[CT]) < ON_LINE))
    if is_observer:
        color = BRAND
    else:
        color = WORLDLINE_COLORS[other]
        other += 1
    fig.add_trace(
        go.Scatter(
            x=rows[X],
            y=rows[CT],
            mode="lines",
            line={"color": color, "width": 5},
            name=str(name),
            customdata=np.column_stack([rows["xp"], rows["ctp"]]),
            hovertemplate="x = %{x:.2f}, ct = %{y:.2f}<br>x′ = %{customdata[0]:.2f}, ct′ = %{customdata[1]:.2f}"
            + f"<extra>{name}</extra>",
            showlegend=False,
        )
    )
    # Name written along the line: the observer's below its top end on the left, others above their start
    ordered = rows.sort_values(STEP)
    seg = ordered.tail(2) if is_observer else ordered.head(2)
    tilt = np.degrees(np.arctan2(seg[CT].iloc[1] - seg[CT].iloc[0], seg[X].iloc[1] - seg[X].iloc[0]))
    along = -0.2 if is_observer else 0.12
    side = -1 if is_observer else 1
    anchor = seg.iloc[1] if is_observer else seg.iloc[0]
    label = f"{name} · v = {BETA:g}c" if is_observer else str(name)
    fig.add_annotation(
        x=anchor[X] + along * np.cos(np.radians(tilt)) * (hi - lo),
        y=max(anchor[CT], lo) + along * np.sin(np.radians(tilt)) * (hi - lo),
        text=f"<b>{label}</b>",
        showarrow=False,
        textangle=-tilt,
        xshift=side * 12 * np.sin(np.radians(tilt)),
        yshift=-side * 12 * np.cos(np.radians(tilt)),
        font={"color": color, "size": 10},
    )

# Events simultaneous for the moving observer share a ct' and lie on one line parallel to x'
simultaneous = events.groupby(events["ctp"].round(6), sort=False).filter(lambda g: len(g) > 1)
for ctp, _group in simultaneous.groupby(simultaneous["ctp"].round(6), sort=False):
    line_x, line_ct = from_moving(np.array([-reach, reach]), np.array([ctp, ctp]))
    fig.add_trace(
        go.Scatter(
            x=line_x, y=line_ct, mode="lines", line={"color": BRAND, "width": 1.5}, hoverinfo="skip", showlegend=False
        )
    )
    # Label between where the line meets the ct' axis and the light line x = ct
    label_x = 0.5 * GAMMA * BETA * ctp + 0.5 * ctp / (GAMMA * (1 - BETA))
    fig.add_annotation(
        x=label_x,
        y=ctp / GAMMA + BETA * label_x,
        text=f"same ct′ = {ctp:.2f}",
        showarrow=False,
        textangle=-np.degrees(np.arctan(BETA)),
        yshift=9,
        xshift=2,
        font={"color": BRAND, "size": 10},
    )

# Projection lines for one event off all four axes: parallel to x' (to the ct' axis) and to ct' (to the x' axis)
off_axes = events[
    (np.abs(events[X]) > ON_LINE)
    & (np.abs(events[CT]) > ON_LINE)
    & (np.abs(events["xp"]) > ON_LINE)
    & (np.abs(events["ctp"]) > ON_LINE)
]
lonely = off_axes[~off_axes.index.isin(simultaneous.index)]
projected = (lonely if len(lonely) else off_axes).iloc[-1:]
for _, event in projected.iterrows():
    to_ct_axis = from_moving(0.0, event["ctp"])
    to_x_axis = from_moving(event["xp"], 0.0)
    for end in (to_ct_axis, to_x_axis):
        fig.add_trace(
            go.Scatter(
                x=[event[X], end[0]],
                y=[event[CT], end[1]],
                mode="lines+markers",
                line={"color": BRAND, "width": 2, "dash": "dash"},
                marker={"size": [0, 8], "color": BRAND},
                hoverinfo="skip",
                showlegend=False,
            )
        )

# Events with their coordinates for both observers
fig.add_trace(
    go.Scatter(
        x=events[X],
        y=events[CT],
        mode="markers",
        marker={"symbol": "diamond", "size": 15, "color": EVENT_COLOR, "line": {"color": PAGE_BG, "width": 1.5}},
        customdata=np.column_stack([events["xp"], events["ctp"], events[OBJECT]]),
        hovertemplate="<b>%{customdata[2]}</b><br>x = %{x:.2f}, ct = %{y:.2f}"
        + "<br>x′ = %{customdata[0]:.2f}, ct′ = %{customdata[1]:.2f}<extra></extra>",
        showlegend=False,
    )
)
span = hi - lo
for idx, event in events.iterrows():
    coords = f"(x, ct) = ({event[X]:.1f}, {event[CT]:.1f})<br>(x′, ct′) = ({event['xp']:.2f}, {event['ctp']:.2f})"
    if idx in projected.index:
        # Full coordinates for both observers in a box at the left edge, pointing at the event
        fig.add_annotation(
            x=event[X],
            y=event[CT],
            ax=lo + 0.02 * span,
            ay=min(event[CT] + 0.1 * span, hi - 0.12 * span),
            axref="x",
            ayref="y",
            text=f"<b>{event[OBJECT]}</b><br>{coords}",
            showarrow=True,
            arrowhead=0,
            arrowwidth=1.2,
            arrowcolor=EVENT_COLOR,
            standoff=9,
            align="left",
            xanchor="left",
            bgcolor=ELEVATED_BG,
            bordercolor=EVENT_COLOR,
            borderwidth=1,
            borderpad=4,
            font={"color": INK, "size": 10},
        )
    else:
        on_right = event[X] > (lo + hi) / 2
        # Boxes in empty regions, joined to the event by a thin leader: right of a worldline and below the
        # x' axis, or in the future left of the worldline at rest and above the light line x = -ct
        box_x = event[X] + 0.15 if on_right else event[X] - 0.3
        box_y = BETA * box_x - 0.35 if on_right else 0.4 - (box_x - 1.35)
        fig.add_annotation(
            x=event[X],
            y=event[CT],
            ax=box_x,
            ay=box_y,
            axref="x",
            ayref="y",
            text=f"<b>{event[OBJECT]}</b><br>{coords}",
            showarrow=True,
            arrowhead=0,
            arrowwidth=1.2,
            arrowcolor=EVENT_COLOR,
            standoff=9,
            xanchor="left" if on_right else "center",
            yanchor="top" if on_right else "bottom",
            align="left",
            bgcolor=ELEVATED_BG,
            bordercolor=EVENT_COLOR,
            borderwidth=1,
            borderpad=3,
            font={"color": INK, "size": 9},
        )

# Axis names at the positive ends of the tilted axes, and the regions of the light cone
end_ct = from_moving(0.0, (hi - 0.04 * span) / GAMMA)
end_x = from_moving((hi - 0.04 * span) / GAMMA, 0.0)
fig.add_annotation(
    x=end_ct[0], y=end_ct[1], text="<b>ct′</b>", showarrow=False, xshift=-16, font={"color": BRAND, "size": 14}
)
fig.add_annotation(
    x=end_x[0], y=end_x[1], text="<b>x′</b>", showarrow=False, yshift=16, font={"color": BRAND, "size": 14}
)
fig.add_annotation(x=hi, y=0, text="x", showarrow=False, xanchor="right", yshift=10, font={"color": INK, "size": 13})
fig.add_annotation(x=0, y=hi, text="ct", showarrow=False, xshift=12, yanchor="top", font={"color": INK, "size": 13})
fig.add_annotation(
    x=0.8 * lo,
    y=-0.8 * lo,
    text="light, x = ±ct",
    textangle=45,
    showarrow=False,
    xshift=-9,
    yshift=-9,
    font={"color": LIGHT_COLOR, "size": 10},
)

region_font = {"color": INK_MUTED, "size": 13}
fig.add_annotation(x=-0.3 * hi, y=0.92 * hi, text="FUTURE", showarrow=False, font=region_font)
# PAST sits right of the ct axis, away from the ct' ticks that tilt into the left half of the past cone
fig.add_annotation(x=-0.35 * lo, y=0.8 * lo, text="PAST", showarrow=False, font=region_font)
# The left elsewhere is a narrow wedge crossed by the tilted lines: run its label up the left edge
fig.add_annotation(
    x=lo, y=-0.25 * lo, text="ELSEWHERE", textangle=-90, showarrow=False, xanchor="left", xshift=4, font=region_font
)
fig.add_annotation(x=hi, y=0.3 * BETA * hi, text="ELSEWHERE", showarrow=False, xanchor="right", font=region_font)

# Style
axis_style = {
    "range": [lo, hi],
    "dtick": step,
    "showgrid": True,
    "gridcolor": GRID,
    "zeroline": False,
    "showline": False,
    "ticks": "",
    "tickfont": {"color": INK_SOFT, "size": 10},
}
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 70, "r": 30, "t": 50, "b": 60},
    title={
        "text": "line-spacetime-minkowski · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis=dict(**axis_style, title={"text": X, "font": {"color": INK, "size": 12}}, constrain="domain"),
    yaxis=dict(
        **axis_style,
        title={"text": CT, "font": {"color": INK, "size": 12}},
        scaleanchor="x",
        scaleratio=1,
        constrain="domain",
    ),
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

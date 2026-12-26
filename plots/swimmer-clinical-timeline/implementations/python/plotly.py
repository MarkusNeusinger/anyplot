"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (categorical order) and the Imprint marks ramp for the ordered dose levels
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # caution: a dose change
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
FLARE = "Flare"
CLEAR = "Clear skin"
RAISED = "Dose raised"
STOPPED = "Treatment stopped"
ONGOING = "Still on treatment"
EVENT_STYLE = {  # event type -> marker symbol, fill colour and size
    CLEAR: {"symbol": "circle", "color": IMPRINT_PALETTE[5], "size": 11},
    FLARE: {"symbol": "triangle-up", "color": IMPRINT_PALETTE[4], "size": 12},
    RAISED: {"symbol": "diamond", "color": ANYPLOT_AMBER, "size": 12},
    STOPPED: {"symbol": "square", "color": INK, "size": 10},
    ONGOING: {"symbol": "triangle-right", "color": INK, "size": 12},
}
END_EVENTS = (STOPPED, ONGOING)  # the row that closes a patient's bar

# Columns: set these to your table's column names
PATIENT = "Patient"  # role: patient_id
DURATION = "Time on treatment (weeks)"  # role: duration
EVENT_TIME = "Event week"  # role: event_time
EVENT_TYPE = "Event"  # role: event_type
DOSE = "Starting dose (mg)"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
# Invented eczema antibody trial: 24 patients, one row per event, every patient closes with a stop or an ongoing row
rng = np.random.default_rng(7)
n_patients = 24
durations = np.append(rng.choice(np.arange(10, 52), n_patients - 2, replace=False), [9, 52])
rng.shuffle(durations)
doses = rng.permutation(np.repeat([150, 300, 600], n_patients // 3))
stopped = set(rng.choice(n_patients, 8, replace=False).tolist())
rows = []
for i in range(n_patients):
    pid = f"PT-{i + 1:02d}"
    dur, dose = int(durations[i]), int(doses[i])
    events = []
    t = int(rng.integers(4, 9))  # first assessment: clear skin from week 4 on
    if t <= dur - 4 and rng.random() < 0.85:
        events.append((CLEAR, t))
        t += int(rng.integers(4, 13))  # a flare follows the clearance
        if t <= dur - 4 and rng.random() < 0.7:
            events.append((FLARE, t))
            t += int(rng.integers(4, 10))  # the dose is raised after a flare, never at the top dose
            if dose < 600 and t <= dur - 4 and rng.random() < 0.8:
                events.append((RAISED, t))
    events.append((STOPPED if i in stopped else ONGOING, dur))
    for kind, week in events:
        rows.append({PATIENT: pid, DOSE: dose, DURATION: dur, EVENT_TIME: week, EVENT_TYPE: kind})
df = pd.DataFrame(rows)

# Plot
patients = df.drop_duplicates(PATIENT).sort_values(DURATION)  # ascending: the longest bar ends at the top
order = patients[PATIENT].tolist()
dose_levels = sorted(df[DOSE].unique())
dose_colors = sample_colorscale(SEQ_MARKS, np.linspace(0, 1, len(dose_levels)))
x_end = df[DURATION].max()

fig = go.Figure()

# Duration bars: one trace per dose level, in a second legend that ignores clicks
for dose, color in zip(dose_levels, dose_colors, strict=True):
    sub = patients[patients[DOSE] == dose]
    fig.add_trace(
        go.Bar(
            x=sub[DURATION],
            y=sub[PATIENT],
            orientation="h",
            name=f"{dose} mg",
            legend="legend2",
            marker={"color": color, "line": {"width": 0}},
            width=0.72,
            customdata=sub[DOSE],
            hovertemplate="%{y} · starting dose %{customdata} mg · on treatment %{x} weeks<extra></extra>",
        )
    )

# Event markers: one scatter trace per event type, each in the patient's own row
for kind, style in EVENT_STYLE.items():
    ev = df[df[EVENT_TYPE] == kind]
    if ev.empty:
        continue
    nudge = x_end * 0.012 if kind == ONGOING else 0  # the arrow sits just past the end of its bar
    fig.add_trace(
        go.Scatter(
            x=ev[EVENT_TIME] + nudge,
            y=ev[PATIENT],
            mode="markers",
            name=kind,
            legend="legend",
            marker={
                "symbol": style["symbol"],
                "size": style["size"],
                "color": style["color"],
                "line": {"color": PAGE_BG, "width": 1.2},
            },
            customdata=np.stack([ev[EVENT_TIME], ev[PATIENT]], axis=-1),
            hovertemplate=f"%{{customdata[1]}} · {kind} · week %{{customdata[0]}}<extra></extra>",
        )
    )

# Style
title = "Eczema Antibody Trial · swimmer-clinical-timeline · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    barmode="overlay",
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": DURATION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "showgrid": True,
        "showline": True,
        "range": [0, x_end * 1.08],
    },
    yaxis={
        "title": {"text": PATIENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
        "showline": True,
        "tickmode": "array",
        "tickvals": order,
        "categoryorder": "array",
        "categoryarray": order,
        "range": [-0.5, len(order) - 0.5],  # the rows fill the plot height
    },
    legend={  # event types: a click hides or shows that type
        "title": {"text": "Event (click to hide)", "font": {"size": 10, "color": INK}},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "itemdoubleclick": False,
        "x": 1.02,
        "xanchor": "left",
        "y": 1.0,
        "yanchor": "top",
    },
    legend2={  # dose levels: a key only, clicks do nothing
        "title": {"text": DOSE, "font": {"size": 10, "color": INK}},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "itemclick": False,
        "itemdoubleclick": False,
        "x": 1.02,
        "xanchor": "left",
        "y": 0.38,
        "yanchor": "top",
    },
    margin={"l": 70, "r": 150, "t": 50, "b": 55},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

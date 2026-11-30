"""anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Created: 2026-06-08
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — first series always #009E73 (brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # adverse events / warning

# Constants
# Event types of the plot type: display name, marker symbol and a semantic Imprint color each
EVENT_STYLE = {
    "partial_response": {"symbol": "triangle-up", "color": IMPRINT_PALETTE[5], "name": "Partial Response"},
    "complete_response": {"symbol": "star", "color": IMPRINT_PALETTE[2], "name": "Complete Response"},
    "progressive_disease": {"symbol": "diamond", "color": IMPRINT_PALETTE[4], "name": "Progressive Disease"},
    "adverse_event": {"symbol": "circle", "color": ANYPLOT_AMBER, "name": "Adverse Event"},
}

# Columns: set these to your table's column names
PATIENT = "Patient ID"  # role: patient_id
DURATION = "Weeks on Study"  # role: duration
EVENT = "Event type"  # role: events
EVENT_TIME = "Event time (weeks)"  # role: extra
ARM = "Treatment arm"  # role: group
ONGOING = "Still on study"  # role: extra

# Data: simulated Phase II oncology trial, 25 patients across two treatment arms.
# Replace this block with your own table of the five columns above, one row per clinical event; a patient with several events repeats the patient columns.
np.random.seed(42)
n_patients = 25
durations = np.concatenate([np.random.uniform(8, 52, 12), np.random.uniform(4, 48, 13)])
ongoing_flags = np.random.choice([True, False], n_patients, p=[0.3, 0.7])
event_keys = ["partial_response", "complete_response", "progressive_disease", "adverse_event"]
records = []
for i, dur in enumerate(durations):
    for _ in range(np.random.randint(1, 4)):
        et = event_keys[np.random.randint(len(event_keys))]
        t = float(np.random.uniform(1.0, max(dur * 0.85, 1.5)))
        records.append((i, et, t))
patient_idx = [r[0] for r in records]
df = pd.DataFrame(
    {
        PATIENT: [f"PT-{i + 1:03d}" for i in patient_idx],
        DURATION: durations[patient_idx],
        ARM: np.where(np.array(patient_idx) < 12, "Arm A", "Arm B"),
        ONGOING: ongoing_flags[patient_idx],
        EVENT: [r[1] for r in records],
        EVENT_TIME: [r[2] for r in records],
    }
)

# Plot: reads only df and the constants above
arms = list(df[ARM].unique())
arm_colors = {arm: IMPRINT_PALETTE[i] for i, arm in enumerate(arms)}

# Ascending by duration: a plotly categorical y-axis puts the first row at the bottom,
# so the longest-duration patient ends up at the top
rows = df.drop_duplicates(PATIENT).sort_values(DURATION, kind="stable").reset_index(drop=True)
x_max = rows[DURATION].max() * 1.1
median_dur = float(rows[DURATION].median())

fig = go.Figure()

# Patient duration bars, each colored by treatment arm
fig.add_trace(
    go.Bar(
        x=rows[DURATION],
        y=rows[PATIENT],
        orientation="h",
        marker={"color": [arm_colors[a] for a in rows[ARM]], "opacity": 0.75, "line": {"width": 0}},
        width=0.65,
        showlegend=False,
        hovertemplate="%{y}: %{x:.1f} wk<extra></extra>",
    )
)

# Dummy bar traces for treatment arm legend entries
for arm in arms:
    fig.add_trace(
        go.Bar(x=[None], y=[None], orientation="h", name=arm, marker={"color": arm_colors[arm], "opacity": 0.75})
    )

# Clinical event markers: one scatter trace per event type
for et_key, config in EVENT_STYLE.items():
    hits = df[df[EVENT] == et_key]
    ex, ey = hits[EVENT_TIME], hits[PATIENT]
    if len(hits):
        fig.add_trace(
            go.Scatter(
                x=ex,
                y=ey,
                mode="markers",
                name=config["name"],
                marker={
                    "symbol": config["symbol"],
                    "size": 11,
                    "color": config["color"],
                    "line": {"color": INK, "width": 1.0},
                },
                hovertemplate=f"{config['name']}: %{{x:.1f}} wk<extra></extra>",
            )
        )

# Ongoing patients: right-pointing triangle just beyond the bar end
ongoing = rows[rows[ONGOING].astype(bool)]
if len(ongoing):
    fig.add_trace(
        go.Scatter(
            x=ongoing[DURATION] + x_max * 0.007,
            y=ongoing[PATIENT],
            mode="markers",
            name="Ongoing",
            marker={"symbol": "triangle-right", "size": 12, "color": INK, "line": {"color": INK, "width": 0.5}},
            hovertemplate="Still on study<extra></extra>",
        )
    )

# Median duration reference line
fig.add_vline(
    x=median_dur,
    line={"color": INK_MUTED, "width": 1.5, "dash": "dot"},
    annotation_text=f"Median {median_dur:.1f} wk",
    annotation_position="top right",
    annotation_font={"size": 9, "color": INK_MUTED},
    annotation_bgcolor=ELEVATED_BG,
    annotation_bordercolor=INK_MUTED,
    annotation_borderwidth=1,
    annotation_borderpad=3,
)

# Style
title = "swimmer-clinical-timeline · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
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
        "mirror": False,
        "range": [0, x_max],
    },
    yaxis={
        "title": {"text": PATIENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
        "showline": True,
        "mirror": False,
        "tickmode": "array",
        "tickvals": list(rows[PATIENT]),
        "ticktext": list(rows[PATIENT]),
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "x": 1.02,
        "xanchor": "left",
        "y": 1.0,
        "yanchor": "top",
    },
    margin={"l": 90, "r": 170, "t": 80, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

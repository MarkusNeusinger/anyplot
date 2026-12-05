"""anyplot.ai
bar-grouped: Grouped Bar Chart
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Traffic Source"  # role: category
DEVICE = "Device"  # role: group
SESSIONS = "Monthly Sessions (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sessions.csv")
sources = ["Organic Search", "Direct", "Social Media", "Paid Search", "Referral"]
sessions_by_device = {
    "Desktop": [420, 210, 96, 185, 132],
    "Mobile": [312, 168, 224, 148, 90],
    "Tablet": [64, 47, 58, 42, 31],
}
df = pd.DataFrame(
    {
        SOURCE: sources * len(sessions_by_device),
        DEVICE: [device for device in sessions_by_device for _ in sources],
        SESSIONS: [value for values in sessions_by_device.values() for value in values],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=SOURCE, columns=DEVICE, values=SESSIONS, sort=False)

fig = go.Figure()
for i, device in enumerate(table.columns):
    fig.add_trace(
        go.Bar(
            name=str(device),
            x=table.index,
            y=table[device],
            marker={"color": IMPRINT_PALETTE[i], "line": {"color": PAGE_BG, "width": 1.5}},
            text=table[device],
            textposition="outside",
            textfont={"size": 11, "color": INK},
            hovertemplate=f"<b>{device}</b><br>Source: %{{x}}<br>Sessions: %{{y}}K<br><extra></extra>",
        )
    )

# Callout: the source where the usual leading group is overtaken by another group
leaders = table.idxmax(axis=1)
usual_leader = leaders.mode().iloc[0]
overtaken = table.index[leaders != usual_leader]
if len(overtaken) > 0:
    source = max(overtaken, key=lambda s: table.loc[s].max() / table.loc[s, usual_leader])
    winner = leaders[source]
    ratio = table.loc[source, winner] / table.loc[source, usual_leader]
    fig.add_annotation(
        x=source,
        y=table.loc[source, winner],
        text=f"{source} skews {winner.lower()}-first —<br>{ratio:.1f}× {usual_leader.lower()} sessions",
        showarrow=True,
        arrowhead=2,
        arrowcolor=INK_SOFT,
        ax=110,
        ay=-25,
        font={"size": 11, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=6,
    )

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "bar-grouped · python · plotly · anyplot.ai",
        "font": {"size": 19, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": SOURCE, "font": {"size": 15, "color": INK}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "mirror": False,
    },
    yaxis={
        "title": {"text": SESSIONS, "font": {"size": 15, "color": INK}},
        "tickfont": {"size": 12, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "mirror": False,
        "range": [0, table.max().max() * 1.12],
    },
    barmode="group",
    bargap=0.2,
    bargroupgap=0.1,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    legend={
        "font": {"size": 12, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "borderwidth": 0,
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "center",
        "x": 0.5,
    },
    margin={"l": 90, "r": 40, "t": 110, "b": 70},
    hovermode="x unified",
)

# Save outputs
script_dir = os.path.dirname(os.path.abspath(__file__))
fig.write_image(os.path.join(script_dir, f"plot-{THEME}.png"), width=800, height=450, scale=4)
fig.write_html(os.path.join(script_dir, f"plot-{THEME}.html"), include_plotlyjs="cdn")

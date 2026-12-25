""" anyplot.ai
gantt-basic: Basic Gantt Chart
Library: altair 6.3.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-25
"""

import os
import sys


sys.modules.pop("altair", None)
sys.path = [p for p in sys.path if p not in ("", ".", os.getcwd())]

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
PHASE = "Phase"  # role: category
START = "Start"  # role: start
END = "End"  # role: end

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
df = pd.DataFrame(
    {
        TASK: [
            "Bridge inspection",
            "Repair design",
            "Tender and contract",
            "Traffic detour",
            "Scaffolding",
            "Steel repair",
            "Formwork and rebar",
            "New concrete",
            "Waterproofing",
            "Asphalt paving",
            "Railings",
            "Road markings and signs",
            "Load test",
        ],
        PHASE: ["Planning"] * 3 + ["Site Setup"] * 2 + ["Structure"] * 3 + ["Surface"] * 3 + ["Reopening"] * 2,
        START: pd.to_datetime(
            [
                "2026-03-02",
                "2026-03-23",
                "2026-04-27",
                "2026-06-01",
                "2026-06-08",
                "2026-06-29",
                "2026-08-03",
                "2026-08-17",
                "2026-09-21",
                "2026-10-01",
                "2026-10-05",
                "2026-10-19",
                "2026-10-31",
            ]
        ),
        END: pd.to_datetime(
            [
                "2026-03-23",
                "2026-05-02",
                "2026-05-25",
                "2026-06-15",
                "2026-06-29",
                "2026-08-08",
                "2026-08-17",
                "2026-09-21",
                "2026-10-01",
                "2026-10-13",
                "2026-10-26",
                "2026-10-26",
                "2026-11-05",
            ]
        ),
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
task_order = df.sort_values(START, kind="stable")[TASK].tolist()
phases = df[PHASE].drop_duplicates().tolist()
year = df[START].min().year

chart = (
    alt.Chart(df)
    .mark_bar(size=15, cornerRadius=2)
    .encode(
        x=alt.X(
            START.translate(ESCAPE),
            type="temporal",
            title=f"Project timeline ({year})",
            axis=alt.Axis(
                format="%b",
                labelFontSize=12,
                titleFontSize=12,
                labelAngle=0,
                labelPadding=6,
                tickCount="month",
                tickSize=8,
                domainColor=INK_SOFT,
                tickColor=INK_SOFT,
            ),
        ),
        x2=alt.X2(END.translate(ESCAPE)),
        y=alt.Y(
            TASK.translate(ESCAPE),
            type="nominal",
            title=TASK,
            sort=task_order,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelLimit=250, domainColor=INK_SOFT, tickColor=INK_SOFT),
        ),
        color=alt.Color(
            PHASE.translate(ESCAPE),
            type="nominal",
            title=PHASE,
            sort=None,
            scale=alt.Scale(domain=phases, range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=12, labelFontSize=10, orient="right", symbolSize=120),
        ),
        tooltip=[
            alt.Tooltip(TASK.translate(ESCAPE), type="nominal", title=TASK),
            alt.Tooltip(PHASE.translate(ESCAPE), type="nominal", title=PHASE),
            alt.Tooltip(START.translate(ESCAPE), type="temporal", title=START, format="%B %d, %Y"),
            alt.Tooltip(END.translate(ESCAPE), type="temporal", title=END, format="%B %d, %Y"),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            text="Bridge Repair · gantt-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=12
        ),
        background=PAGE_BG,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(gridColor=INK_SOFT, gridOpacity=0.12, labelColor=INK_SOFT, titleColor=INK)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) to the 3200 x 1800 target canvas
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    fit = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * fit), round(img.height * fit)), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.interactive().save(f"plot-{THEME}.html")

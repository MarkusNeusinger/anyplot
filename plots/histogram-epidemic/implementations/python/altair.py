"""anyplot.ai
histogram-epidemic: Epidemic Curve (Epi Curve)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: case classes take positions 1-3, the cumulative line position 4
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CUMULATIVE_COLOR = IMPRINT_PALETTE[3]

# Columns: set these to your table's column names
ONSET_DATE = "Week of Symptom Onset"  # role: onset_date
CASE_COUNT = "New Cases per Week"  # role: case_count
CASE_TYPE = "Classification"  # role: case_type
EVENT_DATE = "Intervention date"  # role: events
EVENT_LABEL = "Intervention"  # role: extra
CUMULATIVE = "Cumulative Cases"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("cases.csv")
np.random.seed(42)
n_days = 119  # 17 whole weeks, binned weekly below
dates = pd.date_range("2024-01-15", periods=n_days, freq="D")

days = np.arange(n_days)
wave1 = 80 * np.exp(-0.5 * ((days - 25) / 6) ** 2)
wave2 = 45 * np.exp(-0.5 * ((days - 55) / 8) ** 2)
wave3 = 25 * np.exp(-0.5 * ((days - 85) / 10) ** 2)
base_rate = wave1 + wave2 + wave3 + 2

confirmed_frac = np.clip(0.6 + 0.2 * np.sin(days / 15), 0.4, 0.85)
probable_frac = np.clip(0.25 - 0.05 * np.sin(days / 15), 0.1, 0.35)

total_cases = np.round(base_rate + np.random.poisson(2, n_days)).astype(int)
confirmed = np.round(total_cases * confirmed_frac).astype(int)
probable = np.round(total_cases * probable_frac).astype(int)
suspect = np.clip(total_cases - confirmed - probable, 0, None).astype(int)

# Interventions: one row each, carried in the first rows of the table
event_dates = pd.Series(pd.to_datetime(["2024-02-10", "2024-03-01", "2024-03-20"]))
event_labels = pd.Series(["Source identified", "Containment measures", "Vaccination campaign"])

daily_counts = pd.DataFrame(
    {
        ONSET_DATE: np.tile(dates, 3),
        CASE_COUNT: np.concatenate([confirmed, probable, suspect]),
        CASE_TYPE: ["Confirmed"] * n_days + ["Probable"] * n_days + ["Suspect"] * n_days,
    }
)
# Weekly bins (Monday start): an epidemic of about four months reads better weekly than daily
daily_counts[ONSET_DATE] = daily_counts[ONSET_DATE].dt.to_period("W-SUN").dt.start_time
weekly = daily_counts.groupby([ONSET_DATE, CASE_TYPE], as_index=False, sort=False)[CASE_COUNT].sum()

df = weekly.copy()
df[EVENT_DATE] = event_dates.reindex(range(len(df)))
df[EVENT_LABEL] = event_labels.reindex(range(len(df)))

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
onset, count, ctype = ONSET_DATE.translate(ESCAPE), CASE_COUNT.translate(ESCAPE), CASE_TYPE.translate(ESCAPE)
event_date, event_label = EVENT_DATE.translate(ESCAPE), EVENT_LABEL.translate(ESCAPE)
cumulative = CUMULATIVE.translate(ESCAPE)

type_order = list(df[CASE_TYPE].unique())
BIN = pd.Timedelta(days=7)
df["stack_order"] = df[CASE_TYPE].map({t: i for i, t in enumerate(type_order)})
# Explicit stack extents: bars span a whole week (x to x2), so the stack is computed here
df = df.sort_values([ONSET_DATE, "stack_order"])
df["stack_hi"] = df.groupby(ONSET_DATE)[CASE_COUNT].cumsum()
df["stack_lo"] = df["stack_hi"] - df[CASE_COUNT]
df["bin_end"] = df[ONSET_DATE] + BIN

# Weekly totals, running total at the end of each week and the peak week
daily = df.groupby(ONSET_DATE, as_index=False)[CASE_COUNT].sum()
daily[CUMULATIVE] = daily[CASE_COUNT].cumsum()
daily["week_end"] = daily[ONSET_DATE] + BIN
peak = daily.loc[[daily[CASE_COUNT].idxmax()]].copy()
peak["label"] = f"Peak: {int(peak[CASE_COUNT].iloc[0])}/week"
y_top = daily[CASE_COUNT].max() * 1.3

# Interventions with two-line labels stacked at staggered heights below the top
events = df[[EVENT_DATE, EVENT_LABEL]].dropna().reset_index(drop=True)
events["wrapped"] = events[EVENT_LABEL].str.replace(" ", "\n", regex=False)
events["y_pos"] = [y_top * (0.98 - 0.17 * i) for i in range(len(events))]

# Stacked bars, same stacking order in every bar
bars = (
    alt.Chart(df)
    .mark_bar(stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(
            onset,
            type="temporal",
            title=ONSET_DATE,
            axis=alt.Axis(format="%b %d", labelAngle=-45, tickCount="week", labelOverlap=True),
        ),
        x2=alt.X2("bin_end:T"),
        y=alt.Y("stack_hi:Q", title=CASE_COUNT, scale=alt.Scale(domain=[0, y_top])),
        y2=alt.Y2("stack_lo:Q"),
        color=alt.Color(
            ctype, type="nominal", title=CASE_TYPE, sort=None, scale=alt.Scale(domain=type_order, range=IMPRINT_PALETTE)
        ),
        order=alt.Order("stack_order:Q"),
        tooltip=[
            alt.Tooltip(onset, type="temporal", title="Week starting", format="%b %d, %Y"),
            alt.Tooltip(ctype, type="nominal", title="Type"),
            alt.Tooltip(count, type="quantitative", title="Cases"),
        ],
    )
)

# Cumulative line on its own right axis
cumulative_line = (
    alt.Chart(daily)
    .mark_line(strokeWidth=2.5, interpolate="monotone", color=CUMULATIVE_COLOR)
    .encode(
        x=alt.X("week_end:T"),
        y=alt.Y(
            cumulative,
            type="quantitative",
            title=CUMULATIVE,
            axis=alt.Axis(titleColor=CUMULATIVE_COLOR, labelColor=CUMULATIVE_COLOR, format=",.0f"),
        ),
        tooltip=[
            alt.Tooltip(onset, type="temporal", title="Week starting", format="%b %d, %Y"),
            alt.Tooltip(cumulative, type="quantitative", title=CUMULATIVE, format=","),
        ],
    )
)

# Vertical intervention rules with labels to the right of each rule
rules = (
    alt.Chart(events)
    .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=INK_SOFT)
    .encode(x=alt.X(event_date, type="temporal"))
)
rule_labels = (
    alt.Chart(events)
    .mark_text(align="left", baseline="top", dx=5, fontSize=12, fontStyle="italic", lineBreak="\n", color=INK_MUTED)
    .encode(x=alt.X(event_date, type="temporal"), y=alt.Y("y_pos:Q"), text="wrapped:N")
)

# Peak label sits left of the peak bar, above the bars and clear of the first rule
peak_label = (
    alt.Chart(peak)
    .mark_text(align="right", fontSize=12, fontWeight="bold", color=CUMULATIVE_COLOR, dy=-10, dx=-2)
    .encode(x=alt.X(onset, type="temporal"), y=alt.Y(count, type="quantitative"), text="label:N")
)

title_str = "histogram-epidemic · python · altair · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title_str)))

chart = (
    alt.layer(alt.layer(bars, rules, rule_labels, peak_label), cumulative_line)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=title_fontsize,
            anchor="start",
            color=INK,
            subtitle="Weekly new cases by classification with cumulative total",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        gridOpacity=0.15,
        gridColor=INK,
        domainColor=INK_SOFT,
        domainWidth=0,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_axisX(grid=False)
    .configure_legend(
        titleFontSize=11,
        labelFontSize=11,
        symbolSize=150,
        orient="top",
        direction="horizontal",
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK, anchor="start")
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

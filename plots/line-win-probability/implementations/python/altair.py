"""anyplot.ai
line-win-probability: Win Probability Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import importlib
import os
import sys


# Remove script dir from sys.path so `altair` resolves to the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
pd = importlib.import_module("pandas")
np = importlib.import_module("numpy")

# Theme tokens — Imprint palette (prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: team fills use positions 1 and 3 (home/away weight); amber anchor marks events
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HOME_COLOR = IMPRINT_PALETTE[0]  # home team area above 50 %
AWAY_COLOR = IMPRINT_PALETTE[2]  # away team area below 50 %
EVENT_COLOR = "#DDCC77"  # Imprint amber anchor — key scoring event markers

# Constants
BASELINE = 50  # win probability that splits the home and the away area, in percent
PERIOD_MINUTES = 15  # length of one quarter
PERIOD_LABELS = ["Kickoff", "Q2", "Q3", "Q4", "Final"]  # marker at each quarter boundary

# Columns: set these to your table's column names
GAME_TIME = "Game time (minutes)"  # role: game_time
WIN_PROB = "Win probability (%)"  # role: win_probability
EVENT = "Event"  # role: event
HOME_SCORE = "Eagles score"  # role: extra
AWAY_SCORE = "Cowboys score"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game: Eagles (home) vs Cowboys (away); one row per play, events only on scoring rows
np.random.seed(42)
home_team, away_team = HOME_SCORE.removesuffix(" score"), AWAY_SCORE.removesuffix(" score")
scoring_plays = [  # (minute, probability shift toward the home team, scoring team, play, points)
    (5, -0.10, away_team, "FG", 3),
    (12, 0.20, home_team, "TD", 7),
    (18, -0.18, away_team, "TD", 7),
    (24, 0.15, home_team, "FG", 3),
    (31, 0.18, home_team, "TD", 7),
    (37, -0.22, away_team, "TD", 7),
    (40, -0.12, away_team, "FG", 3),
    (48, 0.28, home_team, "TD", 7),
    (53, 0.10, home_team, "FG", 3),
    (58, 0.08, home_team, "INT, seals it", 0),
]

minutes = np.linspace(0, 60, 200)
prob = np.full_like(minutes, 0.5)
home_pts = np.zeros(len(minutes), dtype=int)
away_pts = np.zeros(len(minutes), dtype=int)
labels = [None] * len(minutes)

for i in range(1, len(minutes)):
    drift = 0.0
    home_pts[i], away_pts[i] = home_pts[i - 1], away_pts[i - 1]
    for minute, shift, team, play, points in scoring_plays:
        if minutes[i - 1] < minute <= minutes[i]:
            drift += shift
            if team == home_team:
                home_pts[i] += points
            else:
                away_pts[i] += points
            score = f" {home_pts[i]}-{away_pts[i]}" if points else ""
            labels[i] = f"{play} {team}{score}"
    prob[i] = np.clip(prob[i - 1] + drift + np.random.normal(0, 0.008), 0.01, 0.99)

prob[-3:] = [0.95, 0.98, 1.0]  # the game ends decided

df = pd.DataFrame({GAME_TIME: minutes, WIN_PROB: prob * 100, EVENT: labels, HOME_SCORE: home_pts, AWAY_SCORE: away_pts})

# Plot: reads only df and the constants above
home_team, away_team = HOME_SCORE.removesuffix(" score"), AWAY_SCORE.removesuffix(" score")
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TIME_F, PROB_F, EVENT_F = (c.translate(ESCAPE) for c in (GAME_TIME, WIN_PROB, EVENT))
ABOVE_F, BELOW_F, LABEL_Y_F = "above", "below", "label_y"

df[ABOVE_F] = df[WIN_PROB].clip(lower=BASELINE)
df[BELOW_F] = df[WIN_PROB].clip(upper=BASELINE)

# Event labels sit beside the jump they describe: above after a rise, below after a drop,
# right-aligned to the left of the point, where the line (before the jump) is clear of the text;
# left-aligned for an event so early that the text would run over the y axis
end_time = df[GAME_TIME].max()
events = df[df[EVENT].notna()].copy()
rose = events[WIN_PROB] >= df[WIN_PROB].shift(1).loc[events.index]
events[LABEL_Y_F] = np.clip(events[WIN_PROB] + np.where(rose, 9, -9), 5, 97)
early = events[GAME_TIME] < 0.1 * end_time
# an early drop's label sits just below the point, clear of the drop line
events.loc[early, LABEL_Y_F] = np.clip(events[WIN_PROB] - 7, 5, 97)
events_early, events_later = events[early], events[~early]

boundaries = pd.DataFrame({GAME_TIME: np.arange(len(PERIOD_LABELS)) * PERIOD_MINUTES, EVENT: PERIOD_LABELS})

final_score = f"Final Score: {home_team} {df[HOME_SCORE].iloc[-1]} – {away_team} {df[AWAY_SCORE].iloc[-1]}"

# Title — length-scaled fontSize (67-char baseline → 16px; see plot-generator.md)
title_text = f"{home_team} vs {away_team} · line-win-probability · python · altair · anyplot.ai"
n = len(title_text)
title_fs = max(11, round(16 * 67 / n)) if n > 67 else 16

time_scale = alt.Scale(domain=[0, end_time], nice=False)
prob_scale = alt.Scale(domain=[0, 100])

base = alt.Chart(df)

baseline = base.mark_rule(strokeDash=[6, 4], strokeWidth=2, color=INK_SOFT).encode(y=alt.datum(BASELINE))

area_home = base.mark_area(interpolate="monotone", opacity=0.4, color=HOME_COLOR).encode(
    x=alt.X(TIME_F, type="quantitative", title=GAME_TIME, scale=time_scale),
    y=alt.Y(ABOVE_F, type="quantitative", title=WIN_PROB, scale=prob_scale),
    y2=alt.datum(BASELINE),
)

area_away = base.mark_area(interpolate="monotone", opacity=0.4, color=AWAY_COLOR).encode(
    x=alt.X(TIME_F, type="quantitative", scale=time_scale),
    y=alt.Y(BELOW_F, type="quantitative", scale=prob_scale),
    y2=alt.datum(BASELINE),
)

line = base.mark_line(interpolate="monotone", strokeWidth=3.5, color=INK).encode(
    x=alt.X(TIME_F, type="quantitative", scale=time_scale),
    y=alt.Y(PROB_F, type="quantitative", scale=prob_scale),
    tooltip=[
        alt.Tooltip(TIME_F, type="quantitative", title=GAME_TIME, format=".1f"),
        alt.Tooltip(PROB_F, type="quantitative", title=WIN_PROB, format=".1f"),
    ],
)

# Interactive crosshair selection (visible in HTML; PNG captures the static state)
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[GAME_TIME], empty=False)

selectors = base.mark_point(size=1, opacity=0).encode(x=alt.X(TIME_F, type="quantitative")).add_params(nearest)

crosshair_rule = base.mark_rule(color=INK_SOFT, strokeWidth=1, strokeDash=[3, 3]).encode(
    x=alt.X(TIME_F, type="quantitative"), opacity=alt.condition(nearest, alt.value(0.7), alt.value(0))
)

highlight_dot = base.mark_circle(size=180, color=INK, stroke=PAGE_BG, strokeWidth=2).encode(
    x=alt.X(TIME_F, type="quantitative"),
    y=alt.Y(PROB_F, type="quantitative"),
    opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
)

# Scoring event markers — amber anchor for contrast against both team fills
event_points = (
    alt.Chart(events)
    .mark_circle(size=240, color=EVENT_COLOR, stroke=INK, strokeWidth=2)
    .encode(
        x=alt.X(TIME_F, type="quantitative"),
        y=alt.Y(PROB_F, type="quantitative"),
        tooltip=[
            alt.Tooltip(EVENT_F, type="nominal", title=EVENT),
            alt.Tooltip(TIME_F, type="quantitative", title=GAME_TIME, format=".0f"),
        ],
    )
)


event_labels = (
    alt.Chart(events_later)
    .mark_text(fontSize=13, fontWeight="bold", align="right", dx=-10, color=INK)
    .encode(
        x=alt.X(TIME_F, type="quantitative"),
        y=alt.Y(LABEL_Y_F, type="quantitative"),
        text=alt.Text(EVENT_F, type="nominal"),
    )
)

event_labels_early = (
    alt.Chart(events_early)
    .mark_text(fontSize=13, fontWeight="bold", align="left", dx=10, color=INK)
    .encode(
        x=alt.X(TIME_F, type="quantitative"),
        y=alt.Y(LABEL_Y_F, type="quantitative"),
        text=alt.Text(EVENT_F, type="nominal"),
    )
)

# Page-colored halos under the labels knock the quarter rules out behind the text
halo_style = {"color": PAGE_BG, "stroke": PAGE_BG, "strokeWidth": 6}
event_halo = event_labels.mark_text(fontSize=13, fontWeight="bold", align="right", dx=-10, **halo_style)
event_halo_early = event_labels_early.mark_text(fontSize=13, fontWeight="bold", align="left", dx=10, **halo_style)

# Key for the two fills: a swatch and the team name, top left inside the plot
key = pd.DataFrame({GAME_TIME: [0.8, 0.8], WIN_PROB: [92, 85], EVENT: [f"{home_team} (home)", f"{away_team} (away)"]})
key["color"] = [HOME_COLOR, AWAY_COLOR]

team_swatches = (
    alt.Chart(key)
    .mark_square(size=170, opacity=0.6)
    .encode(
        x=alt.X(TIME_F, type="quantitative"),
        y=alt.Y(PROB_F, type="quantitative"),
        color=alt.Color("color", type="nominal", scale=None, legend=None),
    )
)

team_names = (
    alt.Chart(key)
    .mark_text(fontSize=13, fontWeight="bold", align="left", dx=12, color=INK)
    .encode(
        x=alt.X(TIME_F, type="quantitative"),
        y=alt.Y(PROB_F, type="quantitative"),
        text=alt.Text(EVENT_F, type="nominal"),
    )
)

quarter_rules = (
    alt.Chart(boundaries[1:-1])
    .mark_rule(strokeDash=[4, 3], strokeWidth=1.5, color=INK_MUTED)
    .encode(x=alt.X(TIME_F, type="quantitative"))
)

quarter_text = (
    alt.Chart(boundaries)
    .mark_text(fontSize=12, fontWeight="bold", dy=-8, color=INK_MUTED)
    .encode(
        x=alt.X(TIME_F, type="quantitative"), y=alt.datum(prob_scale.domain[1]), text=alt.Text(EVENT_F, type="nominal")
    )
)

chart = (
    alt.layer(
        area_home,
        area_away,
        baseline,
        quarter_rules,
        event_halo,
        event_halo_early,
        line,
        event_points,
        event_labels,
        event_labels_early,
        team_swatches,
        team_names,
        quarter_text,
        selectors,
        crosshair_rule,
        highlight_dot,
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            title_text, fontSize=title_fs, subtitle=final_score, subtitleFontSize=13, subtitleColor=INK_SOFT
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        grid=False,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

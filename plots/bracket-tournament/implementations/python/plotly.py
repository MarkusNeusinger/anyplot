"""anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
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
RULE = "rgba(26,26,23,0.30)" if THEME == "light" else "rgba(240,239,232,0.30)"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is its only use

# Constants: canvas and type sizes in px of the 800 × 450 layout
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 14, "r": 14, "t": 66, "b": 8}
NAME_SIZE = 10
SMALL_SIZE = 8
CHAR_PX = 0.6 * NAME_SIZE  # width of one bold character at NAME_SIZE
SLOT_H = 0.3  # slot height in units of the first round's match pitch
NOTE_GAP = 0.05  # distance of a decision note below its match, same units
SCORE_UNIT = "goals"

# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper team"  # role: team_a
TEAM_B = "Lower team"  # role: team_b
SCORE_A = "Upper score"  # role: score_a
SCORE_B = "Lower score"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("cup.csv")
# An invented five-a-side cup between the site crews of building firms
df = pd.DataFrame(
    [
        (1, 1, "Ridgeline FC", "Gravel Pit FC", 3, 0, "Ridgeline FC", None, 1, 16),
        (1, 2, "Scaffold United", "Plumbline AFC", 1, 1, "Plumbline AFC", "4–5 pen.", 8, 9),
        (1, 3, "Concrete Lions", "Joists FC", 2, 1, "Concrete Lions", None, 5, 12),
        (1, 4, "Keystone Masons", "Mortar Mill", 0, 1, "Mortar Mill", None, 4, 13),
        (1, 5, "Granite Crew", "Drywall Dynamos", 4, 2, "Granite Crew", None, 3, 14),
        (1, 6, "Rebar Rovers", "Tilers Town", 2, 0, "Rebar Rovers", None, 6, 11),
        (1, 7, "Timberframe FC", "Gable End FC", 1, 3, "Gable End FC", None, 7, 10),
        (1, 8, "Steelbeam City", "Brick Lane Hods", 2, 1, "Steelbeam City", None, 2, 15),
        (2, 1, "Ridgeline FC", "Plumbline AFC", 2, 1, "Ridgeline FC", None, 1, 9),
        (2, 2, "Concrete Lions", "Mortar Mill", 3, 1, "Concrete Lions", None, 5, 13),
        (2, 3, "Granite Crew", "Rebar Rovers", 2, 2, "Rebar Rovers", "2–4 pen.", 3, 6),
        (2, 4, "Gable End FC", "Steelbeam City", 0, 2, "Steelbeam City", None, 10, 2),
        (3, 1, "Ridgeline FC", "Concrete Lions", 1, 2, "Concrete Lions", None, 1, 5),
        (3, 2, "Rebar Rovers", "Steelbeam City", 1, 3, "Steelbeam City", None, 6, 2),
        (4, 1, "Concrete Lions", "Steelbeam City", 2, 2, "Concrete Lions", "3–1 pen.", 5, 2),
    ],
    columns=[ROUND, MATCH, TEAM_A, TEAM_B, SCORE_A, SCORE_B, WINNER, TIEBREAK, SEED_A, SEED_B],
)

# Plot: the layout is computed from round and match alone
matches = df.dropna(subset=[ROUND, MATCH]).astype({MATCH: int})
matches[ROUND] = matches[ROUND].rank(method="dense").astype(int)  # rounds as 1, 2, … up to the final
matches[[TEAM_A, TEAM_B, WINNER]] = matches[[TEAM_A, TEAM_B, WINNER]].fillna("").astype(str)
n_rounds = matches[ROUND].max()
champion = matches.loc[matches[ROUND].idxmax(), WINNER]
has_seeds = SEED_A in matches and SEED_B in matches and matches[[SEED_A, SEED_B]].notna().any().any()


def score_text(value):
    """Score as printed: whole numbers without decimals, blank when missing."""
    return "" if pd.isna(value) else f"{value:g}"


# Slot width fits the longest name plus seed and score; the gaps take the rest
longest = max(matches[TEAM_A].str.len().max(), matches[TEAM_B].str.len().max())
seed_w = 2.4 * SMALL_SIZE if has_seeds else 0
slot_w = 8 + seed_w + CHAR_PX * longest + 10 + 1.4 * NAME_SIZE
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
gap = (plot_w - (n_rounds + 1) * slot_w) / n_rounds
matches["x0"] = (matches[ROUND] - 1) * (slot_w + gap)
matches["yc"] = (matches[MATCH] - 0.5) * 2.0 ** (matches[ROUND] - 1)


def round_name(r):
    """Round label counted back from the final."""
    from_end = n_rounds - r
    return ["Final", "Semifinals", "Quarterfinals"][from_end] if from_end < 3 else f"Round of {2 ** (from_end + 1)}"


# One row per slot: upper slot above the match centre, lower slot below it
slots = pd.concat(
    [
        pd.DataFrame(
            {
                "team": matches[team],
                "score": matches[score],
                "seed": matches[seed] if has_seeds else np.nan,
                "x0": matches["x0"],
                "ym": matches["yc"] + side * SLOT_H / 2,
                "won": matches[team] == matches[WINNER],
                "hover": matches[TEAM_A]
                + " "
                + matches[SCORE_A].map(score_text)
                + "–"
                + matches[SCORE_B].map(score_text)
                + " "
                + matches[TEAM_B]
                + matches[TIEBREAK].fillna("").map(lambda t: f" ({t})" if t else ""),
            }
        )
        for team, score, seed, side in [(TEAM_A, SCORE_A, SEED_A, -1), (TEAM_B, SCORE_B, SEED_B, 1)]
    ],
    ignore_index=True,
)
slots["path"] = slots["team"] == champion


def box_xy(x0, ym, w, h):
    """Closed rectangle outline around a slot's middle, None-separated for one trace."""
    return [x0, x0 + w, x0 + w, x0, x0, None], [ym - h / 2, ym - h / 2, ym + h / 2, ym + h / 2, ym - h / 2, None]


fig = go.Figure()

# Connecting lines: from where a match's slots meet to the middle of the slot its winner fills
for is_path in (False, True):
    xs, ys = [], []
    for _, m in matches[matches[ROUND] < n_rounds].iterrows():
        target_y = (np.ceil(m[MATCH] / 2) - 0.5) * 2.0 ** m[ROUND] + (-1 if m[MATCH] % 2 else 1) * SLOT_H / 2
        if (m[WINNER] == champion) == is_path:
            x_out, x_mid = m["x0"] + slot_w, m["x0"] + slot_w + gap / 2
            xs += [x_out, x_mid, x_mid, x_out + gap, None]
            ys += [m["yc"], m["yc"], target_y, target_y, None]
    final = matches[matches[ROUND] == n_rounds].iloc[0]
    if is_path:
        xs += [final["x0"] + slot_w, final["x0"] + slot_w + gap, None]
        ys += [final["yc"], final["yc"], None]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": BRAND if is_path else RULE, "width": 3 if is_path else 1.4},
            hoverinfo="skip",
        )
    )

# Slots: neutral rules first, the champion's slots on top in brand green
for is_path in (False, True):
    rows = slots[slots["path"] == is_path]
    xs, ys = [], []
    for x0, ym in zip(rows["x0"], rows["ym"], strict=True):
        bx, by = box_xy(x0, ym, slot_w, SLOT_H)
        xs += bx
        ys += by
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="toself",
            fillcolor=ELEVATED_BG,
            line={"color": BRAND if is_path else RULE, "width": 2.6 if is_path else 1.2},
            hoverinfo="skip",
        )
    )

# Names and scores: winner bold in ink, loser regular in muted ink
for won in (True, False):
    rows = slots[slots["won"] == won]
    color, weight = (INK, "bold") if won else (INK_MUTED, "normal")
    fig.add_trace(
        go.Scatter(
            x=rows["x0"] + 6 + seed_w,
            y=rows["ym"],
            mode="text",
            text=rows["team"],
            textposition="middle right",
            textfont={"size": NAME_SIZE, "color": color, "weight": weight},
            hovertext=rows["hover"],
            hoverinfo="text",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=rows["x0"] + slot_w - 6,
            y=rows["ym"],
            mode="text",
            text=rows["score"].map(score_text),
            textposition="middle left",
            textfont={"size": NAME_SIZE, "color": color, "weight": weight},
            hoverinfo="skip",
        )
    )

if has_seeds:
    seeded = slots.dropna(subset=["seed"])
    fig.add_trace(
        go.Scatter(
            x=seeded["x0"] + 5,
            y=seeded["ym"],
            mode="text",
            text=seeded["seed"].astype(int).astype(str),
            textposition="middle right",
            textfont={"size": SMALL_SIZE, "color": INK_MUTED},
            hoverinfo="skip",
        )
    )

# Decision of a level match, written directly below its score column
decided = matches[matches[TIEBREAK].fillna("").astype(str).str.len() > 0]
fig.add_trace(
    go.Scatter(
        x=decided["x0"] + slot_w - 2,
        y=decided["yc"] + SLOT_H + NOTE_GAP,
        mode="text",
        text=decided[TIEBREAK],
        textposition="bottom left",
        textfont={"size": SMALL_SIZE, "color": INK_SOFT, "style": "italic"},
        hoverinfo="skip",
    )
)

# Champion's box after the final
champ_x0 = final["x0"] + slot_w + gap
bx, by = box_xy(champ_x0, final["yc"], slot_w, 2 * 0.38)  # the champion's box keeps its size
fig.add_trace(
    go.Scatter(
        x=bx,
        y=by,
        mode="lines",
        fill="toself",
        fillcolor=ELEVATED_BG,
        line={"color": BRAND, "width": 3},
        hoverinfo="skip",
    )
)
fig.add_trace(
    go.Scatter(
        x=[champ_x0 + slot_w / 2] * 2,
        y=[final["yc"] - 0.38 * 0.42, final["yc"] + 0.38 * 0.3],
        mode="text",
        text=["CHAMPION", f"<b>{champion}</b>"],
        textposition="middle center",
        textfont={"size": [SMALL_SIZE + 0.5, NAME_SIZE + 2], "color": [BRAND, INK]},
        hovertext=[f"{champion} won the cup"] * 2,
        hoverinfo="text",
    )
)

# Round names above their columns
headers = pd.DataFrame({"r": range(1, n_rounds + 1)})
fig.add_trace(
    go.Scatter(
        x=(headers["r"] - 1) * (slot_w + gap) + slot_w / 2,
        y=[-0.38] * len(headers),
        mode="text",
        text=[f"<b>{round_name(r)}</b>" for r in headers["r"]],
        textfont={"size": NAME_SIZE + 1, "color": INK_SOFT},
        hoverinfo="skip",
    )
)

# Style
title = "Site Crews Five-a-Side Cup · bracket-tournament · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    title={
        "text": title,
        "font": {"size": round(16 * min(1, 67 / len(title))), "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
        "subtitle": {
            "text": f"{len(matches) + 1} teams, knockout · scores in {SCORE_UNIT} · small numbers are seeds · "
            "level matches were decided on penalties",
            "font": {"size": SMALL_SIZE + 2.5, "color": INK_SOFT},
        },
    },
    xaxis={"range": [0, plot_w], "visible": False, "fixedrange": True},
    yaxis={"range": [matches["yc"].max() + SLOT_H + 0.14, -0.6], "visible": False, "fixedrange": True},
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")

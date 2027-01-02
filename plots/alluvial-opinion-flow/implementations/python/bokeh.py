""" anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 90/100 | Updated: 2027-01-02
"""

import io
import os
import sys


# Prevent self-import: this file is named bokeh.py, so Python's path search would
# find it before the installed bokeh package. Remove the script's own directory
# from sys.path so imports resolve to the installed package.
_own_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _own_dir]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem, TapTool
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
# Ordered categories run through the imprint_div marks ramp: green pole -> grey midpoint -> red pole
MID_GREY = "#6B6A63" if THEME == "light" else "#686762"
DIV_STOPS = [(0.0, "#009E73"), (0.5, MID_GREY), (1.0, "#AE3030")]
NET_HIGHLIGHT_TOP = 3  # the largest this many net shifts between categories get the bold outline

# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
NEXT_WAVE = "Next wave"  # role: extra
SOURCE = "Opinion category"  # role: source_category
TARGET = "Opinion category (next wave)"  # role: target_category
FLOW_COUNT = "Respondents"  # role: flow_count

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Remote work policy survey: 1,000 employees over 4 quarterly waves whose opinions polarize
flows = {
    ("Q1 2024", "Q2 2024"): [
        ("Strongly Agree", "Strongly Agree", 105),
        ("Strongly Agree", "Agree", 15),
        ("Agree", "Strongly Agree", 25),
        ("Agree", "Agree", 230),
        ("Agree", "Neutral", 20),
        ("Agree", "Disagree", 5),
        ("Neutral", "Agree", 35),
        ("Neutral", "Neutral", 190),
        ("Neutral", "Disagree", 20),
        ("Neutral", "Strongly Disagree", 5),
        ("Disagree", "Agree", 5),
        ("Disagree", "Neutral", 30),
        ("Disagree", "Disagree", 175),
        ("Disagree", "Strongly Disagree", 20),
        ("Strongly Disagree", "Neutral", 10),
        ("Strongly Disagree", "Disagree", 15),
        ("Strongly Disagree", "Strongly Disagree", 95),
    ],
    ("Q2 2024", "Q3 2024"): [
        ("Strongly Agree", "Strongly Agree", 120),
        ("Strongly Agree", "Agree", 10),
        ("Agree", "Strongly Agree", 40),
        ("Agree", "Agree", 215),
        ("Agree", "Neutral", 25),
        ("Agree", "Disagree", 5),
        ("Neutral", "Agree", 30),
        ("Neutral", "Neutral", 180),
        ("Neutral", "Disagree", 30),
        ("Neutral", "Strongly Disagree", 10),
        ("Disagree", "Agree", 5),
        ("Disagree", "Neutral", 25),
        ("Disagree", "Disagree", 160),
        ("Disagree", "Strongly Disagree", 25),
        ("Strongly Disagree", "Neutral", 10),
        ("Strongly Disagree", "Disagree", 10),
        ("Strongly Disagree", "Strongly Disagree", 100),
    ],
    ("Q3 2024", "Q4 2024"): [
        ("Strongly Agree", "Strongly Agree", 148),
        ("Strongly Agree", "Agree", 12),
        ("Agree", "Strongly Agree", 35),
        ("Agree", "Agree", 195),
        ("Agree", "Neutral", 25),
        ("Agree", "Disagree", 5),
        ("Neutral", "Agree", 25),
        ("Neutral", "Neutral", 175),
        ("Neutral", "Disagree", 30),
        ("Neutral", "Strongly Disagree", 10),
        ("Disagree", "Agree", 5),
        ("Disagree", "Neutral", 20),
        ("Disagree", "Disagree", 150),
        ("Disagree", "Strongly Disagree", 30),
        ("Strongly Disagree", "Neutral", 10),
        ("Strongly Disagree", "Disagree", 10),
        ("Strongly Disagree", "Strongly Disagree", 115),
    ],
}
df = pd.DataFrame(
    [
        {WAVE: wave, NEXT_WAVE: next_wave, SOURCE: source, TARGET: target, FLOW_COUNT: count}
        for (wave, next_wave), rows in flows.items()
        for source, target, count in rows
    ]
)

# Plot: reads only df and the constants above
transitions = list(df[[WAVE, NEXT_WAVE]].drop_duplicates().itertuples(index=False, name=None))
waves = [t[0] for t in transitions] + [transitions[-1][1]]
opinions = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))  # first-seen order, most positive first


def ramp_color(pos):
    """Hex color at position pos (0..1) of the diverging stops."""
    for (p0, c0), (p1, c1) in zip(DIV_STOPS, DIV_STOPS[1:], strict=False):
        if pos <= p1:
            f = (pos - p0) / (p1 - p0)
            a, b = (int(c0[k : k + 2], 16) for k in (1, 3, 5)), (int(c1[k : k + 2], 16) for k in (1, 3, 5))
            return "#" + "".join(f"{round(u + (v - u) * f):02X}" for u, v in zip(a, b, strict=True))
    return DIV_STOPS[-1][1]


colors = {op: ramp_color(i / max(len(opinions) - 1, 1)) for i, op in enumerate(opinions)}

# Respondents per category at each wave: the first wave from its outgoing flows, the others from incoming ones
node_totals = []
for w_idx, wave in enumerate(waves):
    if w_idx == 0:
        by_op = df[df[WAVE] == wave].groupby(SOURCE)[FLOW_COUNT].sum()
    else:
        by_op = df[df[NEXT_WAVE] == wave].groupby(TARGET)[FLOW_COUNT].sum()
    node_totals.append({op: int(by_op.get(op, 0)) for op in opinions})

# Net flow per pair of categories and transition: the largest few are highlighted
net_flows = []
for wave in waves[:-1]:
    nets = {}
    changers = df[(df[WAVE] == wave) & (df[SOURCE] != df[TARGET])]
    for from_op, to_op, count in zip(changers[SOURCE], changers[TARGET], changers[FLOW_COUNT], strict=True):
        key = tuple(sorted([from_op, to_op]))
        nets[key] = nets.get(key, 0) + (count if from_op < to_op else -count)
    net_flows.append(nets)
net_ranked = sorted(
    ((abs(v), w_idx, key, v > 0) for w_idx, nets in enumerate(net_flows) for key, v in nets.items()), reverse=True
)[:NET_HIGHLIGHT_TOP]
# (transition index, category pair) -> True when the flow from the alphabetically first category dominates
net_highlights = {(w_idx, key): first_dominates for _, w_idx, key, first_dominates in net_ranked}

# Layout: stacked bottom to top, so the first (most positive) category ends up at the top
x_positions = [1.4 * i for i in range(len(waves))]
node_width = 0.28
total_respondents = sum(node_totals[0].values())
gap = total_respondents * 0.018
layout_order = list(reversed(opinions))

node_positions = []
for w_idx in range(len(waves)):
    positions = {}
    y_cursor = 0
    for op in layout_order:
        height = node_totals[w_idx][op]
        positions[op] = {"y_start": y_cursor, "y_end": y_cursor + height}
        y_cursor += height + gap
    node_positions.append(positions)

max_y = max(pos["y_end"] for wave_pos in node_positions for pos in wave_pos.values())
x_mid = (x_positions[0] + x_positions[-1]) / 2

# Bottom strip rows (top-aligned): wave headers, encoding note, trend annotation
y_header, y_note, y_trend = -0.035 * max_y, -0.105 * max_y, -0.16 * max_y

# Figure: 3200x1800 landscape, toolbar disabled for correct PNG dimensions
p = figure(
    width=3200,
    height=1800,
    title="alluvial-opinion-flow · python · bokeh · anyplot.ai",
    x_range=(x_positions[0] - 1.9, x_positions[-1] + 1.9),
    y_range=(-0.21 * max_y, max_y * 1.12),
    tools="",
    toolbar_location=None,
    min_border_bottom=130,
    min_border_left=80,
    min_border_top=110,
    min_border_right=80,
)

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.align = "center"
p.title.text_color = INK
p.xgrid.visible = False
p.ygrid.visible = False
p.xaxis.visible = False
p.yaxis.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Subtle background panel behind the alluvial area
p.quad(
    left=x_positions[0] - node_width - 0.15,
    right=x_positions[-1] + node_width + 0.15,
    top=max_y + 0.01 * max_y,
    bottom=-0.008 * max_y,
    fill_color=ELEVATED_BG,
    fill_alpha=0.6,
    line_color=None,
)

# Subtitle
p.add_layout(
    Label(
        x=x_mid,
        y=max_y + 0.075 * max_y,
        text=f"Remote work policy survey — {total_respondents:,} respondents across {len(waves)} waves",
        text_font_size="32pt",
        text_align="center",
        text_baseline="top",
        text_color=INK_SOFT,
        text_font_style="italic",
    )
)

# Flow ribbons: cubic Bezier bands whose thickness is the respondent count
t_param = np.linspace(0, 1, 50)
ribbons = []
for w_idx, (wave, next_wave) in enumerate(transitions):
    x_start = x_positions[w_idx] + node_width / 2
    x_end = x_positions[w_idx + 1] - node_width / 2
    cx0 = x_start + (x_end - x_start) / 3
    cx1 = x_start + 2 * (x_end - x_start) / 3
    x_curve = (
        (1 - t_param) ** 3 * x_start
        + 3 * (1 - t_param) ** 2 * t_param * cx0
        + 3 * (1 - t_param) * t_param**2 * cx1
        + t_param**3 * x_end
    )

    source_cursors = {op: node_positions[w_idx][op]["y_start"] for op in opinions}
    target_cursors = {op: node_positions[w_idx + 1][op]["y_start"] for op in opinions}
    step = df[df[WAVE] == wave]
    for from_op, to_op, count in zip(step[SOURCE], step[TARGET], step[FLOW_COUNT], strict=True):
        y_src_bottom = source_cursors[from_op]
        y_src_top = y_src_bottom + count
        source_cursors[from_op] = y_src_top
        y_tgt_bottom = target_cursors[to_op]
        y_tgt_top = y_tgt_bottom + count
        target_cursors[to_op] = y_tgt_top

        y_top = (
            (1 - t_param) ** 3 * y_src_top
            + 3 * (1 - t_param) ** 2 * t_param * y_src_top
            + 3 * (1 - t_param) * t_param**2 * y_tgt_top
            + t_param**3 * y_tgt_top
        )
        y_bottom = (
            (1 - t_param) ** 3 * y_src_bottom
            + 3 * (1 - t_param) ** 2 * t_param * y_src_bottom
            + 3 * (1 - t_param) * t_param**2 * y_tgt_bottom
            + t_param**3 * y_tgt_bottom
        )

        is_stable = from_op == to_op
        pair_key = tuple(sorted([from_op, to_op]))
        is_net_highlight = not is_stable and (w_idx, pair_key) in net_highlights
        if is_net_highlight:
            is_net_highlight = net_highlights[(w_idx, pair_key)] == (from_op < to_op)  # dominant direction only
        if is_net_highlight:
            fill_alpha, line_w, line_c, line_a = 0.8, 5, INK, 1.0
        elif is_stable:
            fill_alpha, line_w, line_c, line_a = 0.6, 0.5, colors[from_op], 0.3
        else:
            fill_alpha, line_w, line_c, line_a = 0.30, 0.5, colors[from_op], 0.3

        ribbons.append(
            {
                "xs": list(x_curve) + list(x_curve[::-1]),
                "ys": list(y_top) + list(y_bottom[::-1]),
                "color": colors[from_op],
                "alpha": fill_alpha,
                "line_width": line_w,
                "line_color": line_c,
                "line_alpha": line_a,
                "net_highlight": is_net_highlight,
                "from_op": from_op,
                "to_op": to_op,
                "count": int(count),
                "wave": f"{wave} → {next_wave}",
                "flow_type": "Stable" if is_stable else "Changed",
            }
        )

# Changers first (behind), stable flows above them, outlined net shifts on top
ribbons.sort(key=lambda r: (r["net_highlight"], r["flow_type"] == "Stable"))
flow_source = ColumnDataSource({key: [r[key] for r in ribbons] for key in ribbons[0]})
flow_renderer = p.patches(
    xs="xs",
    ys="ys",
    fill_color="color",
    fill_alpha="alpha",
    line_color="line_color",
    line_alpha="line_alpha",
    line_width="line_width",
    source=flow_source,
)

p.add_tools(
    HoverTool(
        renderers=[flow_renderer],
        tooltips=[
            ("Transition", "@wave"),
            ("From", "@from_op"),
            ("To", "@to_op"),
            (FLOW_COUNT, "@count"),
            ("Type", "@flow_type"),
        ],
        point_policy="follow_mouse",
    )
)

# TapTool: a selected ribbon lights up, the others fade
flow_renderer.selection_glyph = flow_renderer.glyph.clone()
flow_renderer.selection_glyph.fill_alpha = 0.9
flow_renderer.selection_glyph.line_alpha = 0.9
flow_renderer.selection_glyph.line_width = 3
flow_renderer.nonselection_glyph = flow_renderer.glyph.clone()
flow_renderer.nonselection_glyph.fill_alpha = 0.1
flow_renderer.nonselection_glyph.line_alpha = 0.1
p.add_tools(TapTool(renderers=[flow_renderer]))

# Nodes: one renderer per category (they also feed the legend)
nodes = pd.DataFrame(
    [
        {
            "left": x_positions[w_idx] - node_width / 2,
            "right": x_positions[w_idx] + node_width / 2,
            "top": node_positions[w_idx][op]["y_end"],
            "bottom": node_positions[w_idx][op]["y_start"],
            "color": colors[op],
            "opinion": op,
            "wave": waves[w_idx],
            "count": node_totals[w_idx][op],
        }
        for w_idx in range(len(waves))
        for op in opinions
        if node_totals[w_idx][op] > 0
    ]
)
legend_items = []
for op in opinions:
    node_renderer = p.quad(
        left="left",
        right="right",
        top="top",
        bottom="bottom",
        fill_color="color",
        line_color=PAGE_BG,
        line_width=2,
        source=ColumnDataSource(nodes[nodes["opinion"] == op]),
    )
    legend_items.append(LegendItem(label=op, renderers=[node_renderer]))

# Node labels: name and count beside the first and last wave, count only in between
for node in nodes.itertuples():
    w_idx = waves.index(node.wave)
    y_mid = (node.top + node.bottom) / 2
    if w_idx == 0:
        label = Label(
            x=node.left - 0.05,
            y=y_mid,
            text=f"{node.opinion} ({node.count})",
            text_font_size="32pt",
            text_baseline="middle",
            text_align="right",
            text_color=INK,
        )
    elif w_idx == len(waves) - 1:
        label = Label(
            x=node.right + 0.05,
            y=y_mid,
            text=f"{node.opinion} ({node.count})",
            text_font_size="32pt",
            text_baseline="middle",
            text_color=INK,
        )
    else:
        label = Label(
            x=(node.left + node.right) / 2,
            y=y_mid,
            text=str(node.count),
            text_font_size="32pt",
            text_align="center",
            text_baseline="middle",
            text_color="#FFFFFF",
        )
    p.add_layout(label)

# Wave column headers
for x, wave in zip(x_positions, waves, strict=True):
    p.add_layout(
        Label(
            x=x,
            y=y_header,
            text=wave,
            text_font_size="34pt",
            text_align="center",
            text_baseline="top",
            text_color=INK,
            text_font_style="bold",
        )
    )

# Legend
legend = Legend(
    items=legend_items,
    location="top_right",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_width=36,
    glyph_height=36,
    spacing=12,
    padding=20,
    background_fill_alpha=0.92,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    border_line_width=1.5,
    title=SOURCE,
    title_text_font_size="34pt",
    title_text_color=INK,
    title_text_font_style="italic",
)
p.add_layout(legend, "right")

# Encoding note
p.add_layout(
    Label(
        x=x_mid,
        y=y_note,
        text="Solid flows = stable opinion  ·  Faded flows = opinion changed  ·  Outlined flows = largest net shifts",
        text_font_size="32pt",
        text_align="center",
        text_baseline="top",
        text_color=INK_MUTED,
    )
)

# Trend annotation: change in the most positive, middle and most negative category, first to last wave
trend_parts = []
for op in (opinions[0], opinions[len(opinions) // 2], opinions[-1]):
    first, last = node_totals[0][op], node_totals[-1][op]
    if first > 0:
        change = (last / first - 1) * 100
        trend_parts.append(f"{op} {'grew' if change >= 0 else 'shrank'} {change:+.0f}%".replace("-", "−"))
p.add_layout(
    Label(
        x=x_mid,
        y=y_trend,
        text="▲ Polarization trend: " + "  ·  ".join(trend_parts),
        text_font_size="32pt",
        text_align="center",
        text_baseline="top",
        text_color=INK,
        text_font_style="bold",
    )
)

# Save HTML artifact (interactive catalog output)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome with the viewport pinned to the canvas
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")

"""anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Rectangle
from matplotlib.sankey import Sankey


# Theme tokens (Imprint palette; see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette, all eight positions in canonical order. The two flow stages take
# positions 1 and 2: generation inputs in brand green, end-use distribution in lavender.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout cycles of matplotlib's Sankey, one entry per flow in order (-1 down, 0 straight, 1 up)
IN_ORIENTATIONS = (-1, 0, 1, 1)
IN_PATHLENGTHS = (0.5, 0.3, 0.9, 0.75)
OUT_ORIENTATIONS = (-1, 0, 1, 1)
OUT_PATHLENGTHS = (1.0, 0.95, 0.9, 0.6)
IN_NUDGES = ((-0.95, -0.25), (-0.1, -0.55), (0.0, 0.0), (-0.4, 0.15))  # label offsets in diagram units
OUT_NUDGES = ((0.45, -0.35), (0.2, 0.28), (0.0, 0.0), (0.3, 0.05))
LOSS_NUDGE = (-0.4, -0.2)
HUB_NUDGES = ((-1.05, 0.0), (0.73, 0.33))  # hub label offsets from the junction between two hubs
BAR_THICKNESS = 0.07  # node bar depth in diagram units
LINK_PATHLENGTH = 0.4  # the flow that joins two hubs
LABEL_FONTSIZE = 18

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Flow (TWh)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# Energy flow from primary sources through generation and the grid to end-use sectors.
df = pd.DataFrame(
    {
        SOURCE: ["Coal", "Natural Gas", "Nuclear", "Renewables"] + ["Generation"] * 2 + ["Grid"] * 4,
        TARGET: ["Generation"] * 4 + ["Losses", "Grid"] + ["Residential", "Commercial", "Industrial", "Transport"],
        VALUE: [120, 90, 60, 30, 100, 200, 55, 45, 80, 20],
    }
)

# Plot: reads only df and the constants above
# Hubs are the nodes that both receive and send flow; each one becomes one Sankey diagram.
senders = set(df[SOURCE])
hubs = [node for node in df[TARGET].unique() if node in senders] or [df[TARGET].iloc[0]]
scale = 0.75 / max(df.loc[df[TARGET] == hub, VALUE].sum() for hub in hubs)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sankey = Sankey(
    ax=ax,
    tolerance=scale * df[VALUE].sum(),  # a user's table need not balance at every hub
    scale=scale,
    offset=0.25,
    head_angle=120,
    format="",
    unit="",
    gap=1.2,
    radius=0.15,
    shoulder=0.04,
    margin=0.6,
)
previous_count = 0
drawn = []
for k, hub in enumerate(hubs):
    previous = hubs[k - 1] if k > 0 else None
    following = hubs[k + 1] if k + 1 < len(hubs) else None
    inflows = df[df[TARGET] == hub]
    outflows = df[df[SOURCE] == hub]
    link_in = inflows[inflows[SOURCE] == previous]
    inflows = inflows[inflows[SOURCE] != previous]
    link_out = outflows[outflows[TARGET] == following]
    outflows = outflows[outflows[TARGET] != following]

    # (label, signed flow, orientation, pathlength, nudge); the joining flow carries no label
    items = [("", row[VALUE], 0, LINK_PATHLENGTH, (0, 0)) for _, row in link_in.iterrows()]
    for i, (_, row) in enumerate(inflows.iterrows()):
        items.append(
            (
                f"{row[SOURCE]}\n{row[VALUE]:g} TWh",
                row[VALUE],
                IN_ORIENTATIONS[i % 4],
                IN_PATHLENGTHS[i % 4],
                IN_NUDGES[i % 4],
            )
        )
    for i, (_, row) in enumerate(outflows.iterrows()):
        nudge = OUT_NUDGES[i % 4] if k > 0 else LOSS_NUDGE
        items.append(
            (f"{row[TARGET]}\n{row[VALUE]:g} TWh", -row[VALUE], OUT_ORIENTATIONS[i % 4], OUT_PATHLENGTHS[i % 4], nudge)
        )
    items += [("", -row[VALUE], 0, LINK_PATHLENGTH, (0, 0)) for _, row in link_out.iterrows()]

    sankey.add(
        flows=[item[1] for item in items],
        labels=[item[0] for item in items],
        orientations=[item[2] for item in items],
        pathlengths=[item[3] for item in items],
        prior=k - 1 if k > 0 and len(link_in) else None,
        connect=(previous_count - 1, 0) if k > 0 and len(link_in) else None,
        facecolor=IMPRINT_PALETTE[k % len(IMPRINT_PALETTE)],
        edgecolor="none",
        alpha=0.85,
    )
    previous_count = len(items)
    drawn.append(items)

# Labels and node bars: bars sit at the arrow ends, as tall as their link is wide
diagrams = sankey.finish()
for k, (hub, diagram, items) in enumerate(zip(hubs, diagrams, drawn, strict=True)):
    for text, tip, (_, flow, orientation, _, (dx, dy)) in zip(diagram.texts, diagram.tips, items, strict=True):
        x, y = text.get_position()
        text.set_position((x + dx, y + dy))
        text.set_fontsize(LABEL_FONTSIZE)
        text.set_fontweight("bold")
        text.set_color(INK)
        if text.get_text():
            bar_w, bar_h = (
                (BAR_THICKNESS, abs(flow) * scale) if orientation == 0 else (abs(flow) * scale, BAR_THICKNESS)
            )
            ax.add_patch(
                Rectangle(
                    (tip[0] - bar_w / 2, tip[1] - bar_h / 2),
                    bar_w,
                    bar_h,
                    facecolor=IMPRINT_PALETTE[k % 8],
                    edgecolor="none",
                )
            )
    # Hub label at the junction shared with the neighbouring hub
    junction = diagram.tips[-1] if k + 1 < len(hubs) else diagram.tips[0]
    hub_dx, hub_dy = HUB_NUDGES[k % len(HUB_NUDGES)]
    ax.text(
        junction[0] + hub_dx,
        junction[1] + hub_dy,
        hub,
        ha="center",
        va="center",
        fontsize=LABEL_FONTSIZE,
        fontweight="bold",
        color=INK,
    )

ax.set_title("sankey-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=30)
ax.axis("off")
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)

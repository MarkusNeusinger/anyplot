""" anyplot.ai
polar-bar: Polar Bar Chart (Wind Rose)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: speed classes are ordered, so they take steps of the imprint_seq marks ramp
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
DIRECTION = "Wind direction"  # role: direction
SPEED = "Wind speed"  # role: extra
FREQUENCY = "Frequency (% of observations)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
speed_classes = ["Calm (0-5 m/s)", "Moderate (5-10 m/s)", "Strong (>10 m/s)"]
counts = {
    speed_classes[0]: [12, 8, 15, 6, 18, 10, 22, 14],
    speed_classes[1]: [8, 5, 10, 4, 12, 7, 15, 9],
    speed_classes[2]: [4, 2, 5, 2, 6, 3, 8, 4],
}
total_obs = sum(sum(v) for v in counts.values())
df = pd.DataFrame(
    {
        DIRECTION: directions * len(speed_classes),
        SPEED: [s for s in speed_classes for _ in directions],
        FREQUENCY: [100 * c / total_obs for s in speed_classes for c in counts[s]],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DIRECTION, columns=SPEED, values=FREQUENCY, sort=False, aggfunc="sum")
angles = np.linspace(0, 2 * np.pi, len(table.index), endpoint=False)
width = 2 * np.pi / len(table.index) * 0.8
top = np.nanmax(table.sum(axis=1).to_numpy())

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.1, right=0.9, top=0.88, bottom=0.22)

step_colors = imprint_seq(np.linspace(0, 1, len(table.columns)))
bottom = np.zeros(len(table.index))
for i, speed in enumerate(table.columns):
    values = table[speed].fillna(0).to_numpy()
    ax.bar(
        angles, values, width=width, bottom=bottom, color=step_colors[i], edgecolor=INK_SOFT, linewidth=0.8, label=speed
    )
    bottom = bottom + values

# Compass orientation: North at top, clockwise
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_xticks(angles)
ax.set_xticklabels(table.index, fontsize=11, fontweight="bold", color=INK)
ax.tick_params(axis="x", pad=6)

# Radial axis from zero; labels sit in the gap between the N and NE bars
ax.set_ylim(0, top * 1.1)
ax.yaxis.set_major_locator(MaxNLocator(nbins=3, steps=[1, 2, 5, 10]))
ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
ax.tick_params(axis="y", labelsize=8, labelcolor=INK_SOFT)
ax.set_rlabel_position(22.5)
ax.grid(True, alpha=0.2, linestyle="-", linewidth=0.6, color=INK_SOFT)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(0.8)

# Style
ax.set_title("polar-bar · python · matplotlib · anyplot.ai", fontsize=13, pad=34, fontweight="bold", color=INK)
fig.text(0.5, 0.135, FREQUENCY, ha="center", fontsize=9, color=INK)
leg = ax.legend(
    title=SPEED, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=len(table.columns), fontsize=8, title_fontsize=9
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)
plt.setp(leg.get_title(), color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

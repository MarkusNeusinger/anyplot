"""anyplot.ai
quiver-basic: Basic Quiver Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the real matplotlib package
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (arrows sit on the page), stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
X_KM = "Distance East of Eddy Center (km)"  # role: x
Y_KM = "Distance North of Eddy Center (km)"  # role: y
U_MS = "Eastward current (m/s)"  # role: u
V_MS = "Northward current (m/s)"  # role: v
SPEED = "Current Speed (m/s)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("currents.csv")
# Rankine combined vortex, a textbook model for an ocean mesoscale eddy:
# solid-body rotation inside the core radius, irrotational 1/r decay outside.
# This keeps arrows near the center visible (unlike a pure u=-y, v=x field,
# whose magnitude vanishes to zero exactly at the origin) while still tapering
# gently at the domain edges.
km = np.linspace(-60, 60, 17)
gx, gy = np.meshgrid(km, km)
radius = np.hypot(gx, gy)
angle = np.arctan2(gy, gx)
core_radius = 20.0  # km, radius of peak tangential speed
v_max = 1.2  # m/s, peak tangential current speed at the core edge
tangential = np.where(
    radius <= core_radius, v_max * radius / core_radius, v_max * core_radius / np.where(radius == 0, 1e-6, radius)
)
df = pd.DataFrame(
    {
        X_KM: gx.ravel(),
        Y_KM: gy.ravel(),
        U_MS: (-tangential * np.sin(angle)).ravel(),
        V_MS: (tangential * np.cos(angle)).ravel(),
        SPEED: tangential.ravel(),
    }
)

# Plot: reads only df and the constants above
key_speed = np.ceil(df[SPEED].max() * 10) / 10  # reference arrow, rounded up to 0.1 m/s

grid_step = np.diff(np.sort(df[X_KM].unique())).min()  # longest arrow spans 0.9 grid spacings

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

quiver = ax.quiver(
    df[X_KM],
    df[Y_KM],
    df[U_MS],
    df[V_MS],
    df[SPEED],
    cmap=imprint_seq,
    angles="xy",
    scale_units="xy",
    scale=df[SPEED].max() / (0.9 * grid_step),
    width=0.007,
    headwidth=4,
    headlength=5,
    headaxislength=4.5,
)

# Reference arrow anchors the eye to an exact speed, since color alone only
# conveys relative magnitude.
ax.quiverkey(
    quiver,
    X=0.86,
    Y=0.95,
    U=key_speed,
    label=f"{key_speed:.1f} m/s",
    labelpos="S",
    coordinates="axes",
    color=INK,
    labelcolor=INK,
    fontproperties={"size": 8},
)

# Colorbar
cbar = plt.colorbar(quiver, ax=ax, shrink=0.8, pad=0.03)
cbar.set_label(SPEED, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.ax.set_facecolor(PAGE_BG)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
title = "quiver-basic · python · matplotlib · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

ax.set_xlabel(X_KM, fontsize=10, color=INK)
ax.set_ylabel(Y_KM, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_aspect("equal")
# Headroom above the top row of arrows, so the reference arrow sits clear of the field
y_span = df[Y_KM].max() - df[Y_KM].min()
ax.set_ylim(top=df[Y_KM].max() + 0.14 * y_span)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.grid(True, alpha=0.15, linewidth=0.8, color=INK)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # do NOT add bbox_inches='tight'

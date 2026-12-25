""" anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 (brand green) belongs to the moving observer alone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[3]  # ochre: the light lines, a colour no worldline uses

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
BETA = 0.6  # speed of the moving observer, v / c
WORLDLINE = "worldline"  # kind of a point on a moving object's path
EVENT = "event"  # kind of a single event

# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
POSITION = "Position x (light-nanoseconds)"  # role: x
TIME = "Time ct (light-nanoseconds)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("beamline_events.csv")
# A beamline lab: the target at x = 0 and a detector 6 light-ns downstream stay at rest,
# a particle bunch leaves the target at the origin at 0.6 c, two flashes fire at the target
# and at the detector, and a laser pulse marks one more event.
gamma_sample = 1 / np.sqrt(1 - BETA**2)
bunch_ct = np.linspace(0, 9, 10)
flash_ct_prime = 2.0
df = pd.concat(
    [
        pd.DataFrame(
            {OBJECT: "Target (at rest)", KIND: WORLDLINE, STEP: [1, 2], POSITION: [0.0, 0.0], TIME: [-3.0, 9.0]}
        ),
        pd.DataFrame(
            {OBJECT: "Detector (at rest)", KIND: WORLDLINE, STEP: [1, 2], POSITION: [6.0, 6.0], TIME: [-3.0, 9.0]}
        ),
        pd.DataFrame(
            {
                OBJECT: "Particle bunch",
                KIND: WORLDLINE,
                STEP: np.arange(1, len(bunch_ct) + 1),
                POSITION: BETA * bunch_ct,
                TIME: bunch_ct,
            }
        ),
        pd.DataFrame(
            {
                OBJECT: ["Flash A", "Flash B", "Laser pulse"],
                KIND: EVENT,
                STEP: 1,
                POSITION: [0.0, 6.0, 3.5],
                TIME: [flash_ct_prime / gamma_sample, flash_ct_prime / gamma_sample + BETA * 6.0, 6.5],
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
gamma = 1 / np.sqrt(1 - BETA**2)
df["x_prime"] = gamma * (df[POSITION] - BETA * df[TIME])
df["ct_prime"] = gamma * (df[TIME] - BETA * df[POSITION])
worldlines = df[df[KIND] == WORLDLINE].sort_values([OBJECT, STEP], kind="stable")
events = df[df[KIND] == EVENT]

values = pd.concat([df[POSITION], df[TIME]])
span = values.max() - values.min()
pad = 0.08 * span
lo = min(values.min() - pad, -pad)
hi = max(values.max() + pad, pad)
tick_len = 0.011 * (hi - lo)
tick_unit = np.diff(MaxNLocator(nbins=14, steps=[1, 2, 5, 10]).tick_values(lo, hi))[0]
eps = 1e-9 * span
xs = np.linspace(lo, hi, 400)

# A worldline that runs along the ct' axis is the moving observer: it takes brand green
names = list(dict.fromkeys(df.loc[df[KIND] == WORLDLINE, OBJECT]))
on_ct_prime = {
    name: np.allclose(
        worldlines.loc[worldlines[OBJECT] == name, POSITION], BETA * worldlines.loc[worldlines[OBJECT] == name, TIME]
    )
    for name in names
}
others = [name for name in names if not on_ct_prime[name]]
observer = next((name for name in names if on_ct_prime[name]), "Moving observer")
line_colors = {name: BRAND for name in names if on_ct_prime[name]}
line_colors.update({name: IMPRINT_PALETTE[[1, 2, 4, 5, 6, 7][i]] for i, name in enumerate(others)})

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ax.set_aspect("equal")

# Light cone: future and past in one neutral tint, elsewhere left unfilled
ax.fill_between(xs, np.abs(xs), hi, where=np.abs(xs) <= hi, color=INK_MUTED, alpha=0.10, linewidth=0, zorder=0)
ax.fill_between(xs, lo, -np.abs(xs), where=-np.abs(xs) >= lo, color=INK_MUTED, alpha=0.10, linewidth=0, zorder=0)
ax.plot(xs, xs, color=LIGHT_COLOR, linewidth=1.6, linestyle=(0, (6, 3)), zorder=2)
ax.plot(xs, -xs, color=LIGHT_COLOR, linewidth=1.6, linestyle=(0, (6, 3)), zorder=2)
ax.text(
    -lo * 0.62 + 0.01 * span,
    lo * 0.62 + 0.01 * span,
    "light  x = −ct",
    color=LIGHT_COLOR,
    fontsize=8,
    fontweight="bold",
    rotation=-45,
    rotation_mode="anchor",
    ha="center",
    va="bottom",
    transform_rotates_text=True,
)
# Region names sit inside their cone, between the ct axis and the lines that bound it
ax.text(lo * 0.5, hi * 0.88, "FUTURE", color=INK_MUTED, fontsize=10, fontweight="bold", ha="center", va="center")
ax.text(-lo * 0.45, lo * 0.82, "PAST", color=INK_MUTED, fontsize=10, fontweight="bold", ha="center", va="center")
ax.text(
    worldlines.loc[worldlines[OBJECT].isin(others), POSITION].max() + 0.09 * span,
    lo * 0.5,
    "ELSEWHERE",
    color=INK_MUTED,
    fontsize=10,
    fontweight="bold",
    ha="left",
    va="center",
)

# Upright axes x and ct through the origin, neutral ink, with unit ticks
ax.axhline(0, color=INK, linewidth=1.1, zorder=3)
ax.axvline(0, color=INK, linewidth=1.1, zorder=3)
for k in tick_unit * np.arange(np.ceil(lo / tick_unit), np.floor(hi / tick_unit) + 1):
    if abs(k) > eps:
        ax.plot([k, k], [-tick_len, tick_len], color=INK, linewidth=1.0, zorder=3)
        ax.plot([-tick_len, tick_len], [k, k], color=INK, linewidth=1.0, zorder=3)
ax.text(hi - 0.01 * span, 0.015 * span, "x", color=INK, fontsize=11, fontstyle="italic", ha="right", va="bottom")
ax.text(0.015 * span, hi - 0.01 * span, "ct", color=INK, fontsize=11, fontstyle="italic", ha="left", va="top")

# Tilted axes of the moving observer: ct' is x = beta*ct, x' is ct = beta*x
ax.plot(BETA * xs, xs, color=BRAND, linewidth=1.4, zorder=3)
ax.plot(xs, BETA * xs, color=BRAND, linewidth=1.4, zorder=3)
norm = np.hypot(1, BETA)
for n in np.arange(np.ceil(lo / gamma / tick_unit), np.floor(hi / gamma / tick_unit) + 1):
    if n == 0:
        continue
    k = n * tick_unit
    labeled = n % 2 == 0  # every second tilted tick carries its number
    side = np.sign(n)  # negative ticks label on the far side of the axis, away from the light line
    # tick on the x' axis at x' = k, perpendicular to (1, beta)
    px, pc = gamma * k, gamma * BETA * k
    nx, nc = -BETA / norm, 1 / norm
    ax.plot([px - nx * tick_len, px + nx * tick_len], [pc - nc * tick_len, pc + nc * tick_len], color=BRAND, lw=1.2)
    if labeled:
        ax.text(
            px + side * 3.2 * tick_len * BETA / norm,
            pc - side * 3.2 * tick_len / norm,
            f"{k:g}".replace("-", "−"),
            color=BRAND,
            fontsize=8,
            ha="center",
            va="center",
        )
    # tick on the ct' axis at ct' = k, perpendicular to (beta, 1)
    px, pc = gamma * BETA * k, gamma * k
    nx, nc = 1 / norm, -BETA / norm
    ax.plot([px - nx * tick_len, px + nx * tick_len], [pc - nc * tick_len, pc + nc * tick_len], color=BRAND, lw=1.2)
    if labeled:
        ax.text(
            px - side * 3.2 * tick_len / norm,
            pc + side * 3.2 * tick_len * BETA / norm,
            f"{k:g}".replace("-", "−"),
            color=BRAND,
            fontsize=8,
            ha="center",
            va="center",
        )
ax.text(
    hi - 0.01 * span,
    BETA * hi + 0.02 * span,
    "x′",
    color=BRAND,
    fontsize=11,
    fontstyle="italic",
    fontweight="bold",
    ha="right",
    va="bottom",
)
ax.text(
    BETA * hi + 0.02 * span,
    hi - 0.01 * span,
    "ct′",
    color=BRAND,
    fontsize=11,
    fontstyle="italic",
    fontweight="bold",
    ha="left",
    va="top",
)
ax.text(
    BETA * hi * 0.93 - 0.03 * span,
    hi * 0.93,
    f"{observer}\nv = {BETA:g}c,  γ = {gamma:.2f}",
    color=BRAND,
    fontsize=8,
    fontweight="bold",
    ha="right",
    va="center",
)

# Worldlines, each one connected line in step order, thicker than the axes they run along
sns.lineplot(
    data=worldlines,
    x=POSITION,
    y=TIME,
    hue=OBJECT,
    units=OBJECT,
    estimator=None,
    sort=False,
    palette=line_colors,
    linewidth=3.4,
    legend=False,
    ax=ax,
    zorder=4,
)
for name in others:
    start = worldlines[worldlines[OBJECT] == name].iloc[0]
    ax.text(
        start[POSITION] + 0.012 * span,
        lo + 0.01 * span,  # from the bottom edge, clear of the x axis and the light lines
        name,
        color=line_colors[name],
        fontsize=8,
        fontweight="bold",
        ha="left",
        va="bottom",
        rotation=90,
    )

# Events simultaneous for the moving observer: one line parallel to x' through them
for ct_prime, group in events.groupby(events["ct_prime"].round(6)):
    if len(group) > 1:
        ax.plot(xs, BETA * xs + ct_prime / gamma, color=BRAND, linewidth=1.1, alpha=0.85, zorder=3)
        ax.text(
            group[POSITION].max() + 0.045 * span,
            BETA * (group[POSITION].max() + 0.045 * span) + ct_prime / gamma - 0.012 * span,
            f"same ct′ = {ct_prime:g}",
            color=BRAND,
            fontsize=8,
            rotation=np.degrees(np.arctan(BETA)),
            rotation_mode="anchor",
            ha="left",
            va="top",
            transform_rotates_text=True,
        )

# Events off all four axes: dashed lines parallel to the tilted axes, ending on them
for _, ev in events.iterrows():
    off_axes = min(abs(ev[POSITION]), abs(ev[TIME]), abs(ev["x_prime"]), abs(ev["ct_prime"])) > eps
    if off_axes:
        ct_prime_foot = (gamma * BETA * ev["ct_prime"], gamma * ev["ct_prime"])
        x_prime_foot = (gamma * ev["x_prime"], gamma * BETA * ev["x_prime"])
        for fx, fc in (ct_prime_foot, x_prime_foot):
            ax.plot([ev[POSITION], fx], [ev[TIME], fc], color=BRAND, linewidth=1.3, linestyle=(0, (4, 2.5)), zorder=3)
        ax.scatter(*zip(ct_prime_foot, x_prime_foot, strict=True), s=22, color=BRAND, zorder=5, linewidths=0)

sns.scatterplot(
    data=events, x=POSITION, y=TIME, color=INK, marker="o", s=110, edgecolor=PAGE_BG, linewidth=1.2, ax=ax, zorder=6
)
# Event labels carry no box: each sits in free space next to its point, and a thin neutral leader joins the
# label to the point where it stands apart. Placement is (dx, dy of the label junction in span units, ha, leader end)
placement = {"Laser pulse": (0.025, 0.042, "right", None), "Flash A": (-0.017, 0.217, "right", -0.033)}
placement_flash_b = (0.033, -0.217, "left", 0.075)
for _, ev in events.iterrows():
    dx, dy, ha, leader = placement.get(
        ev[OBJECT], placement_flash_b if ev[POSITION] > BETA * ev[TIME] else (0.02, 0.04, "left", None)
    )
    jx, jy = ev[POSITION] + dx * span, ev[TIME] + dy * span
    if leader is not None:
        ax.plot([ev[POSITION], jx], [ev[TIME], jy + leader * span], color=INK_MUTED, linewidth=0.8, zorder=5)
    ax.text(
        jx,
        jy,
        f"{ev[OBJECT]}\n" + f"(x, ct) = ({ev[POSITION]:.1f}, {ev[TIME]:.1f})".replace("-", "−"),
        color=INK,
        fontsize=8,
        ha=ha,
        va="bottom",
        zorder=7,
    )
    ax.text(
        jx,
        jy,
        f"(x′, ct′) = ({ev['x_prime']:.1f}, {ev['ct_prime']:.1f})".replace("-", "−"),
        color=BRAND,
        fontsize=8,
        fontweight="bold",
        ha=ha,
        va="top",
        zorder=7,
    )

# Style
ax.set_title("line-spacetime-minkowski · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(POSITION, fontsize=10)
ax.set_ylabel(TIME, fontsize=10)
ax.tick_params(axis="both", labelsize=8, length=0)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

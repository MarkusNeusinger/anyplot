""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: demand takes position 1, supply position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SURPLUS_UNIT = "thousand dollars per month"  # quantity unit × price unit


def unit_of(label):
    """The unit inside a column title's parentheses, or an empty string."""
    return label[label.find("(") + 1 : label.rfind(")")] if "(" in label else ""


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand pairs per month)"  # role: quantity
PRICE = "Price (dollars per pair)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("market.csv")
pairs = np.linspace(0, 45, 91)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: pairs, PRICE: 180 - 4.5 * pairs + 0.03 * pairs**2}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: pairs, PRICE: 20 + 2 * pairs + 0.02 * pairs**2}),
        pd.DataFrame(
            {CURVE: "Supply after higher shipping costs", QUANTITY: pairs, PRICE: 50 + 2 * pairs + 0.02 * pairs**2}
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
curves = list(table.columns)
slopes = {c: table[c].dropna().iloc[-1] - table[c].dropna().iloc[0] for c in curves}
demand = next((c for c in curves if slopes[c] < 0), None)
supply = next((c for c in curves if slopes[c] > 0), None)
colors = {demand: IMPRINT_PALETTE[0], supply: IMPRINT_PALETTE[1]}
shifted = [c for c in curves if c not in (demand, supply)]


def crossing(falling, rising):
    """First crossing (quantity, price) of two curves of table, interpolated between rows; None if they don't cross."""
    if falling is None or rising is None:
        return None
    both = table[[falling, rising]].dropna()
    q, gap = both.index.to_numpy(float), (both[falling] - both[rising]).to_numpy()
    flips = np.flatnonzero(np.diff(np.sign(gap)) != 0)
    if flips.size == 0:
        return None
    i = flips[0]
    q_cross = q[i] + gap[i] / (gap[i] - gap[i + 1]) * (q[i + 1] - q[i])
    return q_cross, np.interp(q_cross, q, both[falling])


equilibrium = crossing(demand, supply)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for curve in (c for c in (demand, supply) if c is not None):
    rows = table[curve].dropna()
    ax.plot(rows.index, rows, color=colors[curve], linewidth=2.8, solid_capstyle="round", zorder=3)
    ax.annotate(
        curve,
        xy=(rows.index[-1], rows.iloc[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=colors[curve],
    )

# Shifted curves: the color of the original they share a direction with, dashed, with their own crossing
for curve in shifted:
    rows = table[curve].dropna()
    original = demand if slopes[curve] < 0 else supply
    color = colors[original] if original is not None else INK_SOFT
    ax.plot(rows.index, rows, color=color, linewidth=2.2, linestyle=(0, (5, 3)), alpha=0.75, zorder=2)
    ax.annotate(
        curve,
        xy=(rows.index[-1], rows.iloc[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=8,
        color=color,
    )
    shifted_eq = crossing(curve, supply) if original == demand else crossing(demand, curve)
    if shifted_eq is None:
        continue
    q_new, p_new = shifted_eq
    ax.plot(q_new, p_new, "o", ms=7, mfc=PAGE_BG, mec=INK_SOFT, mew=1.6, zorder=5)
    ax.annotate(
        f"Equilibrium after the shift\n{q_new:.1f} {unit_of(QUANTITY)}\nat {p_new:.2f} {unit_of(PRICE)}",
        xy=(q_new, p_new),
        xytext=(10, 60),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=7.5,
        color=INK_SOFT,
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.8, "shrinkB": 5},
    )

# Equilibrium, guides and surplus areas: drawn when demand and supply cross
if equilibrium is not None:
    q_eq, p_eq = equilibrium

    # Surplus areas: the drawn rows up to the equilibrium quantity, closed at the crossing
    inside = table[table.index < q_eq]
    q_area = np.append(inside.index.to_numpy(float), q_eq)
    demand_area = pd.Series(np.append(inside[demand].to_numpy(), p_eq), index=q_area).dropna()
    supply_area = pd.Series(np.append(inside[supply].to_numpy(), p_eq), index=q_area).dropna()
    consumer_surplus = np.trapezoid(demand_area - p_eq, demand_area.index)
    producer_surplus = np.trapezoid(p_eq - supply_area, supply_area.index)
    ax.fill_between(demand_area.index, demand_area, p_eq, color=colors[demand], alpha=0.22, linewidth=0)
    ax.fill_between(supply_area.index, p_eq, supply_area, color=colors[supply], alpha=0.28, linewidth=0)

    # Marker and dashed guides that end at both axes
    ax.plot([q_eq, q_eq], [0, p_eq], color=INK, linewidth=1.1, linestyle=(0, (4, 3)), zorder=4)
    ax.plot([0, q_eq], [p_eq, p_eq], color=INK, linewidth=1.1, linestyle=(0, (4, 3)), zorder=4)
    ax.plot(q_eq, p_eq, "o", ms=8, color=INK, mec=PAGE_BG, mew=1.5, zorder=6)
    ax.annotate(
        f"Equilibrium\n{q_eq:.1f} {unit_of(QUANTITY)}\nat {p_eq:.2f} {unit_of(PRICE)}",
        xy=(q_eq, p_eq),
        xytext=(60, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=8,
        fontweight="bold",
        color=INK,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.6},
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.8, "shrinkB": 5},
        zorder=7,
    )

    # Area names and sizes near each area's centroid, on a soft backing so crossing lines don't cut the text
    area_unit = SURPLUS_UNIT.replace(" per ", "\nper ", 1)
    for name, size, top, bottom, height in (
        ("Consumer surplus", consumer_surplus, demand_area.iloc[0], p_eq, 0.3),
        ("Producer surplus", producer_surplus, p_eq, supply_area.iloc[0], 0.58),
    ):
        ax.text(
            q_eq * 0.27,
            bottom + (top - bottom) * height,
            f"{name}\n{size:,.0f}\n{area_unit}",
            ha="center",
            va="center",
            fontsize=7.5,
            color=INK,
            linespacing=1.25,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.7},
            zorder=2.5,
        )

# Style
title = "Winter Boot Market · line-supply-demand · python · matplotlib · anyplot.ai"
ax.set_title(
    title,
    fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12,
    fontweight="medium",
    color=INK,
    pad=12,
)
ax.set_xlabel(QUANTITY, fontsize=10, color=INK)
ax.set_ylabel(PRICE, fontsize=10, color=INK)
ax.set_xlim(0, table.index.max() * 1.28)
ax.set_ylim(0, np.nanmax(table.to_numpy()) * 1.06)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

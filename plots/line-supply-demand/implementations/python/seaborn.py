""" anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: demand-type curves take position 1, supply-type curves position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.color": INK,
        "grid.alpha": 0.15,
    },
)

# Constants
AREA_UNIT = "thousand dollars per month"  # quantity unit × price unit, the unit of a surplus area


def unit_of(column):
    """The unit written in parentheses at the end of a column name, or an empty string."""
    found = re.search(r"\(([^()]*)\)\s*$", column)
    return found.group(1) if found else ""


def crossing(q, upper, lower):
    """First quantity and price where the curve `upper` falls below `lower`, linearly interpolated."""
    valid = ~(np.isnan(upper) | np.isnan(lower))
    q, upper, lower = q[valid], upper[valid], lower[valid]
    gap = upper - lower
    changes = np.nonzero((gap[:-1] >= 0) & (gap[1:] < 0))[0]
    if len(changes) == 0:
        return None
    i = changes[0]
    t = gap[i] / (gap[i] - gap[i + 1])
    return q[i] + t * (q[i + 1] - q[i]), upper[i] + t * (upper[i + 1] - upper[i])


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand skeins per month)"  # role: quantity
PRICE = "Price (dollars per skein)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("yarn_market.csv")
# A regional market for hand-dyed knitting yarn; a wool shortage lifts the supply curve
skeins = np.linspace(0, 60, 121)
df = pd.DataFrame(
    {
        CURVE: ["Demand"] * len(skeins) + ["Supply"] * len(skeins) + ["Supply after a wool shortage"] * len(skeins),
        QUANTITY: np.tile(skeins, 3),
        PRICE: np.concatenate([60 * np.exp(-0.022 * skeins), 6 + 0.45 * skeins, 15 + 0.45 * skeins]),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
quantities = table.index.to_numpy(dtype=float)
curves = list(df[CURVE].dropna().unique())

# A curve whose price falls over quantity is a demand curve, a rising one a supply curve;
# the first of each kind is the original, every later one a shifted curve
falling = {}
for curve in curves:
    prices = table[curve].dropna()
    falling[curve] = prices.iloc[-1] < prices.iloc[0]
demand = next((c for c in curves if falling[c]), None)
supply = next((c for c in curves if not falling[c]), None)
shifted = [c for c in curves if c not in (demand, supply)]
colors = {c: IMPRINT_PALETTE[0] if falling[c] else IMPRINT_PALETTE[1] for c in curves}
dashes = {c: (4, 2) if c in shifted else "" for c in curves}

title = "Hand-Dyed Yarn Market · line-supply-demand · python · seaborn · anyplot.ai"
title_size = max(8, round(12 * min(1.0, 67 / len(title))))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.lineplot(
    data=df,
    x=QUANTITY,
    y=PRICE,
    hue=CURVE,
    style=CURVE,
    palette=colors,
    dashes=dashes,
    linewidth=3,
    legend=False,
    ax=ax,
)

# Each curve named at its right end
for curve in curves:
    prices = table[curve].dropna()
    ax.annotate(
        curve,
        xy=(prices.index[-1], prices.iloc[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=colors[curve],
        annotation_clip=False,
    )

# Equilibrium of the original curves, its guides and the two surplus areas
if demand is not None and supply is not None:
    equilibrium = crossing(quantities, table[demand].to_numpy(), table[supply].to_numpy())
    if equilibrium is not None:
        q_eq, p_eq = equilibrium
        left = quantities < q_eq
        q_area = np.append(quantities[left], q_eq)
        demand_area = np.append(table[demand].to_numpy()[left], p_eq)
        supply_area = np.append(table[supply].to_numpy()[left], p_eq)
        valid = ~(np.isnan(demand_area) | np.isnan(supply_area))
        q_area, demand_area, supply_area = q_area[valid], demand_area[valid], supply_area[valid]
        consumer_surplus = np.trapezoid(demand_area - p_eq, q_area)
        producer_surplus = np.trapezoid(p_eq - supply_area, q_area)

        ax.fill_between(q_area, demand_area, p_eq, color=colors[demand], alpha=0.28, linewidth=0)
        ax.fill_between(q_area, p_eq, supply_area, color=colors[supply], alpha=0.28, linewidth=0)
        ax.plot([q_eq, q_eq], [0, p_eq], color=INK, linestyle="--", linewidth=1.3, zorder=3)
        ax.plot([0, q_eq], [p_eq, p_eq], color=INK, linestyle="--", linewidth=1.3, zorder=3)
        ax.scatter([q_eq], [p_eq], s=110, color=INK, edgecolor=PAGE_BG, linewidth=1.5, zorder=5)
        ax.annotate(
            f"Equilibrium\n{p_eq:.2f} {unit_of(PRICE)}\n{q_eq:.1f} {unit_of(QUANTITY)}",
            xy=(q_eq, 0),
            xytext=(8, 8),
            textcoords="offset points",
            ha="left",
            va="bottom",
            fontsize=8,
            color=INK,
            linespacing=1.35,
        )

        # Consumer surplus label inside its area, near the centroid of the region
        cs_x = q_eq / 3
        cs_y = p_eq + (np.interp(cs_x, q_area, demand_area) - p_eq) / 3
        ax.text(
            cs_x,
            cs_y,
            f"Consumer surplus\n{consumer_surplus:.3g} {AREA_UNIT}",
            ha="center",
            va="center",
            fontsize=8.5,
            color=INK,
            linespacing=1.35,
        )

        # Producer surplus label below the supply curve, with a leader line into its area
        ps_target_x = q_eq / 3
        ps_target_y = p_eq - (p_eq - np.interp(ps_target_x, q_area, supply_area)) / 3
        ps_text_x = q_eq * 0.62
        ps_text_y = np.interp(ps_text_x, q_area, supply_area) * 0.4
        ax.annotate(
            f"Producer surplus\n{producer_surplus:.3g} {AREA_UNIT}",
            xy=(ps_target_x, ps_target_y),
            xytext=(ps_text_x, ps_text_y),
            ha="center",
            va="center",
            fontsize=8.5,
            color=INK,
            linespacing=1.35,
            arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 1.0, "shrinkA": 4, "shrinkB": 0},
        )

        # Each shifted curve gets its own equilibrium with the other original curve, unshaded
        for curve in shifted:
            other = supply if falling[curve] else demand
            pair = (table[curve], table[other]) if falling[curve] else (table[other], table[curve])
            shifted_eq = crossing(quantities, pair[0].to_numpy(), pair[1].to_numpy())
            if shifted_eq is None:
                continue
            q_new, p_new = shifted_eq
            ax.scatter([q_new], [p_new], s=95, color=PAGE_BG, edgecolor=colors[curve], linewidth=2.2, zorder=5)
            ax.annotate(
                f"{curve}\n{p_new:.2f} {unit_of(PRICE)}\n{q_new:.1f} {unit_of(QUANTITY)}",
                xy=(q_new, p_new),
                xytext=(6, 34),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
                color=INK,
                linespacing=1.35,
            )

# Style
ax.set_title(title, fontsize=title_size, fontweight="medium", color=INK)
ax.set_xlabel(QUANTITY, fontsize=10, color=INK)
ax.set_ylabel(PRICE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.set_xlim(0, np.nanmax(quantities))
ax.set_ylim(0, np.nanmax(table.to_numpy()) * 1.06)
ax.yaxis.grid(True, linewidth=0.8)
sns.despine(ax=ax)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

""" anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme-adaptive chrome tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: department branches take positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Team"  # role: level_2
LEVEL_3 = "Project"  # role: level_3
VALUE = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    [
        ("Engineering", "Frontend", "Web App", 150),
        ("Engineering", "Frontend", "Mobile", 120),
        ("Engineering", "Backend", "API", 180),
        ("Engineering", "Backend", "Database", 90),
        ("Engineering", "DevOps", "Cloud", 100),
        ("Engineering", "DevOps", "CI/CD", 60),
        ("Sales", "North", "Enterprise", 200),
        ("Sales", "North", "SMB", 80),
        ("Sales", "South", "Enterprise", 150),
        ("Sales", "South", "SMB", 70),
        ("Marketing", "Digital", "SEO", 60),
        ("Marketing", "Digital", "Ads", 140),
        ("Marketing", "Brand", "Events", 80),
        ("Marketing", "Brand", "Content", 50),
    ],
    columns=[LEVEL_1, LEVEL_2, LEVEL_3, VALUE],
)


# Plot: reads only df and the constants above
def tint(hex_color, f):
    """Mix a hex color toward white by fraction f."""
    rgb = np.array([int(hex_color[j : j + 2], 16) / 255 for j in (1, 3, 5)])
    return tuple(rgb + (1 - rgb) * f)


# One list per ring, in the data's own order; every child stays inside its parent's span
level1_names, level1_values, level1_colors = [], [], []
level2_names, level2_values, level2_colors = [], [], []
level3_names, level3_values, level3_colors = [], [], []

for i, (dept, dept_rows) in enumerate(df.groupby(LEVEL_1, sort=False)):
    base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    level1_names.append(dept)
    level1_values.append(dept_rows[VALUE].sum())
    level1_colors.append(base)

    teams = dept_rows.groupby(LEVEL_2, sort=False)
    for j, (team, team_rows) in enumerate(teams):
        level2_names.append(team)
        level2_values.append(team_rows[VALUE].sum())
        level2_colors.append(tint(base, 0.38 + 0.12 * j / max(teams.ngroups - 1, 1)))

        for k, (proj, value) in enumerate(zip(team_rows[LEVEL_3], team_rows[VALUE], strict=True)):
            level3_names.append(proj)
            level3_values.append(value)
            level3_colors.append(tint(base, 0.58 + 0.12 * k / max(len(team_rows) - 1, 1)))

# Square canvas for a radial chart
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

LABEL_INK = "#1A1A17"
ring_width = 0.35
inner_radius = 0.25
ring_style = {"width": ring_width, "edgecolor": PAGE_BG, "linewidth": 2.5}

# Level 3 (outermost ring)
wedges3, _ = ax.pie(
    level3_values,
    radius=inner_radius + 3 * ring_width,
    colors=level3_colors,
    startangle=90,
    counterclock=False,
    wedgeprops=ring_style,
)

# Level 2 (middle ring)
wedges2, _ = ax.pie(
    level2_values,
    radius=inner_radius + 2 * ring_width,
    colors=level2_colors,
    startangle=90,
    counterclock=False,
    wedgeprops=ring_style,
)

# Level 1 (innermost ring)
wedges1, _ = ax.pie(
    level1_values,
    radius=inner_radius + ring_width,
    colors=level1_colors,
    startangle=90,
    counterclock=False,
    wedgeprops=ring_style,
)

# Segment labels at ring midpoints; the tinted ring fills are theme-constant and
# pale, so the label ink is constant dark in both themes
for wedges, names, ring, fontsize, color, min_angle, weight, tangential in (
    (wedges1, level1_names, 0.5, 11, None, 0, "bold", True),
    (wedges2, level2_names, 1.5, 9, LABEL_INK, 15, "normal", False),
    (wedges3, level3_names, 2.5, 8, LABEL_INK, 12, "normal", False),
):
    for wedge, name in zip(wedges, names, strict=True):
        if wedge.theta2 - wedge.theta1 > min_angle:
            deg = (wedge.theta1 + wedge.theta2) / 2
            ang = np.radians(deg)
            r_mid = inner_radius + ring * ring_width
            # The innermost ring is narrower than its labels, so those run along the arc, kept upright
            rotation = deg % 180 - 90 if tangential else 0
            # Inner ring: pick the ink with the higher contrast on this branch's fill
            label_color = color
            if label_color is None:
                lin = np.array(wedge.get_facecolor()[:3]) ** 2.2
                luminance = lin @ [0.2126, 0.7152, 0.0722]
                label_color = LABEL_INK if luminance > 0.18 else "white"
            ax.text(
                r_mid * np.cos(ang),
                r_mid * np.sin(ang),
                name,
                ha="center",
                va="center",
                rotation=rotation,
                rotation_mode="anchor",
                fontsize=fontsize,
                fontweight=weight,
                color=label_color,
            )

ax.set_aspect("equal")

title = "Company Budget · sunburst-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=9, fontweight="bold", pad=14, color=INK)
fig.subplots_adjust(left=0.03, right=0.97, top=0.9, bottom=0.03)

# Save: bbox_inches stays default (None) so figsize x dpi hits 2400x2400 exactly
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

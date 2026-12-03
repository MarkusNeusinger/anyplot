"""anyplot.ai
count-basic: Basic Count Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os
import sys
from pathlib import Path


# Avoid shadowing by the matplotlib.py file in same directory
script_dir = Path(__file__).parent
old_path = sys.path[:]
sys.path = [p for p in sys.path if str(p) != str(script_dir)]

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402


sys.path = old_path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series uses position 1
BRAND = "#009E73"

# Library setup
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
    },
)

# Columns: set these to your table's column names
LANGUAGE = "Preferred language"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
np.random.seed(42)
languages = ["Python", "JavaScript", "Java", "C++", "Go", "Rust", "TypeScript", "Ruby"]
weights = [0.28, 0.22, 0.15, 0.10, 0.08, 0.07, 0.06, 0.04]
df = pd.DataFrame({LANGUAGE: np.random.choice(languages, size=500, p=weights)})

# Plot: reads only df and the constants above
counts = df[LANGUAGE].value_counts()
order = counts.index.tolist()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
sns.countplot(data=df, x=LANGUAGE, order=order, color=BRAND, ax=ax)

# Count and share of all observations above each bar
ax.bar_label(
    ax.containers[0], labels=[f"{n}\n{n / counts.sum():.0%}" for n in counts], padding=3, fontsize=8, color=INK
)
ax.set_ylim(0, counts.max() * 1.18)
ax.yaxis.get_major_locator().set_params(integer=True)

# Style
ax.set_title("count-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(LANGUAGE, fontsize=10)
ax.set_ylabel("Count", fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

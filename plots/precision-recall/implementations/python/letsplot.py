"""anyplot.ai
precision-recall: Precision-Recall Curve
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F405
from lets_plot import ggsave
from sklearn.metrics import average_precision_score, precision_recall_curve


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
F1_LEVELS = [0.2, 0.4, 0.6, 0.8]  # iso-F1 reference contours

# Columns: set these to your table's column names
Y_TRUE = "y_true"  # role: y_true
Y_SCORES = ["y_score"]  # role: y_scores
RECALL = "Recall (Sensitivity)"  # role: extra
PRECISION = "Precision (PPV)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
# X-ray images of 500 metal castings, 100 of them with a flaw; the score is the detector's flaw probability
np.random.seed(42)
n_flawed = 100
n_sound = 400
df = pd.DataFrame(
    {
        Y_TRUE: np.concatenate([np.ones(n_flawed), np.zeros(n_sound)]),
        Y_SCORES[0]: np.concatenate([np.random.beta(5, 2, n_flawed), np.random.beta(2, 5, n_sound)]),
    }
)

# Plot: reads only df and the constants above
# Rows with a missing label or score are left out; the highest label value is the positive class
valid = df.dropna(subset=[Y_TRUE, Y_SCORES[0]])
is_positive = (valid[Y_TRUE] == valid[Y_TRUE].max()).astype(int)
positive_ratio = is_positive.mean()
precision, recall, _ = precision_recall_curve(is_positive, valid[Y_SCORES[0]])
average_precision = average_precision_score(is_positive, valid[Y_SCORES[0]])

# scikit-learn lists thresholds from low to high, so recall falls; reverse it to read left to right
precision, recall = precision[::-1], recall[::-1]

# Stepped line: each threshold lifts or lowers precision at its recall, then holds it to the next one
df_curve = pd.DataFrame(
    {
        RECALL: np.repeat(recall, 2)[:-1],
        PRECISION: np.repeat(precision, 2)[1:],
        "model": f"Flaw detector (AP = {average_precision:.3f})",
    }
)

# Iso-F1 contours: each starts at precision 1, with its label just above that end
label_y = precision.max() + 0.035
f1_rows = []
f1_labels = []
for f1 in F1_LEVELS:
    x = np.linspace(f1 / (2 - f1), 1, 100)
    f1_rows.append(pd.DataFrame({RECALL: x, PRECISION: f1 * x / (2 * x - f1), "f1": f"F1 = {f1:.1f}"}))
    f1_labels.append({RECALL: x[0], PRECISION: label_y, "label": f"F1 = {f1:.1f}"})
df_f1 = pd.concat(f1_rows)
df_f1_labels = pd.DataFrame(f1_labels)

# Baseline label sits under the baseline, right of the F1 = 0.2 contour's descent
df_baseline = pd.DataFrame(
    {
        RECALL: [df_curve[RECALL].max() - 0.02],
        PRECISION: [positive_ratio * 0.3],
        "label": [f"Random baseline ({positive_ratio * 100:.0f} % of castings have a flaw)"],
    }
)

plot = (
    ggplot()
    # Iso-F1 curves (background)
    + geom_line(
        data=df_f1,
        mapping=aes(x=RECALL, y=PRECISION, group="f1"),
        color=INK_SOFT,
        alpha=0.3,
        size=0.6,
        linetype="dotted",
    )
    + geom_text(data=df_f1_labels, mapping=aes(x=RECALL, y=PRECISION, label="label"), color=INK_MUTED, size=5)
    # Main precision-recall curve
    + geom_line(data=df_curve, mapping=aes(x=RECALL, y=PRECISION, color="model"), size=1.0)
    # Baseline: random classifier
    + geom_hline(yintercept=positive_ratio, color=IMPRINT_PALETTE[1], size=0.8, linetype="dashed")
    + geom_text(
        data=df_baseline, mapping=aes(x=RECALL, y=PRECISION, label="label"), color=INK_SOFT, size=5, hjust="right"
    )
    + labs(title="precision-recall · python · letsplot · anyplot.ai", color="")
    + scale_x_continuous(limits=[0, 1.0], breaks=np.arange(0, 1.01, 0.2).round(1).tolist())
    + scale_y_continuous(limits=[0, label_y + 0.045], breaks=np.arange(0, 1.01, 0.2).round(1).tolist())
    + scale_color_manual(values=IMPRINT_PALETTE)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=RULE, size=0.3),
        axis_line=element_line(color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="top",
    )
)

# Save PNG (scale 4 = 3200 x 1800 px) and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

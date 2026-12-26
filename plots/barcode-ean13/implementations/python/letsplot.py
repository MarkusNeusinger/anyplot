"""anyplot.ai
barcode-ean13: EAN-13 Barcode
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    geom_rect,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    layer_tooltips,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# A barcode reader needs dark bars on a light ground in both themes: the symbol sits on a light tile
TILE_BG = "#FAF8F1"
BAR_COLOR = "#1A1A17"

# EAN-13 encoding patterns (L, G, R codes — 7 modules each)
L_CODES = {
    "0": "0001101",
    "1": "0011001",
    "2": "0010011",
    "3": "0111101",
    "4": "0100011",
    "5": "0110001",
    "6": "0101111",
    "7": "0111011",
    "8": "0110111",
    "9": "0001011",
}
G_CODES = {
    "0": "0100111",
    "1": "0110011",
    "2": "0011011",
    "3": "0100001",
    "4": "0011101",
    "5": "0111001",
    "6": "0000101",
    "7": "0010001",
    "8": "0001001",
    "9": "0010111",
}
R_CODES = {
    "0": "1110010",
    "1": "1100110",
    "2": "1101100",
    "3": "1000010",
    "4": "1011100",
    "5": "1001110",
    "6": "1010000",
    "7": "1000100",
    "8": "1001000",
    "9": "1110100",
}
FIRST_DIGIT_PATTERNS = {
    "0": "LLLLLL",
    "1": "LLGLGG",
    "2": "LLGGLG",
    "3": "LLGGGL",
    "4": "LGLLGG",
    "5": "LGGLLG",
    "6": "LGGGLL",
    "7": "LGLGLG",
    "8": "LGLGGL",
    "9": "LGGLGL",
}

# Columns
XMIN = "xmin"  # role: extra
XMAX = "xmax"  # role: extra
YMIN = "ymin"  # role: extra
YMAX = "ymax"  # role: extra
SECTION = "section"  # role: extra
POSITION = "position"  # role: extra
X = "x"  # role: extra
Y = "y"  # role: extra
LABEL = "label"  # role: extra

# Data — German product EAN-13 (4006381333931)
raw_code = "4006381333931"
module_width = 3
bar_y_min = 35
bar_y_max = bar_y_min + 80  # 80-unit bar height
left_quiet = 11  # quiet zone in modules, at least 11 on the left and 7 on the right
right_quiet = 7
page_pad = 18  # page margin around the light tile
tile_x0 = page_pad
guard_y_min = bar_y_min - 10  # guard bars reach 10 units lower, down between the digit groups

# Inline check digit calculation
digits_12 = raw_code[:12]
check_total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits_12))
check_digit = str((10 - (check_total % 10)) % 10)
full_code = digits_12 + check_digit if len(raw_code) == 12 else raw_code

# Inline EAN-13 bit-pattern encoding
first_digit = full_code[0]
left_digits = full_code[1:7]
right_digits = full_code[7:13]
parity = FIRST_DIGIT_PATTERNS[first_digit]

bars_pattern = "101"
for i, d in enumerate(left_digits):
    bars_pattern += L_CODES[d] if parity[i] == "L" else G_CODES[d]
bars_pattern += "01010"
for d in right_digits:
    bars_pattern += R_CODES[d]
bars_pattern += "101"

# Section label for each bit position — used in interactive HTML tooltips
section_labels = ["Start Guard"] * 3
for i in range(6):
    section_labels += [f"Left digit {i + 1}: {left_digits[i]}"] * 7
section_labels += ["Center Guard"] * 5
for i in range(6):
    section_labels += [f"Right digit {i + 7}: {right_digits[i]}"] * 7
section_labels += ["End Guard"] * 3

# Guard bar bit positions (start, center, end) — drawn longer, reaching below the regular bars
guard_positions = set(range(3)) | set(range(45, 50)) | set(range(92, 95))

# Inline bar rectangle generation
bars = []
x_pos = tile_x0 + left_quiet * module_width  # left quiet zone offset
for i, bit in enumerate(bars_pattern):
    if bit == "1":
        y_min = guard_y_min if i in guard_positions else bar_y_min
        bars.append(
            {
                XMIN: float(x_pos),
                XMAX: float(x_pos + module_width),
                YMIN: float(y_min),
                YMAX: float(bar_y_max),
                SECTION: section_labels[i],
                POSITION: i,
            }
        )
    x_pos += module_width

tile_x1 = x_pos + right_quiet * module_width  # right quiet zone
total_width = tile_x1 + page_pad
df_tile = pd.DataFrame({XMIN: [tile_x0], XMAX: [tile_x1], YMIN: [0.0], YMAX: [bar_y_max + 12.0]})
df_bars = pd.DataFrame(bars)

# Digit label positions
quiet_zone = tile_x0 + left_quiet * module_width
start_guard_end = quiet_zone + 3 * module_width
left_digit_width = 7 * module_width
center_guard_start = start_guard_end + 42 * module_width
right_start = center_guard_start + 5 * module_width

text_y = bar_y_min - 22
digit_labels = [{X: quiet_zone - 5.5 * module_width, Y: text_y, LABEL: full_code[0]}]
for i, d in enumerate(full_code[1:7]):
    digit_labels.append({X: start_guard_end + (i + 0.5) * left_digit_width, Y: text_y, LABEL: d})
for i, d in enumerate(full_code[7:13]):
    digit_labels.append({X: right_start + (i + 0.5) * left_digit_width, Y: text_y, LABEL: d})
df_digits = pd.DataFrame(digit_labels)

title_str = "barcode-ean13 · python · letsplot · anyplot.ai"
df_title = pd.DataFrame({X: [total_width / 2], Y: [bar_y_max + 32], LABEL: [title_str]})

# Plot
plot = (
    ggplot()
    + geom_rect(
        aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX),
        data=df_tile,
        fill=TILE_BG,
        color=TILE_BG,
        size=0,
        tooltips="none",
    )
    + geom_rect(
        aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX),
        data=df_bars,
        fill=BAR_COLOR,
        color=BAR_COLOR,
        size=0,
        tooltips=layer_tooltips().line(f"@{SECTION}").line(f"Module @{POSITION}"),
    )
    + geom_text(aes(x=X, y=Y, label=LABEL), data=df_digits, size=16, family="monospace", color=BAR_COLOR)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=df_title, size=15, color=INK_SOFT)
    + xlim(0, total_width)
    + ylim(0, bar_y_max + 45)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

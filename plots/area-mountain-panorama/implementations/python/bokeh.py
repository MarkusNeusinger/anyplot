"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1, the skyline rim

# Rock tones from the nearest ridge to the farthest, and the sky gradient, per theme
ROCK_NEAR = "#1B2029" if THEME == "light" else "#07090C"
ROCK_FAR = "#6A7D9B" if THEME == "light" else "#41557A"
SKY_TOP = "#4A8EC4" if THEME == "light" else "#081424"
SKY_HORIZON = "#D4EBF7" if THEME == "light" else "#1C2E45"
CREDIT_INK = "#F0EFE8"  # the credit sits on the darkest rock in both themes

# Constants
SKY_STEPS = 60  # stacked quads that build the sky gradient
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
COMPASS_STEP = 360 / len(COMPASS)  # degrees between two compass points
FOCAL_PEAK = "Piz Palü"  # the best-known summit of the view, set in bold
TIER_COUNT = 2  # label rows above the skyline, used in turn from west to east
HEADROOM = 0.42  # share of the skyline's height that stays free above it for the labels


def _lerp_hex(c0, c1, t):
    r0, g0, b0 = [int(c0[j : j + 2], 16) for j in (1, 3, 5)]
    r1, g1, b1 = [int(c1[j : j + 2], 16) for j in (1, 3, 5)]
    return "#{:02X}{:02X}{:02X}".format(int(r0 + t * (r1 - r0)), int(g0 + t * (g1 - g0)), int(b0 + t * (b1 - b0)))


# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: bearing_deg
VIEW = "View angle (°)"  # role: view_angle_deg
RIDGE = "Ridge"  # role: ridge
PEAK = "Summit"  # role: peak
ELEVATION = "Height (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv");
# one row per bearing and ridge (1 = nearest), summit name and height on the farthest ridge only
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Every number is the viewing angle in hundredths of a degree
RIDGE_1 = [
    "926 855 782 752 729 708 683 666 650 629 597 566 535 505 474 444 414 385 353 329 325 320 315 310 305 298 289 280 271 261 251 239 227 213 201 190 178 167 159 151 143 135",
    "129 126 124 121 118 115 113 110 108 105 103 101 99 96 94 91 88 84 79 74 69 64 60 55 50 45 40 35 30 25 20 14 8 2 0 -2 -5 -7 -10 -12 -15 -18 -21 -23 -26 -29 -31 -34 -37 -40",
    "-42 -46 -50 -54 -57 -61 -65 -69 -73 -77 -81 -84 -86 -89 -92 -94 -97 -101 -104 -111 -117 -124 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -123 -117 -111 -103 -94 -81 -68 -54 -40 -23 -4 16 40 51",
    "53 51 31 7 -12 -22 -16 -9 1 17 36 55 57 30 -10 -44 -72 -96 -117 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
]
RIDGE_2 = [
    "1014 1029 1042 1059 1063 1073 1093 1106 1111 1135 1142 1152 1159 1165 1166 1161 1152 1143 1140 1146 1154 1162 1171 1182 1191 1199 1206 1213 1218 1221 1222 1222 1221 1219",
    "1215 1209 1204 1196 1167 1151 1131 1108 1080 1054 1026 998 979 962 948 941 937 935 933 930 927 926 924 919 914 907 897 885 881 908 915 909 916 929 945 952 955 964 976 992",
    "1008 1020 1036 1041 1057 1071 1079 1079 1074 1065 1052 1049 1055 1064 1074 1076 1077 1078 1081 1083 1087 1092 1101 1125 1141 1158 1172 1185 1188 1195 1202 1206 1210 1212",
    "1221 1234 1248 1257 1261 1272 1282 1289 1290 1277 1258 1232 1216 1204 1196 1188 1180 1173 1166 1160 1157 1158 1163 1171 1185 1200 1212 1236 1264 1285 1297 1294 1288 1282",
    "1276 1267 1258 1250 1243 1236 1228 1197 1151 1101 1077 1057 1036 1015 993 978 967 961 957 954 952 953 958 965 974 982 992 1001 1010 1023 1028 1017 1001 967 933 899 875",
    "854 830 809 791 778 767 758 748 737 723 707 684 656 618 582 555 544 537 531 527 522 518 513 507 504 501 501 506 514 526 543 561 578 595 610 626 639 655 670 683 702 725",
    "752 780 804 826 829 833 830 824 811 795 780 750 732 728 700 684 671 671 668 663 651 637 626 616 610 603 593 581 572 564 554 544 538 532 521 510 498 492 488 480 471 465",
    "458 446 436 426 420 418 413 409 408 404 404 405 405 403 400 398 396 394 391 389 387 383 381 378 375 372 372 371 366 362 359 358 355 349 343 330 315 302 290 279 273 265",
    "256 250 235 220 207 194 182 171 158 148 136 122 105 84 63 40 13 -4 -18 -32 -45 -57 -69 -78 -88 -98 -107 -113 -126 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
    "-130 -130 -130 -130 -130 -130 -130 -130 -130 -130",
]
RIDGE_3 = [
    "1014 1029 1042 1059 1063 1073 1093 1106 1111 1135 1142 1152 1159 1165 1166 1161 1152 1143 1140 1146 1154 1162 1171 1182 1191 1199 1206 1213 1218 1221 1222 1222 1221 1219",
    "1215 1209 1204 1196 1167 1151 1131 1108 1080 1054 1026 998 979 962 948 941 937 935 933 930 927 926 924 919 914 907 897 885 881 908 915 909 916 929 945 952 955 964 976 992",
    "1008 1020 1036 1041 1057 1077 1099 1119 1134 1149 1157 1157 1155 1153 1149 1146 1143 1145 1145 1148 1153 1157 1162 1176 1192 1207 1224 1240 1256 1272 1283 1289 1300 1306",
    "1321 1327 1336 1343 1359 1367 1371 1367 1357 1339 1327 1317 1308 1304 1304 1300 1297 1303 1314 1325 1337 1348 1355 1363 1376 1388 1396 1392 1386 1378 1373 1369 1370 1370",
    "1369 1364 1360 1356 1350 1341 1332 1321 1308 1295 1289 1283 1282 1264 1247 1231 1228 1227 1225 1227 1231 1234 1235 1235 1234 1237 1243 1251 1246 1240 1215 1207 1199 1189",
    "1183 1166 1155 1136 1122 1109 1100 1093 1082 1082 1071 1057 1044 1033 1025 1017 1004 993 986 983 986 990 1002 1017 1034 1048 1066 1082 1097 1095 1086 1076 1067 1066 1067",
    "1073 1077 1082 1084 1085 1091 1101 1113 1124 1127 1127 1120 1103 1084 1069 1067 1068 1069 1074 1075 1065 1056 1065 1062 1051 1025 1000 972 952 940 930 918 906 897 886 875",
    "855 853 842 845 847 849 849 843 821 788 763 749 738 734 765 807 819 825 824 826 800 777 749 723 702 679 654 635 627 621 616 614 620 626 633 641 649 658 666 678 688 702",
    "722 740 755 767 779 789 797 803 808 814 819 824 831 839 847 860 873 889 901 916 929 949 961 977 1002 1008 1014 1014 1021 1035 1039 1045 1067 1090 1095 1091 1081 1070 1067",
    "1056 1043 1038 1039 1048 1048 1055 1043 1032 1017 1004 994 985 971 966 959 953 938 929 916 907 893 867 848 830 816 803 785 770 755 734 713 708 698 693 676 677 671 670 665",
    "665 655 642 619 610 575 546 526 533 536 556 579 607 650 663 702 727 743 743 732 720 712 710 705 688 677 676 669 667 669 662 651 652 648 644 650 649 652 667 690 697 720",
    "731 760 775 789 803 824 844 846 850 860 868 871 872 874 881 883 881 872 858 843 832 822 813 805 799 789 785 783 779 775 769 760 749 738 720 697 674 652 630 613 600 590",
    "580 568 560 552 545",
]
SUMMITS = [
    "Piz Cambrena; 157.625; 3606",
    "Piz Palü; 183.625; 3899",
    "Piz Spinas; 192.375; 3823",
    "Crast'Agüzza; 216.625; 3870",
    "Piz Bernina; 230.875; 4048",
    "Piz Prievlus; 246.375; 3609",
    "Piz Morteratsch; 256.375; 3751",
]
FIRST_BEARING, BEARING_STEP = 150.125, 0.25  # bearing of the first value and the step between values

frames = []
for ridge, lines in enumerate((RIDGE_1, RIDGE_2, RIDGE_3), start=1):
    angles = np.array(" ".join(lines).split(), dtype=float) / 100
    frames.append(
        pd.DataFrame({BEARING: FIRST_BEARING + BEARING_STEP * np.arange(len(angles)), VIEW: angles, RIDGE: ridge})
    )
df = pd.concat(frames, ignore_index=True)
summits = [line.split("; ") for line in SUMMITS]
farthest = df[RIDGE] == df[RIDGE].max()
df[PEAK] = df[BEARING].map({float(b): name for name, b, _ in summits}).where(farthest)
df[ELEVATION] = df[BEARING].map({float(b): float(h) for _, b, h in summits}).where(farthest)

# Plot: reads only df and the constants above
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_floor = df[VIEW].min()
skyline = df[df[RIDGE] == df[RIDGE].max()]
y_span = skyline[VIEW].max() - y_floor
y_top = skyline[VIEW].max() + HEADROOM * y_span
summit_rows = df[df[PEAK].notna()].sort_values(BEARING).reset_index(drop=True)

# Canvas — hard rule: 3200×1800 landscape
W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    title="Piz Palü and Piz Bernina from Diavolezza · area-mountain-panorama · python · bokeh · anyplot.ai",
    x_axis_label="Bearing (° clockwise from north)",
    x_range=Range1d(x_min, x_max),
    y_range=Range1d(y_floor, y_top),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,  # the default toolbar would shorten the PNG
    min_border_bottom=150,
    min_border_left=60,
    min_border_top=110,
    min_border_right=60,
)

# Atmospheric sky gradient, drawn first so the ridge layers cover it
for k in range(SKY_STEPS):
    t0, t1 = k / SKY_STEPS, (k + 1) / SKY_STEPS
    color = _lerp_hex(SKY_HORIZON, SKY_TOP, t0)
    p.quad(
        top=[y_floor + t1 * (y_top - y_floor)],
        bottom=[y_floor + t0 * (y_top - y_floor)],
        left=[x_min],
        right=[x_max],
        color=color,
        line_color=None,
    )

# Ridge layers from far to near, each filled down to the lower edge; the nearest is the darkest rock
ridges = sorted(df[RIDGE].unique(), reverse=True)
for rank, ridge in enumerate(ridges):
    rows = df[df[RIDGE] == ridge]
    tone = _lerp_hex(ROCK_FAR, ROCK_NEAR, rank / max(len(ridges) - 1, 1))
    p.patch(
        np.concatenate([[x_min], rows[BEARING], [x_max]]),
        np.concatenate([[y_floor], rows[VIEW], [y_floor]]),
        fill_color=tone,
        line_color=None,
    )
p.line(skyline[BEARING], skyline[VIEW], line_color=BRAND, line_width=3)

# Summit labels in staggered rows, thin leader lines from each top up to its label
tier_base = [skyline[VIEW].max() + (0.07 + 0.125 * k) * y_span for k in range(TIER_COUNT)]
for i, row in summit_rows.iterrows():
    name, bearing, top, height = row[PEAK], row[BEARING], row[VIEW], row[ELEVATION]
    focal = name == FOCAL_PEAK
    label_y = tier_base[i % TIER_COUNT]
    p.line(
        [bearing, bearing],
        [top + 0.02 * y_span, label_y - 0.01 * y_span],
        line_color=INK if focal else INK_SOFT,
        line_width=3 if focal else 2,
    )
    p.add_layout(
        Label(
            x=bearing,
            y=label_y,
            text=f"{height:.0f} m",
            text_color=INK_SOFT,
            text_font_size="26pt",
            text_align="center",
            text_baseline="bottom",
        )
    )
    p.add_layout(
        Label(
            x=bearing,
            y=label_y,
            y_offset=46,
            text=name,
            text_color=INK,
            text_font_size="34pt" if focal else "30pt",
            text_font_style="bold" if focal else "normal",
            text_align="center",
            text_baseline="bottom",
        )
    )

# Summit markers double as the hover targets of the interactive page
peak_source = ColumnDataSource(summit_rows)
markers = p.scatter(BEARING, VIEW, source=peak_source, size=18, fill_color=INK, line_color=PAGE_BG, line_width=2)
p.add_tools(HoverTool(renderers=[markers], tooltips=[(PEAK, f"@{{{PEAK}}}"), (ELEVATION, f"@{{{ELEVATION}}}{{0,0}}")]))

# Source credit on the nearest, darkest rock in the lower left corner
p.add_layout(
    Label(
        x=x_min,
        y=y_floor,
        x_offset=24,
        y_offset=20,
        text="Heights: © swisstopo",
        text_color=CREDIT_INK,
        text_font_size="26pt",
        text_baseline="bottom",
    )
)

# Typography
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"

# Bearing axis at the compass points inside the range; no vertical axis and no grid
compass_ticks = np.arange(np.ceil(x_min / COMPASS_STEP), np.floor(x_max / COMPASS_STEP) + 1) * COMPASS_STEP
p.xaxis.ticker = FixedTicker(ticks=list(compass_ticks))
p.xaxis.major_label_overrides = {
    float(b): f"{b:g}° {COMPASS[int(round(b / COMPASS_STEP)) % len(COMPASS)]}" for b in compass_ticks
}
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.visible = False
p.outline_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save interactive HTML (required catalog artifact)
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path), title="Piz Palü and Piz Bernina from Diavolezza · area-mountain-panorama · python · bokeh")
save(p)

# Screenshot via headless Chrome, with the viewport pinned to the figure size
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{html_path.resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

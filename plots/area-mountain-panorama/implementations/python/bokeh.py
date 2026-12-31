"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys
import time
from pathlib import Path


# Remove script's own directory from sys.path to prevent self-shadowing
# (this file is named bokeh.py; without this, `import bokeh` would find itself)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Rock tones from the nearest ridge (darkest) to the farthest, stepping toward the sky
ROCK = ["#1B2029", "#46556A", "#7C91A8"] if THEME == "light" else ["#06080B", "#17202C", "#2F4058"]
ROCK_TEXT = "#F0EFE8"  # small print sits on the near rock, dark in both themes
# Atmospheric sky gradient endpoints per theme
SKY_TOP = "#4A8EC4" if THEME == "light" else "#081424"
SKY_HORIZON = "#D4EBF7" if THEME == "light" else "#1C2E45"
BRAND = "#009E73"  # Imprint palette position 1, the summit markers

# Constants
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
COMPASS_STEP = 22.5  # degrees between two compass points
LABEL_TIERS = 3  # summit labels cycle through this many heights
FOCAL = "Piz Palü"  # the best-known summit, set in bold
SOURCE_NOTE = "Heights: © swisstopo"
PAGE_TITLE = "Piz Palü and Piz Bernina from Diavolezza · area-mountain-panorama · python · bokeh · anyplot.ai"

# Columns: set these to your table's column names
BEARING = "bearing_deg"  # role: bearing_deg
VIEW_ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Viewing angles in hundredths of a degree, bearings from 150.125 in steps of 0.25
FIRST_BEARING = 150.125
BEARING_STEP = 0.25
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
# Summit names and heights from swissNAMES3D: name, bearing, height in meters
SUMMITS = [
    ("Piz Cambrena", 157.625, 3606),
    ("Piz Palü", 183.625, 3899),
    ("Piz Spinas", 192.375, 3823),
    ("Crast'Agüzza", 216.625, 3870),
    ("Piz Bernina", 230.875, 4048),
    ("Piz Prievlus", 246.375, 3609),
    ("Piz Morteratsch", 256.375, 3751),
]
frames = []
for ridge_id, ridge_lines in enumerate([RIDGE_1, RIDGE_2, RIDGE_3], start=1):
    angles = np.array(" ".join(ridge_lines).split(), dtype=float) / 100
    frames.append(
        pd.DataFrame(
            {
                BEARING: FIRST_BEARING + BEARING_STEP * np.arange(len(angles)),
                VIEW_ANGLE: angles,
                RIDGE: ridge_id,
                PEAK: None,
                ELEVATION: np.nan,
            }
        )
    )
peak_names = {bearing: name for name, bearing, _ in SUMMITS}
peak_heights = {bearing: height for _, bearing, height in SUMMITS}
df = pd.concat(frames, ignore_index=True)
on_skyline = df[RIDGE] == df[RIDGE].max()
df = df.assign(
    **{
        PEAK: np.where(on_skyline, df[BEARING].map(peak_names), None),
        ELEVATION: np.where(on_skyline, df[BEARING].map(peak_heights), np.nan),
    }
)

# Plot: reads only df and the constants above
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_floor = df[VIEW_ANGLE].min()
summit_rows = df[df[PEAK].notna()].reset_index(drop=True)
skyline_top = df[VIEW_ANGLE].max()
tier_gap = 0.14 * (skyline_top - y_floor)  # vertical room of one label block
tier_base = [skyline_top + 0.45 * tier_gap + k * 1.25 * tier_gap for k in range(LABEL_TIERS)]
y_top = tier_base[-1] + 1.9 * tier_gap

# Canvas — hard rule: 3200×1800 landscape
W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    title=PAGE_TITLE,
    x_axis_label="Bearing, clockwise from north",
    x_range=(x_min, x_max),
    y_range=(y_floor, y_top),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,  # disable toolbar — adds ~30-50px above canvas in PNG
    min_border_bottom=170,
    min_border_left=40,
    min_border_top=110,
    min_border_right=40,
)

# Sky gradient: one image column of palette steps, drawn first so the ridges overlap it
sky_palette = []
for k in range(256):
    t = k / 255
    sky_palette.append(
        "#"
        + "".join(
            f"{round(int(SKY_HORIZON[j : j + 2], 16) * (1 - t) + int(SKY_TOP[j : j + 2], 16) * t):02X}"
            for j in (1, 3, 5)
        )
    )
p.image(
    image=[np.arange(256, dtype=float).reshape(256, 1)],
    x=x_min,
    y=y_floor,
    dw=x_max - x_min,
    dh=y_top - y_floor,
    color_mapper=LinearColorMapper(palette=sky_palette, low=0, high=255),
)

# Ridge layers from far (ridge 3) to near (ridge 1), each filled down to the lower edge
ridge_ids = sorted(df[RIDGE].dropna().unique())
for rank, ridge_id in reversed(list(enumerate(ridge_ids))):
    layer = df[df[RIDGE] == ridge_id]
    p.patch(
        np.concatenate([[x_min], layer[BEARING], [x_max]]),
        np.concatenate([[y_floor], layer[VIEW_ANGLE], [y_floor]]),
        fill_color=ROCK[min(rank, len(ROCK) - 1)],
        line_color=None,
    )

# Summit markers, leader lines and labels: name above, height below
labels = []
for i, row in summit_rows.iterrows():
    name, bearing, top, height = row[PEAK], row[BEARING], row[VIEW_ANGLE], row[ELEVATION]
    label_y = tier_base[i % LABEL_TIERS]
    is_focal = name == FOCAL
    p.line([bearing, bearing], [top, label_y], line_color=INK_SOFT, line_alpha=0.8, line_width=2.5)
    p.scatter([bearing], [top], size=22 if is_focal else 18, fill_color=BRAND, line_color=PAGE_BG, line_width=3)
    labels.append(
        Label(
            x=bearing,
            y=label_y,
            y_offset=6,
            text=f"{height:.0f} m",
            text_color=INK_SOFT,
            text_font_size="26pt",
            text_align="center",
            text_baseline="bottom",
        )
    )
    labels.append(
        Label(
            x=bearing,
            y=label_y,
            y_offset=52,
            text=name,
            text_color=INK,
            text_font_size="32pt",
            text_font_style="bold" if is_focal else "normal",
            text_align="center",
            text_baseline="bottom",
        )
    )

# Source credit in the lower left corner, on the nearest rock
labels.append(
    Label(
        x=x_min,
        y=y_floor,
        x_offset=24,
        y_offset=24,
        x_units="data",
        y_units="data",
        text=SOURCE_NOTE,
        text_color=ROCK_TEXT,
        text_font_size="24pt",
        text_baseline="bottom",
    )
)
for lbl in labels:
    p.add_layout(lbl)

# HoverTool on invisible hit targets at the labeled summits
peak_source = ColumnDataSource(summit_rows)
hover_targets = p.scatter(BEARING, VIEW_ANGLE, source=peak_source, size=40, fill_alpha=0.0, line_alpha=0.0)
p.add_tools(
    HoverTool(renderers=[hover_targets], tooltips=[("Summit", f"@{{{PEAK}}}"), ("Height", f"@{{{ELEVATION}}}{{0}} m")])
)

# Typography — title scaled down for its length (50pt default at 67 characters)
p.title.text_font_size = f"{round(50 * min(1.0, 67 / len(PAGE_TITLE)))}pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"

# Horizontal axis: bearings as compass points; no vertical axis, no grid
compass_ticks = [
    COMPASS_STEP * k for k in range(int(np.ceil(x_min / COMPASS_STEP)), int(np.floor(x_max / COMPASS_STEP)) + 1)
]
p.xaxis.ticker = FixedTicker(ticks=compass_ticks)
p.xaxis.major_label_overrides = {t: f"{COMPASS[round(t / COMPASS_STEP) % len(COMPASS)]} {t:g}°" for t in compass_ticks}
p.xaxis.axis_label_text_font_size = "36pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "30pt"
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
output_file(str(html_path), title=PAGE_TITLE)
save(p)

# Inject body background CSS to prevent thin border artifact in headless-Chrome screenshot
html_content = html_path.read_text()
body_style = f"<style>body{{margin:0;padding:0;background:{PAGE_BG};}}</style>"
html_content = html_content.replace("</head>", f"{body_style}\n</head>", 1)
html_path.write_text(html_content)

# Screenshot via headless Chrome — use CDP to set exact viewport to match figure dimensions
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

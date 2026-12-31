"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import textwrap

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the summit markers use position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Atmosphere: sky gradient behind the rock; the nearest ridge is the darkest, the farther ones fade toward the sky
SKY_HORIZON, SKY_ZENITH = ("#E4EDF1", "#86AECF") if THEME == "light" else ("#5A80A8", "#14233A")
ROCK_NEAR, ROCK_FAR = ("#1B252E", "#8CA0B3") if THEME == "light" else ("#06080B", "#34495F")
PRINT_COLOR = "#ECEAE0"  # small print on the nearest, darkest ridge in both themes

# Constants
COMPASS = {90.0: "E", 112.5: "ESE", 135.0: "SE", 157.5: "SSE", 180.0: "S", 202.5: "SSW"}  # compass points by bearing
ANCHOR = "Grand Combin"  # the focal summit, drawn in bold with the larger label
SOURCE = "Heights: © swisstopo"


def mix(c0, c1, t):
    """Hex color t of the way from c0 to c1."""
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - t) + int(c1[i : i + 2], 16) * t):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
BEARING = "bearing_deg"  # role: bearing_deg
ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per bearing and ridge; peak and elevation_m stand on the farthest ridge only.
FIRST_BEARING, STEP = 88.125, 0.25  # the first bearing and the step between values, in degrees
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Each ridge line holds the viewing angle in thousandths of a degree; ridge 1 is the nearest, ridge 4 the skyline.
RIDGE_1 = [
    "-4700 -4700 -4700 -4546 -4245 -3911 -3678 -3421 -3107 -2800 -2685 -2598 -2519 -2442 -2363 -2253 -2115 -2011 -1929 -1790 -1692 -1569 -1289 -1164 -961 -737 -486 -491 -535",
    "-576 -614 -656 -673 -675 -640 -640 -667 -696 -731 -749 -816 -889 -1053 -1313 -1487 -1484 -1467 -1428 -1382 -1360 -1346 -1356 -1413 -1447 -1496 -1630 -1637 -1590 -1527",
    "-1490 -1432 -1339 -1214 -1091 -946 -891 -870 -904 -983 -1074 -1192 -1309 -1432 -1516 -1588 -1699 -1811 -1901 -2080 -2255 -2409 -2555 -2586 -2498 -2539 -2585 -2606 -2812",
    "-2855 -2937 -2854 -2869 -2850 -2840 -2901 -2908 -2901 -2943 -2918 -2753 -2622 -2584 -2553 -2498 -2442 -2426 -2392 -2382 -2257 -2206 -2013 -1813 -1671 -1572 -1409 -1241",
    "-1279 -1322 -1284 -1306 -1427 -1496 -1562 -1570 -1662 -1741 -1825 -1949 -2087 -2046 -2046 -2048 -2041 -2010 -1974 -1917 -1884 -1661 -1407 -1196 -1048 -1000 -1066 -1143",
    "-1223 -1229 -1156 -1041 -982 -914 -840 -773 -728 -728 -710 -650 -562 -527 -486 -383 -304 -225 -187 -75 -17 2 -72 -93 -162 -260 -276 -346 -382 -454 -480 -542 -624 -732",
    "-787 -675 -660 -533 -488 -378 -249 -210 -199 -234 -241 -265 -357 -410 -545 -718 -840 -953 -854 -794 -759 -707 -653 -606 -563 -512 -470 -430 -390 -349 -299 -273 -174 -19",
    "95 155 207 251 298 335 361 401 436 456 447 603 814 1132 1309 1413 1501 1580 1663 1753 1839 1943 2068 2228 2252 2185 2078 1985 1930 1979 1949 1861 1689 1677 1780 1856 1966",
    "2083 1765 1253 408 184 -13 -132 -121 -104 -142 -503 -699 -910 -1359 -2095 -2640 -2938 -3108 -3311 -3561 -3696 -3747 -3814 -3902 -3930 -4006 -4087 -4148 -4162 -4078 -4032",
    "-4017 -3890 -3785 -3775 -3699 -3643 -3428 -3478 -3585 -3800 -3940 -4086 -4169 -4269 -4294 -4571 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700",
    "-4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700",
    "-4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700",
    "-4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4576 -4323 -4056 -3867 -3874 -3990 -4116 -4227 -4350 -4501 -4650 -4579 -4520 -4548 -4533",
    "-4539 -4638 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700",
    "-4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4680 -4573",
    "-4481 -4376 -4292 -4211 -4190 -4196 -4309 -4481 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700",
]
RIDGE_2 = [
    "-1727 -1687 -1701 -1693 -1653 -1572 -1478 -1330 -1141 -1010 -825 -539 -487 -521 -566 -525 -367 -182 -78 -43 -51 -51 -44 55 147 168 109 230 332 388 449 540 708 887 962",
    "1045 1050 1043 1005 973 924 899 884 869 870 858 832 826 789 767 680 602 450 355 228 89 14 -19 -46 -34 29 68 66 181 228 280 404 506 668 776 914 1071 1200 1405 1497 1517",
    "1604 1765 1798 1739 1575 1416 1255 1079 933 689 1041 1138 1253 1365 1389 1344 1315 1238 1141 1061 1022 1038 1017 982 896 744 587 428 158 9 -142 -302 -380 -387 -314 -313",
    "-315 -350 -184 -103 -40 -31 -48 -92 -144 -240 -363 -289 -262 -306 -415 -292 -128 -119 -175 -191 -251 -273 -301 -384 -457 -542 -662 -788 -998 -966 -790 -803 -829 -872 -903",
    "-917 -982 -914 -840 -773 -728 -728 -710 -650 -562 -527 -486 -383 -304 -225 -187 -75 -17 2 -72 -93 -162 -260 -276 -346 -355 -141 94 249 390 483 585 638 617 485 558 546 470",
    "434 410 494 663 827 1034 1100 1164 1208 1269 1347 1415 1473 1522 1573 1613 1657 1698 1743 1789 1820 1819 1806 1863 1991 2106 2187 2177 2086 2242 2370 2318 2238 2229 2158",
    "2112 2032 2076 2135 2177 2217 2183 2100 2038 2026 2001 1936 1839 1943 2068 2228 2252 2185 2078 1985 1930 1979 1949 1861 1689 1759 1833 1895 2067 2308 2369 2432 2502 2601",
    "2498 2211 1666 1620 1616 1607 1426 1197 849 738 517 340 191 115 155 172 177 233 405 434 374 314 31 -207 -463 -629 -744 -907 -1100 -1313 -1337 -1371 -1404 -1549 -1782",
    "-1827 -1919 -2043 -2192 -2395 -2587 -2794 -2890 -2956 -3011 -3064 -3080 -3151 -3274 -3367 -3447 -3465 -3584 -3707 -4039 -4222 -4415 -4526 -4592 -4690 -4700 -4700 -4700",
    "-4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4700 -4669 -4346 -4188 -4013 -3840 -3715 -3570 -3406 -3264 -3063 -2862 -2652 -2486 -2383 -2271 -2155 -2047 -1856 -1666",
    "-1455 -1154 -875 -607 -393 -182 41 316 618 790 929 997 1083 1202 1332 1434 1543 1686 1687 1593 1401 1296 1290 1237 1293 1292 1244 1168 1231 1256 1269 1134 1022 927 861",
    "801 724 641 537 416 296 128 -9 -47 -355 -536 -747 -815 -854 -890 -923 -951 -972 -975 -959 -946 -936 -920 -897 -863 -823 -767 -702 -626 -565 -509 -411 -357 -317 -140 128",
    "334 409 448 445 687 895 1143 1368 1587 1776 1803 1780 1598 1410 1264 1232 1356 1361 1284 1261 1256 1211 1328 1324 1309 1280 1225 1288 1405 1463 1515 1582 1633 1668 1631",
    "1591 1571 1549 1519 1425 1288 1149 955 832 766 829 758 648 519 440 368 309 147 -43 -189 -368 -501",
]
RIDGE_3 = [
    "-591 -466 -266 -170 -170 -228 -248 -336 -256 -233 -75 11 -80 -214 -208 -270 -228 -182 -78 -43 -51 -51 -44 55 147 168 109 230 332 388 449 540 708 887 962 1045 1050 1043",
    "1005 973 924 899 884 869 870 858 832 826 789 767 680 602 450 355 228 187 187 75 93 104 29 187 340 281 361 453 525 614 789 900 1005 1071 1200 1405 1497 1517 1604 1765 1798",
    "1739 1575 1416 1255 1079 933 689 1041 1138 1253 1365 1389 1344 1315 1238 1141 1061 1022 1038 1017 982 946 893 964 1012 970 893 891 964 899 780 720 656 600 506 368 167 27",
    "34 137 243 391 481 528 396 230 363 488 472 461 532 440 206 45 -86 -197 -373 -457 -542 -662 -788 -895 -966 -790 -803 -829 -872 -903 -917 -982 -914 -840 -683 -352 -89 227",
    "431 656 724 774 750 835 839 820 837 841 791 645 467 330 739 875 773 712 669 767 934 1044 1199 1381 1502 1719 1756 1699 1608 1641 1654 1637 1543 1499 1483 1455 1424 1400",
    "1418 1269 1347 1415 1473 1522 1573 1613 1657 1698 1743 1791 1822 1819 1806 1863 1991 2106 2187 2177 2086 2242 2370 2318 2238 2229 2158 2112 2032 2076 2135 2177 2217 2183",
    "2100 2038 2026 2001 1936 1839 1943 2068 2228 2252 2185 2078 1985 1930 1979 1949 1861 1689 1759 1833 1895 2067 2308 2369 2432 2502 2601 2498 2211 1666 1620 1616 1607 1426",
    "1197 849 738 517 340 191 115 155 172 177 233 405 434 374 314 31 -95 -1 91 169 110 -128 -392 -630 -739 -733 -701 -666 -473 -416 -370 -306 -383 -427 -522 -704 -887 -994",
    "-1199 -1338 -1420 -1521 -1610 -1753 -1866 -1768 -1670 -1555 -1383 -1179 -1045 -1066 -963 -789 -776 -707 -626 -629 -625 -625 -585 -360 -93 208 438 436 418 252 226 243 20",
    "-311 -655 -939 -1019 -872 -733 -553 -384 -298 -192 -99 -33 -47 -101 -144 -251 -269 -217 -71 124 316 618 790 929 997 1083 1202 1345 1515 1673 1720 1687 1618 1611 1626 1571",
    "1489 1644 1727 1798 1996 2233 2503 2782 2920 2956 2907 2841 2801 2784 2807 2836 2879 2869 2793 3108 3293 3417 3462 3371 3304 3216 3096 2969 2866 2816 2893 2990 2988 2765",
    "2656 2564 2137 1984 1636 1294 1067 940 937 969 961 956 863 333 334 409 450 601 687 895 1143 1368 1587 1776 1803 1780 1598 1410 1264 1232 1356 1361 1284 1261 1256 1211",
    "1328 1324 1309 1280 1225 1288 1405 1463 1515 1582 1633 1668 1631 1591 1571 1549 1519 1425 1288 1149 955 832 766 829 758 648 519 440 368 309 147 -43 -189 -368 -501",
]
RIDGE_4 = [
    "1393 1239 1189 1199 1313 1417 1365 1114 994 929 903 856 766 966 1079 1030 1155 1249 1325 1404 1513 1578 1567 1409 1176 1031 982 931 865 844 832 753 718 887 962 1045 1050",
    "1174 1365 1448 1436 1364 1163 1091 997 1103 1349 1409 1159 949 680 630 629 833 1165 1450 1785 2169 2376 2388 2312 2180 2040 1911 1731 1548 1441 1374 1287 1307 1296 1210",
    "1200 1405 1497 1517 1604 1765 1798 1739 1575 1416 1255 1132 1199 1288 1409 1423 1350 1422 1467 1344 1334 1304 1302 1208 1034 1156 1171 1191 1570 1825 2178 2115 1780 1693",
    "1655 1282 1142 1024 1086 1059 941 809 759 758 799 898 914 969 1165 1175 1417 1754 1759 1454 1226 1118 1062 1016 1133 1025 1064 1095 1260 1270 1279 1117 1151 1077 972 983",
    "1015 899 827 954 972 1030 979 943 823 781 831 844 831 688 656 724 774 750 835 839 820 837 841 791 645 487 456 739 875 773 712 669 767 934 1044 1199 1381 1502 1719 1756",
    "1699 1608 1641 1654 1637 1543 1499 1483 1455 1424 1400 1418 1269 1347 1415 1473 1522 1573 1613 1657 1698 1743 1791 1822 1819 1806 1863 1991 2106 2187 2177 2086 2242 2370",
    "2318 2238 2229 2158 2112 2032 2076 2135 2177 2217 2183 2100 2038 2026 2001 1936 1839 1943 2068 2228 2252 2185 2078 1985 1930 1979 1949 1861 1689 1759 1833 1895 2067 2308",
    "2369 2432 2502 2601 2498 2211 1666 1620 1616 1607 1426 1197 849 738 517 340 191 115 155 172 177 233 405 434 448 314 210 187 161 176 169 110 73 74 187 202 171 129 118 123",
    "10 -163 -207 -256 -427 -522 -554 -549 -609 -661 -736 -856 -988 -1118 -1081 -1025 -1029 -1094 -1180 -1129 -1021 -926 -859 -753 -683 -683 -473 -314 -164 -100 98 157 210 223",
    "255 438 436 418 293 301 279 283 223 -39 -78 11 96 20 -73 -151 -298 -192 -99 -33 -47 -101 -144 -251 -269 -217 -71 124 316 618 790 929 997 1083 1202 1345 1515 1673 1720",
    "1687 1618 1611 1626 1571 1489 1644 1727 1798 1996 2233 2503 2782 2920 2956 2907 2841 2801 2784 2807 2836 2879 2869 2793 3108 3293 3417 3462 3371 3304 3216 3096 2969 2866",
    "2816 2893 2990 2988 2765 2656 2564 2137 1984 1636 1294 1067 940 937 969 961 956 863 333 454 570 604 641 687 895 1143 1368 1587 1776 1803 1780 1598 1410 1264 1232 1356",
    "1361 1284 1261 1256 1211 1328 1324 1309 1280 1225 1288 1405 1463 1515 1582 1633 1668 1631 1591 1571 1549 1519 1425 1288 1149 955 832 766 829 758 648 519 440 368 309 147",
    "-43 -189 -368 -501",
]
SUMMIT_LINES = [
    "Zinalrothorn; 93.375; 4221",
    "Dent Blanche; 102.875; 4357",
    "Matterhorn; 113.625; 4478",
    "Dent d'Hérens; 119.125; 4173",
    "Pigne d'Arolla; 133.375; 3779",
    "Mont Blanc de Cheilon; 141.875; 3870",
    "Le Pleureur; 151.375; 3704",
    "Mont Gelé; 169.375; 3518",
    "Grand Combin; 185.625; 4310",
    "Combin de Corbassière; 194.625; 3715",
    "Petit Combin; 200.375; 3662",
]
ridge_lines = {1: RIDGE_1, 2: RIDGE_2, 3: RIDGE_3, 4: RIDGE_4}
frames = []
for ridge_no, text_lines in ridge_lines.items():
    angles = np.array(" ".join(text_lines).split(), dtype=float) / 1000
    frames.append(
        pd.DataFrame({BEARING: FIRST_BEARING + STEP * np.arange(len(angles)), ANGLE: angles, RIDGE: ridge_no})
    )
summit_table = pd.DataFrame(
    [[part.strip() for part in line.split(";")] for line in SUMMIT_LINES], columns=[PEAK, BEARING, ELEVATION]
).astype({BEARING: float, ELEVATION: float})
summit_table[RIDGE] = len(ridge_lines)  # the summits stand on the skyline, the farthest ridge
df = pd.concat(frames, ignore_index=True).merge(summit_table, on=[BEARING, RIDGE], how="left")

# Plot
ridges = sorted(df[RIDGE].unique(), reverse=True)  # far to near: the nearest ridge is drawn last, on top
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_min = df[ANGLE].min()  # every layer is filled down to this lower edge
span = df[ANGLE].max() - y_min
summits = df[df[PEAK].notna()].copy()
summits["name_text"] = summits[PEAK].map(lambda n: textwrap.fill(n, 16))  # long names wrap onto two lines
summits["height_text"] = summits[ELEVATION].round().astype(int).astype(str) + " m"

# Stagger the labels into rows above the skyline: the lowest row where neither labels nor leaders collide
label_rows = [df[ANGLE].max() + span * (0.15 + 0.13 * k) for k in range(4)]
char_w = (x_max - x_min) * 0.0086  # width of one bold name character in bearing degrees
pad = (x_max - x_min) * 0.012
placed = []  # (low edge, high edge, row index, leader bearing)
lows, highs, rows = [], [], []
for name, bearing, height_text in zip(summits["name_text"], summits[BEARING], summits["height_text"], strict=True):
    width = (
        max(max(map(len, name.split("\n"))) * char_w * (1.35 if name == ANCHOR else 1.0), len(height_text) * char_w)
        + pad
    )
    candidates = []  # (row, low edge, high edge) from the lowest row and the least shift upward
    for row, _ in enumerate(label_rows):
        for shift in (0.0, -0.15, 0.15, -0.3, 0.3, -0.45, 0.45):
            low = min(max(bearing - width / 2 + shift * width, x_min + pad), x_max - pad - width)
            candidates.append((row, low, low + width))
    row, low, high = next(
        (
            (row, low, high)
            for row, low, high in candidates
            if low <= bearing <= high
            and all(not (low < p_high and high > p_low) for p_low, p_high, p_row, _ in placed if p_row == row)
            and all(not (low <= p_lead <= high) for _, _, p_row, p_lead in placed if p_row > row)
            and all(not (p_low <= bearing <= p_high) for p_low, p_high, p_row, _ in placed if p_row < row)
        ),
        candidates[-1],
    )
    placed.append((low, high, row, bearing))
    lows.append(low)
    highs.append(high)
    rows.append(row)
summits["label_x"] = (np.array(lows) + np.array(highs)) / 2
summits["height_y"] = [label_rows[r] for r in rows]  # each block stands on its row: height text, name above
summits["name_y"] = summits["height_y"] + span * 0.045
summits["leader_end"] = summits["height_y"] - span * 0.025
summits["leader_start"] = summits[ANGLE] + span * 0.012
y_max = max(label_rows[max(rows, default=0)] + span * 0.17, y_min + span * 1.0)

FLOOR = "floor"
df[FLOOR] = y_min
SKY_BANDS = 80  # the sky is drawn as nested bands from the top down, each filled to the lower edge
sky_tops = np.linspace(y_max, y_min, SKY_BANDS, endpoint=False)
anchor_df = summits[summits[PEAK] == ANCHOR]
other_df = summits[summits[PEAK] != ANCHOR]
compass_breaks = [b for b in COMPASS if x_min <= b <= x_max]
compass_labels = [f"{b:g}° {COMPASS[b]}" for b in compass_breaks]

TITLE = "Grand Combin and the Valais Alps from Mont Fort · area-mountain-panorama · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(TITLE)))
SKY_BAND = {top: mix(SKY_HORIZON, SKY_ZENITH, (top - y_min) / (y_max - y_min)) for top in sky_tops}
plot = ggplot()
for top in sky_tops:
    plot += geom_ribbon(
        data=df[df[RIDGE] == ridges[0]].assign(sky_top=top),
        mapping=aes(x=BEARING, ymin=FLOOR, ymax="sky_top"),
        fill=SKY_BAND[top],
        color=SKY_BAND[top],
        size=0.3,
        tooltips="none",
    )
for rank, ridge_no in enumerate(ridges):
    shade = mix(ROCK_FAR, ROCK_NEAR, rank / max(len(ridges) - 1, 1))
    plot += geom_ribbon(
        data=df[df[RIDGE] == ridge_no],
        mapping=aes(x=BEARING, ymin=FLOOR, ymax=ANGLE),
        fill=shade,
        color=shade,
        size=0.2,
        tooltips="none",
    )
plot = (
    plot
    + geom_segment(
        data=summits,
        mapping=aes(x=BEARING, y="leader_start", xend=BEARING, yend="leader_end"),
        color=INK_SOFT,
        size=0.35,
        tooltips="none",
    )
    + geom_point(
        data=summits,
        mapping=aes(x=BEARING, y="leader_start"),
        color=BRAND,
        size=0.1,
        alpha=0.0,
        tooltips=layer_tooltips().line(f"@{PEAK}").line("@height_text"),
    )
    + geom_text(
        data=other_df,
        mapping=aes(x="label_x", y="name_y", label="name_text"),
        size=5,
        color=INK,
        fontface="bold",
        vjust=0.0,
    )
    + geom_text(
        data=anchor_df,
        mapping=aes(x="label_x", y="name_y", label="name_text"),
        size=6.2,
        color=INK,
        fontface="bold",
        vjust=0.0,
    )
    + geom_text(
        data=summits, mapping=aes(x="label_x", y="height_y", label="height_text"), size=4.4, color=INK_SOFT, vjust=0.0
    )
    + geom_text(
        data=pd.DataFrame({BEARING: [x_min + (x_max - x_min) * 0.012], ANGLE: [y_min + span * 0.03], "note": [SOURCE]}),
        mapping=aes(x=BEARING, y=ANGLE, label="note"),
        size=4.2,
        color=PRINT_COLOR,
        hjust=0.0,
        vjust=0.0,
        tooltips="none",
    )
    + scale_x_continuous(
        name="Bearing (° clockwise from north)",
        breaks=compass_breaks,
        labels=compass_labels,
        limits=[x_min, x_max],
        expand=[0, 0],
    )
    + scale_y_continuous(limits=[y_min, y_max], expand=[0, 0])
    + labs(title=TITLE)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_ticks_x=element_line(color=INK_SOFT),
        axis_line_y=element_blank(),
        axis_ticks_y=element_blank(),
        axis_text_y=element_blank(),
        axis_title_y=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK),
        plot_margin=[40, 40, 20, 20],
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")

""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-31
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — marks the best-known summit

# Rock tones from the nearest ridge (1) to the farthest (4): the far layers fade toward the sky
ROCK = (
    ["#0F1F1B", "#2C4A43", "#5E817A", "#9BB8B5"] if THEME == "light" else ["#070D0B", "#1B2B27", "#34504A", "#5C7C77"]
)
SKY_COLORS = (
    ["#FDDCB0", "#E8A870", "#A8C8E0"]  # warm amber → golden → soft sky blue
    if THEME == "light"
    else ["#6B2040", "#2A1860", "#0A1428"]  # magenta-purple → indigo → near-black
)
LABEL_FONT = 9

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

# Constants
FOCAL_PEAK = "Säntis"  # the best-known summit of the view, set in bold type
FIRST_BEARING = 186.1  # bearing of the first value of every ridge line, in degrees
BEARING_STEP = 0.2  # degrees between two values
LABEL_LEVELS = 4  # staggered label rows available
LABEL_GAP = 0.8  # minimum free bearing between two labels on one row, in degrees
CHAR_HALF_WIDTH = 0.47  # half the width of one label character, in degrees of bearing
LABEL_STEP = 1.0  # height of one label row, in degrees of view angle
EDGE_MARGIN = 0.6  # free bearing between a label and the plot edge, in degrees
COMPASS = {202.5: "SSW", 225.0: "SW", 247.5: "WSW", 270.0: "W"}  # compass points along the bearing axis

BEARING = "bearing_deg"  # role: bearing_deg
VIEW_ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Säntis and the Alpstein seen from Hoher Kasten; ridge 1 is the nearest layer, ridge 4 the skyline.
# Each ridge line is a list of short text lines of viewing angles in thousandths of a degree.
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
RIDGE_1 = [
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4455 -4364 -4336 -4355 -4409",
    "-4272 -4097 -3925 -3786 -3655 -3527 -3390 -3231 -3082 -2936 -2785 -2667 -2556 -2495 -2440 -2383 -2287 -2142 -1918 -1707 -1521 -1326 -1125 -959 -779 -571 -429 -196 45 234",
    "438 655 774 970 1271 1523 1694 1865 1994 2021 2124 2053 1997 1811 1410 1347 1172 1135 675 513 397 293 216 172 147 130 148 88 -44 -73 -189 -237 -279 -375 -508 -646 -799",
    "-994 -1224 -1396 -1545 -1697 -1890 -1976 -2050 -2096 -2127 -2120 -2119 -2117 -2096 -2050 -1949 -1812 -1744 -1740 -1770 -1861 -2058 -2378 -2722 -2879 -2799 -2730 -2729",
    "-2776 -2827 -2888 -2956 -2826 -2638 -2393 -2227 -2025 -1858 -1714 -1576 -1449 -1332 -1202 -1071 -760 -534 -411 -245 -70 68 114 -154 -585 -780 -999 -1325 -1809 -1903 -1996",
    "-2067 -2102 -2140 -2167 -2177 -2170 -2172 -2158 -2009 -1833 -1688 -1600 -1514 -1426 -1330 -1110 -869 -297 -113 -102 0 100 253 420 533 656 768 901 1066 1243 1387 1533 1676",
    "1798 1847 1887 1928 1922 1800 1575 1412 1305 1233 1147 845 423 227 21 -329 -593 -702 -863 -1031 -1021 -932 -858 -778 -656 -502 -438 -451 -470 -445 -457 -557 -619 -670",
    "-676 -695 -667 -662 -758 -795 -768 -759 -791 -764 -772 -860 -836 -832 -826 -799 -782 -829 -963 -1033 -1007 -980 -963 -947 -940 -936 -929 -926 -925 -917 -908 -904 -904",
    "-889 -962 -997 -1182 -1225 -1266 -1380 -1524 -1584 -1854 -1900 -1951 -1984 -2035 -2152 -2299 -2459 -2595 -2676 -2616 -2513 -2405 -2299 -2155 -2047 -1908 -1607 -1151 -1027",
    "-1029 -1060 -1069 -1077 -1124 -1192 -1295 -1392 -1497 -1603 -1658 -1635 -1595 -1536 -1543 -1572 -1627 -1706 -1758 -1798 -1834 -1870 -1909 -1950 -2010 -2098 -2181 -2265",
    "-2351 -2440 -2532 -2614 -2698 -2781 -2856 -2924 -2989 -3060 -3137 -3212 -3287 -3363 -3438 -3557 -3678 -3788 -3880 -3976 -4078 -4189 -4308 -4364 -4435 -4524 -4550 -4550",
]
RIDGE_2 = [
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550 -4550",
    "-4550 -4550 -4550 -4519 -4425 -4353 -4322 -4306 -4295 -4268 -4190 -4124 -4096 -4109 -4184 -4249 -4248 -4218 -4178 -4177 -4180 -4176 -4164 -4110 -4084 -4094 -4075 -4068",
    "-4074 -4094 -4119 -4154 -4120 -4105 -4055 -4017 -4024 -4060 -4091 -4093 -4103 -4110 -4036 -3960 -3941 -3926 -3911 -3899 -3887 -3875 -3858 -3825 -3794 -3761 -3736 -3705",
    "-3674 -3652 -3596 -3553 -3518 -3472 -3390 -3231 -3082 -2936 -2785 -2667 -2556 -2495 -2440 -2383 -2287 -2142 -1918 -1707 -1521 -1326 -1125 -959 -779 -571 -429 -196 45 234",
    "438 655 774 970 1271 1523 1694 1865 1994 2021 2124 2053 1997 1811 1410 1347 1172 1135 675 513 397 293 750 1340 1659 1817 1791 1780 1931 1875 1727 1869 2008 2153 2291 2334",
    "2259 2113 2024 2025 2125 2232 2335 2417 2475 2527 2549 2601 2612 2601 2588 2584 2561 2521 2467 2394 2281 2196 2144 2089 2028 2008 1954 1848 1744 1780 1844 1845 1807 1739",
    "1676 1594 1546 2111 2279 2322 2437 2552 2640 2674 2764 2770 2795 2817 2751 2740 2728 2717 2732 2807 2857 2915 3198 3488 3631 3639 3463 3303 3356 3413 3461 3394 3304 3270",
    "3026 2731 2593 2411 2107 1889 1837 1885 1898 1970 1943 1872 1806 1788 1862 1991 2147 2289 2471 2623 2631 2673 2682 2691 2730 2788 2872 2824 2837 2890 2920 2930 2963 3016",
    "3051 3116 3217 3209 3160 3271 3423 3491 3457 3247 3073 3014 3039 3048 3142 3184 3177 3029 3016 2725 2665 2676 2674 2676 2632 2619 2566 2564 2645 2635 2685 2696 2555 2495",
    "2435 2372 2414 2222 2057 2086 2001 1997 2079 2216 2316 2272 1876 1639 1271 814 989 1328 1478 1490 1602 1596 1527 1464 1104 960 801 555 345 421 488 533 547 607 677 745 833",
    "992 1011 902 805 775 730 638 554 477 283 252 250 235 163 -55 -210 -221 -235 -288 -371 -475 -554 -632 -668 -715 -736 -779 -783 -846 -949 -1072 -1163 -1261 -1300 -1240",
    "-1185 -1167 -1161 -1144 -1135 -1111 -1099 -1101 -1095 -1044 -976 -941 -932 -937 -948 -965 -931 -860 -788 -704 -679 -732 -765 -816 -846 -886 -967 -1039 -1102 -1116 -1161",
    "-1200 -1259 -1373 -1441 -1526 -1610",
]
RIDGE_3 = [
    "-876 -737 -662 -572 -500 -389 -193 -47 -23 -56 -205 -94 -21 7 89 118 190 268 441 535 667 688 711 862 1005 1094 1214 1321 1344 1317 1286 1282 1218 1264 1139 1114 1115 1185",
    "1327 1486 1494 1463 1359 1272 1193 1284 1269 1101 866 1039 1140 1207 1270 1245 1127 887 898 874 809 1067 1229 1257 1337 1374 1440 1440 1438 1478 1663 1758 1747 1636 1656",
    "1698 1603 1459 1535 1534 1401 1402 1448 1422 1471 1539 1616 1536 1466 1451 1574 1540 1307 1158 1335 1470 1582 1621 1676 1743 1754 1707 1654 1508 1170 1090 1118 881 945",
    "1173 1316 1341 1192 1065 950 952 875 650 465 345 305 213 106 104 192 300 409 497 508 449 535 577 606 628 596 505 452 390 402 276 188 150 96 87 51 103 255 435 450 507 549",
    "525 581 891 997 951 987 1037 1089 1136 1145 1135 1109 1074 1074 1089 1103 1112 1115 1161 1208 1226 1239 1246 1262 1286 1317 1523 1694 1865 1994 2021 2124 2053 1997 1811",
    "1410 1347 1172 1135 1155 1125 1080 1015 922 1340 1659 1817 1791 1780 1931 1875 1727 1869 2008 2153 2291 2334 2259 2113 2024 2025 2125 2232 2335 2417 2475 2527 2549 2601",
    "2612 2601 2588 2584 2561 2521 2467 2394 2281 2196 2144 2089 2028 2008 1954 1848 1744 1780 1844 1845 1807 1739 1676 1594 1546 2111 2279 2322 2437 2552 2640 2674 2764 2770",
    "2795 2817 2751 2740 2728 2717 2732 2807 2857 2915 3198 3488 3631 3639 3463 3303 3356 3413 3461 3394 3304 3270 3026 2731 2593 2411 2107 1889 1837 1885 1898 1970 1943 1872",
    "1806 1788 1862 1991 2147 2289 2471 2623 2631 2673 2682 2691 2730 2788 2872 2824 2837 2890 2920 2930 2963 3016 3051 3116 3217 3209 3160 3271 3423 3491 3457 3247 3073 3014",
    "3039 3048 3142 3184 3177 3029 3016 2725 2665 2676 2674 2676 2632 2619 2566 2564 2645 2635 2685 2696 2555 2495 2435 2372 2414 2222 2057 2086 2001 1997 2079 2216 2316 2272",
    "1876 1639 1271 814 989 1328 1478 1490 1602 1596 1527 1464 1104 960 801 555 345 421 488 533 547 607 677 745 833 992 1011 902 805 775 730 638 554 477 283 252 250 235 163",
    "-55 -210 -221 -235 -288 -371 -475 -554 -632 -668 -715 -736 -779 -783 -846 -949 -1072 -1163 -1160 -1150 -1151 -1183 -1167 -1161 -1096 -1015 -956 -925 -1007 -1057 -1006",
    "-976 -941 -932 -937 -948 -965 -931 -860 -788 -704 -679 -732 -765 -816 -846 -886 -967 -1039 -1102 -1116 -1161 -1200 -1259 -1373 -1441 -1526 -1610",
]
RIDGE_4 = [
    "990 1083 1121 1115 1099 1150 1263 1336 1391 1385 1294 1231 1260 1248 1255 1275 1331 1361 1340 1434 1432 1476 1390 1424 1522 1534 1499 1420 1438 1439 1470 1529 1685 1693",
    "1638 1629 1601 1504 1516 1549 1497 1483 1477 1429 1402 1418 1517 1516 1403 1362 1292 1229 1270 1245 1152 1119 1069 995 989 1067 1229 1257 1337 1374 1440 1440 1438 1478",
    "1663 1758 1747 1636 1656 1698 1603 1459 1535 1534 1401 1402 1448 1422 1474 1539 1616 1536 1466 1451 1574 1540 1307 1158 1335 1470 1582 1621 1676 1743 1754 1707 1654 1508",
    "1170 1090 1118 1068 1151 1173 1316 1341 1192 1102 1031 952 875 776 712 662 635 637 658 697 719 702 699 775 812 869 1001 994 910 945 984 993 966 986 1056 1104 1186 1175",
    "1068 1087 1081 1065 1036 1092 1099 1104 1132 1063 868 923 1000 1034 1025 1037 1089 1136 1212 1246 1234 1260 1158 1089 1103 1112 1115 1161 1208 1226 1239 1246 1262 1286",
    "1317 1523 1694 1865 1994 2021 2124 2053 1997 1811 1410 1347 1172 1135 1155 1125 1080 1015 922 1340 1659 1817 1791 1780 1931 1875 1727 1869 2008 2153 2291 2334 2259 2113",
    "2024 2025 2125 2232 2335 2417 2475 2527 2549 2601 2612 2601 2588 2584 2561 2521 2467 2394 2281 2196 2144 2089 2028 2008 1954 1848 1744 1780 1844 1845 1807 1739 1676 1594",
    "1546 2111 2279 2322 2437 2552 2640 2674 2764 2770 2795 2817 2751 2740 2728 2717 2732 2807 2857 2915 3198 3488 3631 3639 3463 3303 3356 3413 3461 3394 3304 3270 3026 2731",
    "2593 2411 2107 1889 1837 1885 1898 1970 1943 1872 1806 1788 1862 1991 2147 2289 2471 2623 2631 2673 2682 2691 2730 2788 2872 2824 2837 2890 2920 2930 2963 3016 3051 3116",
    "3217 3209 3160 3271 3423 3491 3457 3247 3073 3014 3039 3048 3142 3184 3177 3029 3016 2725 2665 2676 2674 2676 2632 2619 2566 2564 2645 2635 2685 2696 2555 2495 2435 2372",
    "2414 2222 2057 2086 2001 1997 2079 2216 2316 2272 1876 1639 1271 814 989 1328 1478 1490 1602 1596 1527 1464 1104 960 801 555 345 421 488 533 547 607 677 745 833 992 1011",
    "902 805 775 730 638 554 477 283 252 250 235 163 -55 -210 -221 -235 -288 -371 -475 -554 -632 -668 -715 -736 -779 -783 -846 -949 -972 -969 -983 -969 -969 -969 -980 -994",
    "-985 -942 -901 -886 -912 -965 -935 -894 -866 -892 -905 -946 -965 -931 -860 -788 -704 -679 -732 -765 -816 -846 -886 -942 -973 -954 -967 -1016 -1021 -934 -916 -907 -934",
    "-1010",
]
RIDGE_LINES = {1: RIDGE_1, 2: RIDGE_2, 3: RIDGE_3, 4: RIDGE_4}
SUMMITS = pd.DataFrame(
    [
        ("Pizol", 190.3, 2843),
        ("Alvier", 193.9, 2342),
        ("Gross Fulfirst", 199.9, 2383),
        ("Gamsberg", 205.7, 2385),
        ("Hüser", 222.1, 1953),
        ("Mutschen", 227.1, 2122),
        ("Altmann", 239.1, 2435),
        ("Säntis", 249.1, 2502),
        ("Öhrlikopf", 256.5, 2193),
        ("Schäfler", 262.1, 1925),
        ("Kronberg", 272.9, 1663),
    ],
    columns=[PEAK, BEARING, ELEVATION],
)
frames = []
for ridge_no, text_lines in RIDGE_LINES.items():
    angles = np.array(" ".join(text_lines).split(), dtype=float) / 1000.0
    frames.append(
        pd.DataFrame(
            {
                BEARING: np.round(FIRST_BEARING + BEARING_STEP * np.arange(len(angles)), 1),
                VIEW_ANGLE: angles,
                RIDGE: ridge_no,
            }
        )
    )
df = pd.concat(frames, ignore_index=True)
farthest = df[RIDGE] == df[RIDGE].max()
# Each summit sits on the skyline sample nearest its bearing; peak and height stand on the farthest ridge only
sky_pos = [(df[BEARING] - bearing).abs().where(farthest).idxmin() for bearing in SUMMITS[BEARING]]
df[PEAK] = None
df[ELEVATION] = np.nan
df.loc[sky_pos, PEAK] = SUMMITS[PEAK].to_numpy()
df.loc[sky_pos, ELEVATION] = SUMMITS[ELEVATION].to_numpy()

# Plot
peaks = df[df[PEAK].notna()].sort_values(BEARING).reset_index(drop=True)
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_floor = df[VIEW_ANGLE].min()
sky_top = df[VIEW_ANGLE].max()
label_base_y = sky_top + 0.45

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Label rows: a peak is centred on its leader on the lowest row that fits, else left- or right-aligned
# to the leader, where its label clears every placed label and the plot edge and no leader runs through a label
peak_bearings = peaks[BEARING].to_numpy()
half_widths = peaks[PEAK].str.len().to_numpy() * CHAR_HALF_WIDTH + 0.2
ALIGN_SPANS = {"center": (-1.0, 1.0), "left": (0.0, 2.0), "right": (-2.0, 0.0)}  # label extent in half-widths
options = [(lvl, align) for lvl in range(LABEL_LEVELS) for align in ALIGN_SPANS]
choice = np.full(len(peaks), -1)  # index into options for each peak, searched with backtracking
spans = np.zeros((len(peaks), 2))
i = 0
while 0 <= i < len(peaks):
    choice[i] += 1
    if choice[i] >= len(options):  # no option fits here: step back to the previous peak
        choice[i] = -1
        i -= 1
        continue
    lvl, align = options[choice[i]]
    lo = peak_bearings[i] + ALIGN_SPANS[align][0] * half_widths[i]
    hi = peak_bearings[i] + ALIGN_SPANS[align][1] * half_widths[i]
    clear = lo > x_min + EDGE_MARGIN and hi < x_max - EDGE_MARGIN
    for j in range(i):
        lvl_j = options[choice[j]][0]
        if lvl_j == lvl:
            clear = clear and (hi + LABEL_GAP < spans[j, 0] or lo - LABEL_GAP > spans[j, 1])
        elif lvl_j < lvl:
            clear = clear and not (spans[j, 0] <= peak_bearings[i] <= spans[j, 1])  # leader i through label j
        else:
            clear = clear and not (lo <= peak_bearings[j] <= hi)  # leader j through label i
    if clear:
        spans[i] = lo, hi
        i += 1
chosen = [options[k] for k in choice]
label_levels = np.array([lvl for lvl, _ in chosen])
label_align = [align for _, align in chosen]
y_top = max(7.1, label_base_y + label_levels.max(initial=0) * LABEL_STEP + 0.95)

# Sky gradient behind all layers
sky_cmap = LinearSegmentedColormap.from_list("sky_dusk", SKY_COLORS)
ax.imshow(
    np.linspace(0, 1, 256).reshape(-1, 1),
    aspect="auto",
    cmap=sky_cmap,
    origin="lower",
    extent=[x_min, x_max, y_floor, y_top],
    zorder=0,
    alpha=0.9 if THEME == "light" else 0.6,
)

# Ridge layers from far to near, each filled down to the lower edge
ridge_nos = sorted(df[RIDGE].dropna().unique(), reverse=True)
rock_cmap = LinearSegmentedColormap.from_list("rock", ROCK)  # nearest ridge first, any number of layers
for rank, ridge_no in enumerate(ridge_nos):
    layer = df[df[RIDGE] == ridge_no]
    tone = rock_cmap(1 - rank / max(len(ridge_nos) - 1, 1))
    ax.fill_between(layer[BEARING], layer[VIEW_ANGLE], y_floor, color=tone, linewidth=0, zorder=2 + rank)
    sns.lineplot(data=layer, x=BEARING, y=VIEW_ANGLE, color=tone, linewidth=0.8, ax=ax, legend=False, zorder=2 + rank)

# Peak labels (name on top, height below) with thin leader lines from the summit
skyline_z = 2 + len(ridge_nos)
for i, row in peaks.iterrows():
    is_focal = row[PEAK] == FOCAL_PEAK
    label_y = label_base_y + label_levels[i] * LABEL_STEP
    elev_y = label_y - 0.42
    ax.plot(
        [row[BEARING], row[BEARING]],
        [row[VIEW_ANGLE] + 0.08, elev_y - 0.06],
        color=INK_SOFT,
        linewidth=0.8,
        alpha=0.7,
        zorder=skyline_z,
    )
    ax.text(
        row[BEARING],
        label_y,
        row[PEAK],
        fontsize=LABEL_FONT + 1 if is_focal else LABEL_FONT,
        fontweight="bold" if is_focal else "regular",
        color=INK,
        ha=label_align[i],
        va="bottom",
        zorder=skyline_z + 1,
    )
    ax.text(
        row[BEARING],
        elev_y,
        f"{int(row[ELEVATION])} m",
        fontsize=LABEL_FONT,
        color=INK_MUTED,
        ha=label_align[i],
        va="bottom",
        zorder=skyline_z + 1,
    )

# Source credit in the lower right corner, on the nearest rock
ax.text(
    0.99,
    0.02,
    "Heights: © swisstopo",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=8,
    color="#F0EFE8",
    zorder=skyline_z + 1,
)

# Axes: the vertical position is a viewing angle, so no vertical axis and no grid
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_floor, y_top)
ax.set_yticks([])
ax.set_ylabel("")
ax.set_xlabel("Bearing, clockwise from north", fontsize=10, color=INK)
tick_bearings = [b for b in COMPASS if x_min < b < x_max]
ax.set_xticks(tick_bearings)
ax.set_xticklabels([f"{COMPASS[b]} {b:g}°" for b in tick_bearings])
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=3)
title = "Säntis and the Alpstein from Hoher Kasten · area-mountain-panorama · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK, pad=10)
sns.despine(ax=ax, left=True, top=True, right=True)
ax.spines["bottom"].set_color(INK_SOFT)

fig.subplots_adjust(left=0.03, right=0.97, top=0.91, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)

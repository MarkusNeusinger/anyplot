""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_raster,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Imprint palette / theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Sky gradient behind the rock, and the rock tones: the nearest ridge is the darkest, the farthest fades toward the sky
SKY_TOP = "#B7CADB" if THEME == "light" else "#0F141E"
SKY_HORIZON = "#F4EADB" if THEME == "light" else "#4C5568"
ROCK_NEAR = "#1D2430" if THEME == "light" else "#0A0D12"
ROCK_FAR = "#8CA0BA" if THEME == "light" else "#5E6F8E"
ROCK_TEXT = "#F0EFE8"  # small print on the nearest rock, light in both themes

# Constants
SOURCE = "Heights: © swisstopo"
ANCHOR = "Pizzo Badile"  # the best-known summit, set in bold
START_BEARING, BEARING_STEP = 97.05, 0.1  # bearing of the first value of every ridge line, and the step
SKYLINE_SHARE = 0.71  # the skyline reaches this share of the plot height
LABEL_PT = 9  # summit label size in points
PANEL_IN = (7.5, 3.4)  # approximate panel size in inches, to estimate where a label ends
LABEL_GAP = 0.25  # clear space between stacked labels, in degrees of view angle

# Columns: set these to your table's column names
BEARING = "bearing_deg"  # role: bearing_deg
VIEW_ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per bearing and ridge; PEAK and ELEVATION stand on the farthest ridge (the skyline) only.
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
RIDGE_LINES = {
    1: [
        "1020 1007 995 983 973 963 953 944 936 924 914 904 893 881 869 858 846 834 823 811 800 788 777 765 754 742 731 719 708 697 685 674 663 652 642 634 627 620 613 610 610 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610",
        "610 610 610 610 610 610 610 611 622 633 644 655 664 667 668 668 668 667 664 661 657 655 654 657 661 665 669 674 681 688 695 702 709 716 725 737 749 760 790 824 856 888",
        "919 939 959 979 1000 1022 1029 1037 1044 1051 1058 1063 1068 1073 1077 1081 1082 1083 1083 1083 1082 1084 1089 1095 1101 1107 1114 1121 1128 1136 1144 1151 1155 1160 1165",
        "1170 1174 1176 1178 1180 1183 1185 1187 1190 1191 1193 1194 1196 1198 1200 1202 1201 1199 1199 1197 1196 1196 1196 1196 1195 1198 1197 1195 1195 1194 1191 1189 1186 1185",
        "1183 1182 1180 1179 1174 1168 1161 1153 1144 1134 1122 1115 1115 1114 1113 1114 1115 1112 1108 1105 1099 1094 1089 1084 1077 1069 1061 1052 1044 1034 1022 1011 1001 992",
        "980 969 957 945 933 920 908 897 886 875 862 851 840 828 815 801 788 774 759 744 730 715 701 686 671 657 645 634 622 610 610 610 610 610 610 610 610 610 610 610 610 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 617 628 637 649 659 670 682 689 697 706 719 728 735 743 752 762 773 783 791 798 803 809 815 822 827 834 841 848",
        "855 862 867 871 877 883 888 891 895 899 903 907 911 913 916 919 922 924 928 931 934 937 941 944 947 950 953 956 960 964 969 973 978 982 986 991 996 1001 1006 1012 1017",
        "1022 1027 1035 1046 1056 1065 1073 1081 1089 1097 1105 1113 1122 1131 1141 1150 1159 1166 1173 1179 1186 1192 1199 1206 1214 1222 1227 1231 1235 1240 1246 1252 1257 1262",
        "1266 1270 1274 1277 1281 1285 1289 1293 1296 1300 1304 1309 1313 1317 1321 1325 1330 1334 1339 1343 1348 1353 1358 1362 1367 1372 1378 1383 1389 1395 1401 1407 1412 1418",
        "1423 1429 1436",
    ],
    2: [
        "1020 1007 995 983 973 963 953 944 936 924 914 904 893 881 869 858 846 834 823 811 800 788 777 765 754 742 731 719 708 697 685 674 663 652 642 634 627 634 654 672 687 703",
        "715 723 732 742 752 760 769 779 792 804 814 823 834 849 865 881 890 900 911 919 927 936 944 947 948 948 953 958 965 972 977 980 983 985 995 1004 1012 1030 1038 1045 1052",
        "1061 1072 1079 1085 1089 1098 1106 1115 1128 1141 1154 1168 1182 1197 1209 1221 1233 1238 1245 1251 1256 1264 1275 1278 1280 1281 1282 1279 1274 1269 1262 1255 1247 1241",
        "1237 1230 1218 1206 1202 1196 1187 1181 1180 1174 1171 1170 1162 1160 1162 1171 1180 1187 1193 1199 1202 1203 1205 1207 1209 1213 1216 1216 1216 1217 1218 1217 1206 1200",
        "1196 1193 1193 1194 1195 1193 1189 1188 1185 1183 1180 1176 1178 1178 1180 1183 1185 1187 1190 1191 1193 1194 1196 1198 1200 1202 1201 1199 1199 1197 1196 1196 1196 1196",
        "1195 1198 1197 1195 1195 1194 1191 1189 1186 1185 1183 1182 1180 1179 1174 1168 1161 1153 1144 1134 1122 1115 1115 1114 1113 1114 1115 1112 1108 1105 1099 1094 1089 1084",
        "1077 1069 1061 1052 1044 1034 1022 1011 1001 992 980 969 957 945 933 920 908 897 886 875 862 851 840 828 815 801 788 774 759 744 730 715 701 686 671 657 645 634 622 610",
        "610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 610 636 655 666 678 703 711 725 740 751 758 766 774 783 792 801 812 822 833 842 854 866 878 896 918 938",
        "955 970 985 1003 1017 1036 1053 1067 1083 1100 1116 1127 1135 1142 1149 1152 1153 1158 1164 1172 1176 1183 1191 1198 1198 1197 1201 1207 1214 1213 1211 1208 1210 1212",
        "1217 1230 1235 1230 1221 1217 1216 1215 1213 1216 1218 1218 1213 1206 1201 1198 1197 1196 1193 1189 1184 1183 1183 1182 1182 1182 1183 1185 1186 1188 1190 1192 1194 1196",
        "1198 1200 1201 1202 1203 1204 1206 1207 1209 1211 1212 1213 1215 1217 1218 1218 1219 1219 1219 1219 1219 1218 1217 1218 1218 1218 1218 1217 1213 1206 1197 1184 1172 1163",
        "1155 1153 1157 1163 1169 1176 1180 1184 1198 1216 1225 1234 1247 1258 1268 1278 1288 1297 1305 1314 1323 1329 1337 1344 1349 1353 1360 1368 1375 1382 1391 1399 1408 1417",
        "1427 1435 1444 1453 1460 1464 1465 1469 1474 1478 1481 1481 1486 1499 1499 1515 1526 1539 1553 1559 1558 1559 1563 1569 1571 1571 1570 1569 1572 1579 1590 1593 1594 1600",
        "1600 1596 1599 1607 1608 1610 1611 1613 1614 1614 1617 1622 1628 1627 1632 1636 1641 1646 1654 1658 1656 1655 1660 1667 1667 1668 1668 1670 1674 1679 1685 1693 1696 1694",
        "1693 1695 1697 1704 1710 1707 1704 1704 1711 1714 1726 1730 1737 1747 1753 1752 1751 1755 1763 1766 1769 1768 1771 1771 1769 1770 1770 1776 1784 1783 1775 1774 1772 1769",
        "1775 1797 1813 1813 1802 1799 1807 1812 1815 1815 1817 1821",
    ],
    3: [
        "1067 1067 1066 1062 1052 1044 1042 1047 1054 1053 1045 1036 1023 1029 1052 1070 1085 1088 1084 1079 1073 1075 1088 1095 1097 1098 1097 1100 1117 1137 1154 1173 1186 1200",
        "1193 1167 1149 1153 1165 1178 1181 1181 1181 1176 1171 1170 1168 1166 1164 1159 1169 1181 1196 1213 1229 1246 1250 1251 1255 1260 1264 1270 1278 1285 1293 1301 1308 1317",
        "1327 1338 1349 1364 1378 1379 1378 1382 1384 1385 1384 1379 1380 1370 1363 1357 1351 1347 1344 1349 1358 1363 1367 1371 1376 1381 1385 1388 1392 1394 1395 1397 1403 1407",
        "1407 1404 1399 1392 1385 1382 1380 1374 1370 1363 1353 1343 1334 1328 1323 1319 1315 1310 1302 1294 1286 1276 1271 1267 1262 1254 1245 1237 1228 1218 1207 1196 1193 1193",
        "1199 1202 1203 1205 1207 1209 1213 1216 1216 1216 1217 1218 1217 1206 1200 1196 1193 1193 1194 1195 1193 1189 1188 1185 1183 1180 1176 1178 1178 1180 1183 1185 1187 1190",
        "1191 1193 1194 1196 1198 1200 1202 1201 1199 1199 1197 1196 1196 1196 1196 1195 1198 1197 1195 1195 1194 1191 1189 1186 1185 1183 1182 1180 1179 1174 1168 1161 1153 1144",
        "1134 1122 1115 1115 1114 1113 1114 1115 1112 1108 1105 1099 1094 1089 1084 1077 1069 1061 1052 1044 1034 1030 1030 1031 1031 1033 1037 1038 1039 1041 1043 1043 1041 1039",
        "1036 1033 1030 1028 1027 1026 1025 1024 1023 1023 1022 1022 1021 1019 1016 1014 1007 999 990 989 987 986 986 985 984 983 982 981 982 983 985 986 987 987 987 987 986 985",
        "985 990 995 1000 1003 1006 1007 1007 1004 1002 1002 1003 1001 1001 1001 1001 1000 999 996 995 995 994 995 996 997 998 999 1000 1003 1017 1036 1053 1067 1083 1100 1116",
        "1127 1135 1142 1149 1152 1153 1158 1164 1172 1176 1183 1191 1198 1198 1197 1201 1207 1214 1213 1211 1208 1210 1212 1217 1230 1235 1230 1221 1217 1216 1215 1213 1216 1218",
        "1218 1218 1226 1232 1229 1227 1232 1231 1229 1244 1253 1265 1273 1278 1294 1302 1321 1352 1378 1407 1441 1457 1474 1474 1484 1495 1505 1518 1532 1544 1554 1566 1579 1592",
        "1604 1613 1625 1634 1643 1651 1658 1668 1680 1696 1710 1724 1738 1742 1746 1749 1749 1747 1745 1741 1739 1734 1731 1726 1720 1716 1710 1705 1700 1697 1693 1685 1683 1686",
        "1683 1680 1680 1680 1680 1673 1664 1659 1654 1650 1647 1641 1634 1628 1614 1606 1603 1595 1590 1589 1593 1597 1594 1596 1601 1609 1619 1629 1644 1669 1683 1691 1691 1723",
        "1749 1777 1789 1792 1792 1798 1799 1799 1805 1805 1805 1809 1816 1831 1846 1859 1871 1874 1883 1892 1902 1902 1895 1891 1888 1887 1872 1857 1848 1832 1814 1800 1782 1763",
        "1752 1750 1751 1749 1747 1747 1748 1748 1752 1761 1768 1785 1803 1808 1801 1792 1787 1780 1775 1766 1757 1754 1748 1738 1733 1728 1721 1717 1719 1723 1721 1718 1725 1731",
        "1731 1737 1747 1753 1752 1751 1755 1763 1766 1769 1768 1771 1771 1769 1770 1788 1808 1815 1818 1815 1807 1799 1791 1785 1797 1813 1813 1802 1799 1807 1812 1815 1815 1817",
        "1821",
    ],
    4: [
        "1165 1175 1185 1190 1195 1197 1198 1200 1201 1200 1198 1198 1199 1198 1201 1201 1200 1200 1199 1198 1197 1196 1205 1216 1226 1231 1235 1236 1215 1197 1208 1223 1236 1249",
        "1262 1273 1283 1291 1289 1284 1282 1285 1286 1288 1289 1291 1293 1297 1299 1302 1306 1310 1314 1319 1328 1340 1347 1357 1368 1370 1370 1368 1358 1365 1367 1376 1384 1387",
        "1395 1399 1404 1411 1410 1421 1431 1443 1451 1457 1461 1458 1448 1439 1429 1421 1419 1422 1424 1429 1436 1440 1445 1447 1444 1440 1433 1426 1418 1411 1406 1402 1403 1407",
        "1407 1404 1399 1403 1404 1402 1399 1398 1398 1399 1399 1398 1393 1391 1387 1382 1380 1374 1372 1365 1362 1359 1339 1336 1336 1333 1329 1327 1327 1330 1335 1340 1345 1348",
        "1348 1348 1340 1334 1335 1335 1336 1330 1328 1327 1322 1321 1321 1320 1319 1320 1323 1325 1324 1325 1329 1336 1338 1340 1345 1351 1351 1346 1341 1339 1336 1335 1331 1331",
        "1331 1328 1325 1324 1323 1317 1313 1309 1300 1291 1290 1299 1309 1309 1305 1299 1297 1296 1292 1296 1297 1293 1290 1294 1293 1286 1291 1294 1301 1308 1316 1318 1320 1324",
        "1326 1324 1328 1335 1340 1343 1344 1344 1342 1337 1335 1341 1349 1359 1370 1379 1390 1403 1417 1431 1434 1442 1451 1448 1435 1432 1429 1421 1423 1425 1432 1447 1454 1456",
        "1460 1467 1471 1480 1485 1467 1447 1435 1423 1408 1398 1394 1385 1382 1393 1407 1420 1437 1451 1453 1444 1442 1421 1418 1424 1418 1407 1408 1398 1392 1386 1379 1382 1373",
        "1387 1390 1395 1401 1408 1419 1425 1431 1436 1438 1439 1451 1454 1459 1464 1467 1471 1474 1472 1466 1449 1443 1440 1439 1436 1434 1432 1426 1421 1417 1413 1416 1412 1406",
        "1406 1407 1408 1401 1394 1392 1385 1380 1373 1367 1366 1365 1362 1361 1357 1358 1360 1357 1359 1359 1358 1360 1360 1359 1357 1357 1359 1358 1357 1357 1359 1360 1361 1362",
        "1363 1364 1364 1365 1380 1401 1420 1435 1446 1462 1477 1485 1498 1509 1522 1531 1537 1549 1544 1539 1531 1538 1538 1540 1528 1521 1513 1517 1527 1531 1540 1545 1558 1566",
        "1576 1592 1613 1637 1652 1664 1665 1669 1670 1677 1675 1677 1681 1690 1699 1710 1731 1743 1758 1762 1758 1756 1752 1747 1745 1741 1739 1734 1731 1726 1720 1716 1710 1705",
        "1700 1697 1693 1685 1683 1686 1683 1680 1680 1680 1680 1673 1664 1659 1654 1650 1647 1641 1634 1628 1614 1606 1603 1595 1590 1589 1593 1597 1594 1596 1601 1609 1619 1629",
        "1644 1669 1683 1691 1691 1723 1749 1777 1789 1792 1792 1798 1799 1799 1805 1805 1805 1809 1816 1831 1846 1859 1871 1874 1883 1892 1902 1902 1895 1891 1888 1887 1872 1857",
        "1848 1832 1814 1800 1782 1763 1752 1750 1751 1749 1747 1747 1748 1748 1752 1761 1768 1785 1803 1808 1801 1792 1787 1780 1775 1766 1757 1754 1748 1738 1733 1728 1721 1717",
        "1719 1723 1721 1718 1725 1731 1731 1737 1747 1753 1752 1751 1755 1763 1766 1769 1768 1771 1771 1769 1770 1788 1808 1815 1818 1815 1807 1799 1791 1785 1797 1813 1813 1802",
        "1799 1807 1812 1815 1815 1817 1821",
    ],
}
SUMMITS = [
    ("Al Gall", 101.65, 2774),
    ("Piz Frachicc", 103.85, 2905),
    ("Piz Eravedar", 110.65, 2933),
    ("Ago di Sciora", 122.75, 3204),
    ("Sciora Dadent", 125.95, 3274),
    ("Pizzo Cengalo", 136.35, 3369),
    ("Pizzo Badile", 143.85, 3309),
    ("Punta Sant'Anna", 146.55, 3170),
]
frames = []
for ridge_no, text_lines in RIDGE_LINES.items():
    angles = np.array(" ".join(text_lines).split(), dtype=float) / 100  # hundredths of a degree
    frame = pd.DataFrame(
        {
            BEARING: np.round(START_BEARING + BEARING_STEP * np.arange(len(angles)), 2),
            VIEW_ANGLE: angles,
            RIDGE: ridge_no,
        }
    )
    frame[PEAK] = ""
    frame[ELEVATION] = np.nan
    if ridge_no == max(RIDGE_LINES):  # the skyline carries the summits
        for name, bearing, height in SUMMITS:
            on_summit = np.isclose(frame[BEARING], bearing)
            frame.loc[on_summit, PEAK] = name
            frame.loc[on_summit, ELEVATION] = height
    frames.append(frame)
df = pd.concat(frames, ignore_index=True)

# Plot
ridges = sorted(df[RIDGE].unique())  # nearest first
x_lo, x_hi = df[BEARING].min(), df[BEARING].max()
y_lo = df[VIEW_ANGLE].min()
y_hi = y_lo + (df.loc[df[RIDGE] == ridges[-1], VIEW_ANGLE].max() - y_lo) / SKYLINE_SHARE
df["y_floor"] = y_lo

# Rock tones, interpolated from the nearest to the farthest ridge
rock = LinearSegmentedColormap.from_list("rock", [ROCK_NEAR, ROCK_FAR])
rock_tone = {r: to_hex(rock(i / max(len(ridges) - 1, 1))) for i, r in enumerate(ridges)}

# Sky: a vertical gradient drawn as an opaque raster behind all layers
sky_cmap = LinearSegmentedColormap.from_list("sky", [SKY_HORIZON, SKY_TOP])
sky_y = np.linspace(y_lo, y_hi, 240)
half = (x_hi - x_lo) / 2
sky = pd.DataFrame(
    {
        "sx": np.repeat([x_lo + half / 2, x_lo + 1.5 * half], len(sky_y)),
        "sy": np.tile(sky_y, 2),
        "sky_fill": [to_hex(sky_cmap((v - y_lo) / (y_hi - y_lo))) for v in np.tile(sky_y, 2)],
    }
)

# Summit labels: each sits above the skyline under its own bearing and stacks above any label it would touch
skyline = df[df[RIDGE] == ridges[-1]].reset_index(drop=True)
summits = skyline[skyline[PEAK] != ""].reset_index(drop=True)
deg_per_in = np.array([x_hi - x_lo, y_hi - y_lo]) / np.array(PANEL_IN)
char_w = 0.56 * LABEL_PT / 72 * deg_per_in[0]  # width of one character, in degrees of bearing
line_h = 1.25 * LABEL_PT / 72 * deg_per_in[1]  # height of one text line, in degrees of view angle
placed = []  # (left, right, bottom, top, leader_x, leader_bottom)
rows = []
for i, s in summits.iterrows():
    lines = [s[PEAK], f"{s[ELEVATION]:.0f} m"]
    width = max(len(t) for t in lines) * char_w * (1.08 if s[PEAK] == ANCHOR else 1.0)
    height = len(lines) * line_h
    gap_right = summits[BEARING].iloc[i + 1] - s[BEARING] if i + 1 < len(summits) else np.inf
    anchors = ["right", "center", "left"] if gap_right < width else ["center", "right", "left"]
    # fallback when no anchor is free: centred, above the highest label so far
    top_so_far = max([p[3] for p in placed], default=skyline[VIEW_ANGLE].max())
    best = (top_so_far + LABEL_GAP, "center", s[BEARING] - width / 2, s[BEARING] + width / 2)
    for ha in anchors:
        left = {
            "center": s[BEARING] - width / 2,
            "right": s[BEARING] + 0.35 * char_w - width,
            "left": s[BEARING] - 0.35 * char_w,
        }[ha]
        right = left + width
        if left < x_lo + 0.3 or right > x_hi - 0.3:
            continue
        near = skyline[(skyline[BEARING] >= left) & (skyline[BEARING] <= right)][VIEW_ANGLE].max()
        bottom = near + 0.45
        for p in placed:
            if p[0] < right + char_w and left - char_w < p[1]:  # shares bearings with a placed label
                bottom = max(bottom, p[3] + LABEL_GAP)
        # a leader may not run through a placed label, and a placed leader not through this one
        clear = True
        for p in placed:
            if p[0] <= s[BEARING] <= p[1] and p[2] < bottom and p[3] > s[VIEW_ANGLE]:
                clear = False  # this leader would cross a placed label
            if left <= p[4] <= right and bottom < p[2] and bottom + height > p[5]:
                clear = False  # a placed leader would cross this label
        if clear:
            best = (bottom, ha, left, right)
            break
    bottom, ha, left, right = best
    placed.append((left, right, bottom, bottom + height, s[BEARING], s[VIEW_ANGLE]))
    anchor_x = {"center": s[BEARING], "right": right, "left": left}[ha]
    rows.append(
        {
            "x": s[BEARING],
            "y": s[VIEW_ANGLE],
            "label_x": anchor_x,
            "label_y": bottom,
            "leader_top": bottom - 0.08,
            "ha": ha,
            "label": "\n".join(lines),
            "is_anchor": s[PEAK] == ANCHOR,
        }
    )
labels = pd.DataFrame(rows, columns=["x", "y", "label_x", "label_y", "leader_top", "ha", "label", "is_anchor"]).astype(
    {"is_anchor": bool}
)

plot = ggplot() + geom_raster(aes(x="sx", y="sy", fill="sky_fill"), data=sky) + scale_fill_identity()
for ridge_no in reversed(ridges):  # far to near, each filled down to the lower edge
    plot = plot + geom_ribbon(
        aes(x=BEARING, ymin="y_floor", ymax=VIEW_ANGLE),
        data=df[df[RIDGE] == ridge_no],
        fill=rock_tone[ridge_no],
        color=rock_tone[ridge_no],
        size=0.2,
    )
plot = (
    plot
    + geom_segment(aes(x="x", xend="x", y="y", yend="leader_top"), data=labels, color=INK_SOFT, size=0.35)
    + geom_text(
        aes(x="label_x", y="label_y", label="label", ha="ha"),
        data=labels[~labels["is_anchor"]],
        size=LABEL_PT,
        color=INK,
        va="bottom",
        lineheight=1.0,
    )
    + geom_text(
        aes(x="label_x", y="label_y", label="label", ha="ha"),
        data=labels[labels["is_anchor"]],
        size=LABEL_PT,
        color=INK,
        va="bottom",
        fontweight="bold",
        lineheight=1.0,
    )
    + geom_text(
        aes(x="sx", y="sy", label="source"),
        data=pd.DataFrame({"sx": [x_hi - 0.5], "sy": [y_lo + (y_hi - y_lo) * 0.025], "source": [SOURCE]}),
        size=8,
        color=ROCK_TEXT,
        ha="right",
        va="bottom",
    )
    + scale_x_continuous(breaks=np.arange(100, x_hi, 10), labels=lambda v: [f"{b:.0f}°" for b in v], expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(xlim=(x_lo, x_hi), ylim=(y_lo, y_hi))
    + labs(
        x="Bearing (degrees, clockwise from north)",
        y="",
        title="Pizzo Badile and the Bregaglia Range from Soglio · area-mountain-panorama · python · plotnine · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=8, color=INK, ha="left", margin={"b": 8}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_title_y=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        panel_border=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)

""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-31
"""

import functools
import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from pygal.view import Box


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
SKY_TOP = "#BDD8EC" if THEME == "light" else "#1B2A3D"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries the invisible hover dots on the summits
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic rock tones: the nearest layer is the strongest, each farther one steps toward the sky
ROCK_NEAR = "#26302D" if THEME == "light" else "#4F6A60"
ROCK_FAR = "#93A5AF" if THEME == "light" else "#26343F"
PRINT_INK = "#F0EFE8"  # small print on the rock reads light in both themes

# Constants
COMPASS = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}
FOCAL_PEAK = "Jungfrau"  # the best-known summit gets the bold label
LABEL_TIERS = 3  # staggered label heights for the other summits; the focal summit gets a tier of its own
TIER_STEP = 0.30  # degrees of viewing angle between label tiers
LABEL_GAP = 24  # minimum horizontal gap between two labels on one tier, in pixels
DEGREE_STEP = 15  # spacing of the bearing ticks


def blend(near, far, share):
    """The hex color a share (0 = near, 1 = far) of the way from near to far, blended linearly in sRGB."""
    return "#" + "".join(
        f"{round(int(near[i : i + 2], 16) * (1 - share) + int(far[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
BEARING = "bearing_deg"  # role: bearing_deg
VIEW = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per bearing and ridge; peak and elevation_m stand on the farthest ridge, the skyline, only.
FIRST_BEARING, BEARING_STEP = 117.05, 0.1
SUMMITS = [  # name, bearing (°), height (m)
    ("Wetterhorn", 120.85, 3690),
    ("Schreckhorn", 124.95, 4078),
    ("Finsteraarhorn", 128.75, 4274),
    ("Eiger", 131.15, 3967),
    ("Mönch", 133.15, 4106),
    ("Jungfrau", 136.65, 4158),
    ("Breithorn", 145.75, 3780),
    ("Blüemlisalphorn", 152.15, 3660),
    ("Doldenhorn", 155.85, 3638),
    ("Balmhorn", 160.65, 3690),
    ("Stockhorn", 163.85, 2190),
]
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Ridge 1 is the nearest layer (terrain up to 20 km), ridge 4 the skyline; values are thousandths of a degree.
RIDGE_LINES = {
    1: [
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 820 836 854 865 871 878 877 876 865 870 865 859 856 851 849 848 843 842 843 845 845",
        "845 846 832 823 832 835 833 819 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800 800",
        "800 800 800 800 800 800 800 800 800 800 800 800 800 800 808 820 830 839 848 857 866 875 885 894 904 914 923 933 942 952 961 972 983 994 1005 1017 1028 1040 1053 1066 1073",
        "1081 1088 1091 1092 1093 1094 1094 1093 1095 1098 1098 1102 1106 1111 1115 1118 1121 1124",
    ],
    2: [
        "1379 1447 1520 1532 1544 1577 1565 1560 1547 1538 1536 1520 1511 1490 1483 1469 1484 1497 1498 1503 1459 1410 1373 1390 1391 1407 1427 1434 1448 1489 1483 1491 1499 1528",
        "1533 1566 1574 1588 1585 1593 1618 1623 1687 1701 1696 1682 1705 1691 1663 1670 1677 1677 1672 1682 1705 1696 1675 1681 1696 1691 1712 1715 1718 1713 1738 1782 1787 1774",
        "1751 1736 1728 1715 1696 1687 1696 1717 1709 1704 1744 1761 1740 1740 1710 1702 1694 1686 1682 1660 1623 1632 1623 1651 1683 1756 1831 1843 1830 1819 1791 1831 1832 1823",
        "1813 1824 1832 1823 1869 1879 1874 1884 1856 1830 1845 1847 1848 1838 1835 1858 1858 1849 1829 1808 1811 1833 1850 1921 1959 1958 1916 1873 1842 1815 1788 1776 1768 1749",
        "1797 1801 1785 1744 1696 1682 1678 1684 1691 1687 1672 1664 1705 1698 1693 1686 1690 1685 1639 1597 1596 1596 1557 1471 1445 1435 1409 1382 1366 1363 1308 1268 1202 1171",
        "1159 1120 1169 1219 1215 1247 1335 1368 1372 1394 1395 1393 1383 1381 1352 1324 1305 1284 1280 1310 1429 1430 1426 1444 1450 1442 1454 1444 1429 1404 1340 1336 1301 1271",
        "1241 1216 1188 1154 1178 1202 1246 1288 1268 1248 1259 1282 1297 1367 1409 1411 1413 1409 1404 1401 1369 1362 1343 1329 1347 1381 1395 1427 1499 1538 1572 1632 1678 1692",
        "1657 1650 1725 1760 1780 1740 1665 1610 1493 1414 1333 1170 1062 1003 948 976 1008 1071 1113 1147 1164 1203 1250 1296 1366 1449 1482 1524 1532 1529 1557 1580 1619 1648",
        "1708 1760 1844 1869 1903 1912 1888 1856 1873 1862 1883 1880 1870 1854 1859 1857 1909 1946 1993 2000 1980 1942 1893 1847 1857 1860 1823 1711 1659 1638 1606 1591 1542 1483",
        "1464 1459 1389 1335 1196 1099 1025 953 884 905 932 960 974 891 800 800 800 800 800 800 800 800 800 800 842 909 959 1019 1097 1156 1222 1296 1406 1492 1584 1703 1760 1792",
        "1847 1976 2055 2117 2222 2358 2377 2363 2346 2321 2290 2254 2236 2243 2268 2266 2226 2184 2134 2105 2085 2041 1975 1919 1869 1823 1778 1722 1698 1731 1795 1838 1863 1919",
        "1968 2021 2069 2125 2170 2212 2236 2269 2289 2362 2376 2378 2377 2363 2321 2299 2245 2234 2258 2257 2285 2300 2326 2351 2377 2373 2374 2375 2329 2307 2294 2249 2235 2190",
        "2209 2212 2205 2223 2218 2182 2164 2160 2160 2133 2152 2242 2287 2275 2281 2273 2243 2218 2205 2193 2154 2182 2221 2220 2273 2343 2374 2371 2358 2349 2338 2328 2331 2332",
        "2347 2383 2376 2329 2271 2230 2218 2191 2116 2073 2058 2059 2162 2177 2223 2233 2288 2421 2640 2684 2732 2755 2830 2825 2749 2709 2684 2605 2552 2502 2495 2501 2514 2507",
        "2497 2468 2434 2412 2379 2370 2346 2318 2293 2283 2251 2218 2173 2251 2300 2312 2303 2299 2305 2323 2358 2391 2399 2401 2482 2517 2510 2506 2501 2483 2502 2504 2508 2491",
        "2455 2452 2457 2476 2559 2616 2675",
    ],
    3: [
        "1895 1924 1924 1915 1864 1799 1776 1918 1931 1928 1883 1818 1763 1735 1692 1705 1689 1677 1669 1632 1613 1595 1606 1626 1666 1660 1659 1642 1630 1624 1616 1616 1615 1622",
        "1665 1680 1655 1713 1713 1749 1751 1749 1762 1760 1740 1696 1722 1715 1693 1731 1754 1841 1871 1853 1801 1871 1891 1886 1836 1746 1731 1726 1718 1723 1738 1782 1787 1774",
        "1751 1742 1759 1773 1791 1801 1799 1790 1791 1775 1765 1768 1754 1746 1745 1730 1694 1691 1682 1660 1623 1632 1623 1651 1683 1756 1831 1843 1830 1819 1791 1831 1832 1823",
        "1813 1824 1832 1823 1869 1879 1874 1884 1856 1830 1845 1847 1848 1838 1835 1858 1858 1849 1829 1808 1811 1833 1850 1921 1959 1958 1916 1873 1842 1815 1788 1776 1768 1749",
        "1797 1801 1785 1744 1696 1682 1678 1684 1691 1687 1672 1664 1705 1698 1693 1686 1690 1685 1639 1597 1596 1596 1557 1527 1527 1476 1454 1418 1390 1365 1358 1330 1277 1261",
        "1308 1320 1291 1286 1260 1247 1335 1368 1372 1394 1395 1393 1383 1381 1352 1398 1480 1609 1708 1709 1720 1730 1737 1771 1774 1771 1761 1772 1789 1809 1797 1851 1905 1932",
        "2016 2053 1830 1758 1731 1670 1653 1671 1686 1700 1742 1802 1832 1887 1866 1856 1822 1816 1867 1926 1984 1973 1930 1882 1840 1868 1894 1895 1899 1906 1891 1917 1919 1992",
        "2039 2078 2116 2152 2135 2149 2187 2193 2164 2134 2113 2135 2096 2065 2048 1988 1957 1973 2007 2048 2097 2168 2209 2210 2178 2140 2124 2077 2059 2096 2107 2116 2083 2025",
        "1967 1952 2031 2063 2074 2087 2120 2141 2148 2151 2160 2149 2152 2149 2246 2279 2296 2361 2371 2313 2259 2204 2255 2348 2395 2504 2520 2475 2449 2416 2366 2332 2311 2255",
        "2154 2124 2084 2090 2013 1970 1923 1951 1983 2011 2010 2054 2115 2194 2328 2344 2350 2379 2432 2464 2528 2571 2617 2612 2625 2682 2702 2715 2710 2692 2685 2676 2697 2736",
        "2738 2721 2705 2664 2615 2661 2675 2674 2712 2745 2750 2753 2678 2572 2532 2501 2525 2529 2470 2354 2281 2226 2229 2259 2309 2320 2366 2414 2412 2364 2289 2223 2200 2196",
        "2133 2052 2080 2194 2342 2436 2481 2499 2525 2532 2567 2577 2604 2656 2683 2633 2566 2516 2519 2531 2492 2425 2370 2313 2285 2300 2326 2351 2377 2373 2374 2375 2329 2307",
        "2294 2249 2235 2190 2209 2212 2205 2223 2218 2182 2164 2160 2160 2133 2152 2242 2287 2275 2281 2273 2243 2218 2205 2193 2154 2182 2221 2220 2273 2343 2374 2371 2358 2349",
        "2338 2328 2331 2332 2347 2383 2376 2329 2271 2230 2218 2191 2116 2073 2058 2059 2162 2177 2223 2233 2288 2421 2640 2684 2732 2755 2830 2825 2749 2709 2684 2605 2552 2502",
        "2495 2501 2514 2507 2497 2468 2434 2412 2379 2370 2346 2318 2293 2283 2251 2218 2173 2251 2300 2312 2303 2299 2305 2323 2358 2391 2399 2401 2482 2517 2510 2506 2501 2483",
        "2502 2504 2508 2491 2455 2452 2457 2476 2559 2616 2675",
    ],
    4: [
        "1895 1924 1924 1915 1864 1799 1776 1918 1931 1928 1883 1835 1906 1951 1945 1915 1898 1877 1863 1787 1763 1795 1873 1888 1900 1907 1908 1940 1961 1997 2034 2097 2131 2201",
        "2246 2323 2369 2413 2462 2460 2320 2277 2222 2119 2112 2130 2185 2240 2255 2274 2276 2249 2198 2101 2023 1980 1969 1947 1912 1894 1879 1835 1819 1814 1835 1878 1923 1962",
        "1996 2035 2044 2077 2106 2144 2176 2274 2382 2495 2567 2668 2651 2570 2449 2355 2285 2160 2115 2082 2049 2021 2025 2058 2039 1993 1983 1968 1950 1956 1958 2006 2003 1961",
        "1998 1990 1958 1988 2000 1957 1908 1926 1975 2033 2038 2146 2309 2415 2536 2631 2590 2491 2391 2312 2337 2345 2454 2501 2465 2447 2456 2488 2509 2527 2544 2560 2629 2676",
        "2709 2772 2818 2847 2864 2874 2854 2790 2722 2642 2580 2588 2625 2625 2635 2627 2629 2623 2623 2637 2683 2709 2767 2867 2941 2952 2923 2889 2837 2787 2675 2628 2559 2486",
        "2435 2412 2390 2364 2373 2407 2410 2393 2351 2356 2414 2439 2434 2498 2550 2639 2689 2695 2740 2816 2853 2846 2893 2953 2958 2959 3022 2999 2936 2853 2783 2729 2701 2597",
        "2508 2499 2562 2604 2613 2615 2691 2714 2678 2647 2640 2635 2611 2564 2543 2561 2647 2693 2723 2705 2655 2641 2629 2623 2647 2633 2552 2532 2531 2536 2564 2550 2535 2506",
        "2516 2566 2667 2650 2639 2625 2617 2585 2576 2558 2539 2486 2481 2485 2436 2443 2423 2403 2379 2368 2405 2462 2527 2528 2502 2468 2450 2413 2400 2378 2337 2245 2175 2149",
        "2143 2144 2199 2209 2177 2189 2275 2278 2265 2292 2346 2415 2509 2562 2582 2587 2570 2526 2446 2364 2319 2276 2258 2348 2395 2504 2520 2475 2449 2416 2366 2399 2452 2435",
        "2383 2359 2378 2317 2286 2239 2178 2139 2104 2129 2137 2137 2139 2194 2328 2344 2350 2379 2432 2464 2528 2571 2617 2612 2625 2682 2702 2715 2710 2692 2685 2676 2697 2736",
        "2738 2721 2705 2664 2615 2661 2675 2674 2712 2745 2750 2753 2678 2572 2532 2501 2525 2529 2470 2354 2281 2226 2229 2259 2309 2320 2366 2414 2412 2364 2289 2223 2200 2196",
        "2133 2052 2080 2194 2342 2436 2481 2499 2525 2532 2567 2577 2604 2656 2683 2633 2566 2516 2519 2531 2492 2425 2370 2313 2285 2300 2326 2351 2377 2373 2374 2375 2329 2307",
        "2294 2249 2235 2190 2209 2212 2205 2223 2218 2182 2164 2160 2160 2133 2152 2242 2287 2275 2281 2273 2243 2218 2205 2224 2334 2430 2494 2536 2565 2551 2541 2544 2496 2446",
        "2435 2460 2484 2522 2533 2495 2425 2355 2323 2246 2218 2191 2116 2073 2058 2059 2162 2177 2223 2233 2288 2421 2640 2684 2732 2755 2830 2825 2749 2709 2684 2605 2552 2502",
        "2495 2501 2514 2507 2497 2468 2434 2412 2379 2370 2346 2318 2293 2283 2251 2218 2173 2251 2300 2312 2303 2299 2305 2323 2358 2391 2399 2401 2482 2517 2510 2506 2501 2483",
        "2502 2504 2508 2491 2455 2452 2457 2476 2559 2616 2675",
    ],
}
named = {round((bearing - FIRST_BEARING) / BEARING_STEP): (name, height) for name, bearing, height in SUMMITS}
skyline_ridge = max(RIDGE_LINES)
rows = []
for ridge_number, lines in RIDGE_LINES.items():
    for i, thousandths in enumerate(int(value) for line in lines for value in line.split()):
        name, height = named.get(i, (None, None)) if ridge_number == skyline_ridge else (None, None)
        rows.append((round(FIRST_BEARING + i * BEARING_STEP, 2), thousandths / 1000, ridge_number, name, height))
df = pd.DataFrame(rows, columns=[BEARING, VIEW, RIDGE, PEAK, ELEVATION])

# Plot: reads only df and the constants above
df = df.dropna(subset=[BEARING, VIEW, RIDGE])  # a missing value draws nothing
ridge_order = sorted(df[RIDGE].unique(), reverse=True)  # far to near: the nearest layer is drawn last, on top
summits = df[df[PEAK].notna()].sort_values(BEARING)
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_floor = df[VIEW].min()
tallest = df[VIEW].max()
y_ceil = tallest + TIER_STEP * (LABEL_TIERS + 1) + 0.12
# pygal widens every axis range by Box.margin on both sides; handing it a range pulled in by the same amount
# makes the data fill the plot from edge to edge
y_span = y_ceil - y_floor
x_span = x_max - x_min
x_pull = Box.margin * x_span / (1 + 2 * Box.margin)
y_pull = Box.margin * y_span / (1 + 2 * Box.margin)
rock = [
    blend(ROCK_NEAR, ROCK_FAR, (len(ridge_order) - 1 - k) / max(len(ridge_order) - 1, 1))
    for k in range(len(ridge_order))
]
height_at = dict(zip(summits[BEARING], summits[ELEVATION], strict=True))

# Bearing ticks in degrees, with the compass point where one falls on it
first_tick = int(np.ceil(x_min / DEGREE_STEP))
last_tick = int(np.floor(x_max / DEGREE_STEP))
bearing_ticks = [
    {
        "value": k * DEGREE_STEP,
        "label": f"{k * DEGREE_STEP}°" + (f" {COMPASS[k * DEGREE_STEP]}" if k * DEGREE_STEP in COMPASS else ""),
    }
    for k in range(first_tick, last_tick + 1)
]

title = "The Bernese Alps from Gurten near Bern · area-mountain-panorama · python · pygal · anyplot.ai"
title_size = max(44, round(66 * min(1.0, 67 / len(title))))

CANVAS_W, CANVAS_H = 3200, 1800
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background="url(#skyGrad)",
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=(*rock, IMPRINT_PALETTE[0]),
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    tooltip_font_family=font,
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    tooltip_font_size=30,
    stroke_width=2,
    opacity="1",
    opacity_hover="1",
    transition="200ms ease-in",
)

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title=title,
    x_title="Bearing (degrees, clockwise from north)",
    x_labels=bearing_ticks,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_y_labels=False,
    margin_left=40,
    margin_right=40,
    margin_top=40,
    margin_bottom=50,
    xrange=(x_min + x_pull, x_max - x_pull),
    range=(y_floor + y_pull, y_ceil - y_pull),
    zero=y_floor,
    fill=True,
    show_dots=False,
    stroke_style={"width": 2},
    truncate_label=-1,
)

for ridge_number in ridge_order:
    layer = df[df[RIDGE] == ridge_number].sort_values(BEARING)
    chart.add(f"Ridge {ridge_number}", list(zip(layer[BEARING].tolist(), layer[VIEW].tolist(), strict=True)))
# Invisible dots on the summits carry the hover text: the name and the height
chart.add(
    "Summits",
    [
        {"value": (row[BEARING], row[VIEW]), "label": str(row[PEAK]), "node": {"r": 16, "opacity": 0}}
        for _, row in summits.iterrows()
    ],
    show_dots=True,
    fill=False,
    stroke=False,
    formatter=lambda point: f"{height_at[point[0]]:.0f} m",
)
base_svg = chart.render(is_unicode=True)

# Plot rectangle in SVG pixels: the label layer and the small print are positioned in it
plot_rect = re.search(r'<rect[^>]*class="background"[^>]*>', base_svg[base_svg.find('class="plot"') :]).group(0)
rect_x, rect_y, rect_w, rect_h = (
    float(re.search(rf'{a}="([-\d.]+)"', plot_rect).group(1)) for a in ("x", "y", "width", "height")
)
x_scale = rect_w / (x_max - x_min)
y_scale = -rect_h / (y_ceil - y_floor)
x_off = rect_x - x_min * x_scale
y_off = rect_y + rect_h - y_floor * y_scale

# Label tiers, left to right: each label takes the lowest tier (centered, else shifted to one side of its
# leader) where it clears the labels already placed and no leader rising to a higher tier crosses it. When a
# summit finds no such place, the search moves the labels before it; only when no layout clears every label
# does a label fall back to the emptiest tier
focal_flags = (summits[PEAK] == FOCAL_PEAK).tolist()
focal_xs = (summits.loc[summits[PEAK] == FOCAL_PEAK, BEARING] * x_scale + x_off).tolist()
xs = (summits[BEARING] * x_scale + x_off).tolist()
spans = []
for sx, is_focal, peak_name in zip(xs, focal_flags, summits[PEAK], strict=True):
    width = 0.66 * (48 if is_focal else 38) * len(str(peak_name))
    spans.append(
        {"middle": (sx - width / 2, sx + width / 2), "start": (sx - 12, sx + width), "end": (sx - width, sx + 12)}
    )


def fits(i, tier, anchor, ends):
    """Whether label i clears the labels on its tier and no leader to a higher tier crosses a lower label."""
    left, right = spans[i][anchor]
    return focal_flags[i] or (
        ends[tier] + LABEL_GAP <= left
        and all(ends[t] + LABEL_GAP / 2 <= xs[i] for t in range(tier))
        and not any(left - LABEL_GAP < fx < right + LABEL_GAP for fx in focal_xs)
    )


@functools.cache
def place(i, ends, strict=True):
    """(tier, anchor) per label from summit i on; ends holds the right end of the last label or leader per tier."""
    if i == len(xs):
        return ()
    tiers = [LABEL_TIERS] if focal_flags[i] else range(LABEL_TIERS)
    options = [(tier, anchor) for tier in tiers for anchor in ("middle", "start", "end") if fits(i, tier, anchor, ends)]
    for tier, anchor in options if strict else [*options, (int(np.argmin(ends[:LABEL_TIERS])), "middle")]:
        right = spans[i][anchor][1]
        after = tuple(max(end, right if t == tier else xs[i]) if t <= tier else end for t, end in enumerate(ends))
        rest = place(i + 1, after, strict)
        if rest is not None:
            return ((tier, anchor), *rest)
    return None


no_labels = (-np.inf,) * (LABEL_TIERS + 1)
layout = place(0, no_labels) or place(0, no_labels, strict=False)

label_parts = []
for (_, row), sx, (tier, anchor) in zip(summits.iterrows(), xs, layout, strict=True):
    is_focal = row[PEAK] == FOCAL_PEAK
    name_fs, elev_fs = (48, 40) if is_focal else (38, 36)
    name = str(row[PEAK]).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # SVG-safe text
    sy_summit = row[VIEW] * y_scale + y_off
    sy_label = (tallest + TIER_STEP * (tier + 1)) * y_scale + y_off
    tx = {"middle": sx, "start": sx - 12, "end": sx + 12}[anchor]
    label_parts.append(
        f'<line x1="{sx:.2f}" y1="{sy_summit - 10:.2f}" x2="{sx:.2f}" y2="{sy_label + elev_fs + 14:.2f}" '
        f'stroke="{INK if is_focal else INK_SOFT}" stroke-opacity="{0.85 if is_focal else 0.55}" '
        f'stroke-width="{2.4 if is_focal else 1.6}"/>'
    )
    label_parts.append(
        f'<text x="{tx:.2f}" y="{sy_label:.2f}" text-anchor="{anchor}" fill="{INK if is_focal else INK_SOFT}" '
        f'style="font-size:{name_fs}px;font-weight:{700 if is_focal else 400};font-family:{font}">{name}</text>'
    )
    label_parts.append(
        f'<text x="{tx:.2f}" y="{sy_label + elev_fs + 4:.2f}" text-anchor="{anchor}" '
        f'fill="{INK if is_focal else INK_SOFT}" style="font-size:{elev_fs}px;font-family:{font}">'
        f"{row[ELEVATION]:.0f} m</text>"
    )

# Small print inside the picture, in the lower left corner, on the rock
label_parts.append(
    f'<text x="{rect_x + 24:.2f}" y="{rect_y + rect_h - 26:.2f}" fill="{PRINT_INK}" '
    f'style="font-size:34px;font-family:{font}">Heights: © swisstopo</text>'
)

# The sky gradient fills pygal's plot background; the labels and the small print go on top of the plot
sky = (
    f'<defs><linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0%" stop-color="{SKY_TOP}"/><stop offset="100%" stop-color="{PAGE_BG}"/>'
    f"</linearGradient></defs>"
)
output_svg = re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + sky, base_svg, count=1)
plot_shift = re.search(r'<g transform="(translate\([^)]*\))" class="plot"', output_svg).group(1)
plot_end = output_svg.find('<g class="titles"', output_svg.find('class="plot"'))
overlay = f'<g transform="{plot_shift}">' + "\n".join(label_parts) + "</g>"
output_svg = output_svg[:plot_end] + overlay + output_svg[plot_end:]

cairosvg.svg2png(bytestring=output_svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W)

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>area-mountain-panorama · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; background: {PAGE_BG}; }}
        .chart {{ margin: 0; }}
    </style>
</head>
<body>
    <figure class="chart" style="width: 100%;">
        {output_svg}
    </figure>
</body>
</html>
"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)

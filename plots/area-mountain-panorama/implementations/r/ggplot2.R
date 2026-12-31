#' anyplot.ai
#' area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Panorama-specific colors (atmospheric tones, not the Imprint categorical palette)
SKY_BOTTOM  <- if (THEME == "light") "#D3E3F0" else "#3A5A86"
SKY_TOP     <- if (THEME == "light") "#E6F1F9" else "#142238"
# Ridge layers from the farthest (haze, close to the sky) to the nearest (dark rock)
RIDGE_FILLS <- if (THEME == "light") {
  c(`4` = "#8E9DB2", `3` = "#69788F", `2` = "#465366", `1` = "#25231F")
} else {
  c(`4` = "#6B83A6", `3` = "#4C6283", `2` = "#2F4059", `1` = "#0C0C0B")
}
SOURCE_INK  <- if (THEME == "light") "#F0EFE8" else "#D8D6CC"

# Constants
FOCAL_PEAK <- "Hinterrugg"  # the best-known summit of the range, set in bold

# Columns: set these to your table's column names
BEARING    <- "bearing_deg"     # role: bearing_deg
VIEW_ANGLE <- "view_angle_deg"  # role: view_angle_deg
RIDGE      <- "ridge"           # role: ridge
PEAK       <- "peak"            # role: peak
ELEVATION  <- "elevation_m"     # role: elevation_m

# Data: replace this block with your own table, for example df <- read.csv("panorama.csv", check.names = FALSE)
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Every number is a viewing angle in thousandths of a degree; the first bearing is 140.05, the step 0.1
FIRST_BEARING <- 140.05
BEARING_STEP  <- 0.1
RIDGE_LINES <- list(
  `1` = c(
    "468 481 485 485 442 389 344 314 315 310 303 294 285 270 224 181 140 124 132 140 149 159 177 179 170 161 152 154 195 241 292 349 411 455 460 465 466 443 424 412 407 414",
    "428 449 477 512 523 523 491 458 432 414 403 403 413 431 431 389 348 308 270 232 188 147 115 102 106 114 126 142 161 159 125 95 69 47 29 15 6 -2 -6 -38 -15 11 40 52 18 -19",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -27 24 73 120 164",
    "207 231 247 294 380 461 490 511 534 560 589 621 629 576 510 445 435 444 462 492 498 462 404 350 300 255 213 149 82 12 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50"
  ),
  `2` = c(
    "468 481 485 485 442 389 344 314 315 310 303 294 285 270 224 181 140 124 132 140 149 159 177 179 170 161 152 154 195 241 292 349 411 455 460 465 466 443 424 412 407 414",
    "428 449 477 512 523 523 491 458 432 414 403 403 413 431 431 389 348 308 270 232 188 147 115 102 106 114 126 142 161 159 125 95 69 47 29 15 6 -2 -6 -38 -15 11 40 52 18 -19",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -27 24 73 120 164",
    "207 231 247 294 380 461 490 511 534 560 589 621 629 576 510 445 435 444 462 492 498 462 404 350 300 255 213 149 82 49 44 35 21 12 10 27 42 61 72 84 150 183 219 263 319",
    "376 417 454 488 504 511 517 527 531 534 536 537 537 538 538 539 539 539 538 535 534 532 530 526 520 514 507 503 499 497 496 496 494 489 483 477 469 459 436 413 413 422",
    "435 465 500 542 591 648 716 856 1005 1093 1243 1345 1390 1414 1416 1416 1411 1405 1392 1380 1368 1355 1342 1325 1304 1269 1231 1165 1092 1001 912 831 770 722 634 539 463",
    "392 336 285 240 204 175 156 141 129 116 100 84 68 68 72 74 74 68 61 53 58 62 58 50 40 30 22 16 15 20 22 16 6 -17 -42 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50"
  ),
  `3` = c(
    "1814 1856 1882 1909 1939 1967 1997 2024 2051 2083 2111 2139 2157 2176 2193 2213 2235 2251 2269 2286 2304 2321 2339 2358 2374 2389 2404 2419 2434 2451 2464 2472 2482 2494",
    "2506 2517 2529 2540 2552 2564 2577 2591 2603 2618 2631 2641 2658 2670 2679 2686 2694 2703 2714 2719 2730 2745 2756 2764 2767 2768 2738 2711 2694 2679 2700 2719 2768 2780",
    "2798 2819 2845 2881 2908 2954 2969 2980 2994 3004 3013 3022 3030 3036 3048 3054 3053 3058 3062 3067 3073 3078 3079 3081 3078 3073 3063 3052 3016 2981 2915 2825 2779 2648",
    "2578 2529 2384 2317 2169 2024 1876 1739 1683 1638 1613 1582 1562 1562 1553 1549 1607 1835 2070 2204 2335 2458 2569 2620 2669 2721 2739 2742 2717 2700 2666 2646 2621 2572",
    "2426 2362 2378 2377 2357 2353 2351 2306 2190 2127 2011 1689 1628 1561 1476 1382 1273 1231 1058 1038 1033 1065 1184 1398 1620 1778 1957 2059 2150 2228 2308 2361 2431 2511",
    "2614 2693 2704 2754 2793 2811 2729 2680 2545 2435 2298 2231 2142 2032 2015 1826 1682 1547 1504 1463 1415 1433 1468 1507 1676 1769 1905 2066 2216 2309 2442 2566 2680 2804",
    "2898 2969 2983 3002 3026 3054 3081 3086 3104 3123 3146 3166 3151 3093 3101 3104 3104 3098 3091 3075 3058 3055 3053 3025 3002 2981 2963 2918 2831 2700 2536 2451 2385 2272",
    "2107 2009 1929 1877 1896 1847 1789 1727 1682 1631 1624 1624 1622 1601 1589 1586 1583 1579 1576 1605 1748 1955 2089 2175 2286 2380 2505 2606 2723 2811 2971 3073 3081 3060",
    "3034 2988 2940 2891 2849 2784 2711 2637 2556 2542 2556 2548 2511 2425 2325 2107 2001 2007 1971 1902 1862 1831 1777 1700 1643 1663 1688 1700 1790 1879 1915 1942 2083 2180",
    "2234 2282 2303 2293 2308 2344 2372 2408 2445 2483 2536 2615 2653 2687 2737 2764 2775 2769 2760 2757 2755 2734 2700 2642 2605 2566 2529 2496 2467 2427 2422 2384 2337 2298",
    "2270 2224 2176 2102 2050 1992 1910 1863 1841 1818 1780 1758 1749 1739 1723 1691 1633 1558 1507 1462 1432 1407 1387 1385 1417 1453 1492 1533 1575 1614 1669 1752 1776 1779",
    "1778 1783 1758 1733 1725 1710 1695 1688 1685 1676 1639 1649 1645 1627 1604 1626 1682 1725 1747 1810 1875 1938 2040 2138 2236 2334 2384 2437 2431 2420 2405 2392 2385 2306",
    "2386 2508 2540 2543 2518 2513 2513 2489 2451 2387 2359 2325 2246 2177 2178 2122 2091 2084 2087 2076 2076 2045 2030 1998 1984 1974 1977 1969 1957 1940 1893 1860 1877"
  ),
  `4` = c(
    "1814 1856 1882 1909 1939 1967 1997 2024 2051 2083 2111 2139 2157 2176 2193 2213 2235 2251 2269 2286 2304 2321 2339 2358 2374 2389 2404 2419 2434 2451 2464 2472 2482 2494",
    "2506 2517 2529 2540 2552 2564 2577 2591 2603 2618 2631 2641 2658 2670 2679 2686 2694 2703 2714 2719 2730 2745 2756 2764 2767 2768 2738 2711 2694 2679 2700 2719 2768 2780",
    "2798 2819 2845 2881 2908 2954 2969 2980 2994 3004 3013 3022 3030 3036 3048 3054 3053 3058 3062 3067 3073 3078 3079 3081 3078 3073 3063 3052 3016 2981 2915 2825 2779 2648",
    "2578 2529 2384 2317 2169 2024 1876 1739 1683 1638 1613 1582 1562 1562 1553 1549 1607 1835 2070 2204 2335 2458 2569 2620 2669 2721 2739 2742 2717 2700 2666 2646 2621 2572",
    "2426 2362 2378 2377 2357 2353 2351 2306 2190 2127 2011 1689 1628 1561 1476 1382 1329 1370 1413 1496 1489 1480 1473 1426 1620 1778 1957 2059 2150 2228 2308 2361 2431 2511",
    "2614 2693 2704 2754 2793 2811 2729 2680 2545 2435 2298 2231 2142 2032 2015 1826 1755 1684 1663 1607 1513 1517 1509 1513 1676 1769 1905 2066 2216 2309 2442 2566 2680 2804",
    "2898 2969 2983 3002 3026 3054 3081 3086 3104 3123 3146 3166 3151 3093 3101 3104 3104 3098 3091 3075 3058 3055 3053 3025 3002 2981 2963 2918 2831 2700 2536 2451 2385 2272",
    "2107 2009 1929 1877 1896 1847 1789 1727 1682 1715 1762 1832 1837 1818 1805 1750 1738 1707 1713 1736 1760 1955 2089 2175 2286 2380 2505 2606 2723 2811 2971 3073 3081 3060",
    "3034 2988 2940 2891 2849 2784 2711 2637 2556 2542 2556 2548 2511 2425 2325 2107 2001 2007 1971 1902 1862 1831 1777 1759 1771 1841 1905 1914 1832 1879 1915 1942 2083 2180",
    "2234 2282 2303 2293 2308 2344 2372 2408 2445 2483 2536 2615 2653 2687 2737 2764 2775 2769 2760 2757 2755 2734 2700 2642 2605 2566 2529 2496 2467 2427 2422 2384 2337 2298",
    "2270 2224 2176 2102 2050 1992 1910 1863 1841 1818 1780 1758 1749 1739 1723 1691 1718 1802 1813 1797 1774 1765 1782 1781 1774 1752 1729 1705 1654 1648 1701 1752 1776 1819",
    "1931 2000 2002 1966 1921 1895 1871 1841 1824 1814 1858 1870 1892 1892 1942 1958 1966 1949 1924 1879 1875 1938 2040 2138 2236 2334 2384 2437 2431 2420 2405 2392 2385 2306",
    "2386 2508 2540 2543 2518 2513 2513 2489 2451 2387 2359 2325 2246 2177 2178 2122 2091 2084 2087 2076 2076 2045 2030 1998 1984 1974 1977 1969 1957 1940 1893 1860 1877"
  )
)
summits <- data.frame(
  name    = c("Chäserrugg", "Hinterrugg", "Schibenstoll", "Zuestoll",
              "Brisi", "Frümsel", "Selun", "Schären"),
  bearing = c(145.95, 149.15, 152.95, 157.55, 161.55, 167.05, 172.25, 181.15),
  height  = c(2261, 2306, 2235, 2234, 2278, 2266, 2205, 2194),
  stringsAsFactors = FALSE
)
panorama <- do.call(rbind, lapply(names(RIDGE_LINES), function(r) {
  angle <- as.numeric(strsplit(paste(RIDGE_LINES[[r]], collapse = " "), " ")[[1]]) / 1000
  data.frame(
    bearing = FIRST_BEARING + BEARING_STEP * (seq_along(angle) - 1),
    angle   = angle,
    ridge   = as.integer(r)
  )
}))
# The summit names and heights stand on the skyline (ridge 4) at their own bearing
hit <- match(round(summits$bearing, 2), round(panorama$bearing[panorama$ridge == 4], 2))
peak_name   <- rep("", nrow(panorama))
peak_height <- rep(NA_real_, nrow(panorama))
at_summit   <- which(panorama$ridge == 4)[hit]
peak_name[at_summit]   <- summits$name
peak_height[at_summit] <- summits$height
df <- tibble::tibble(
  !!BEARING    := panorama$bearing,
  !!VIEW_ANGLE := panorama$angle,
  !!RIDGE      := panorama$ridge,
  !!PEAK       := peak_name,
  !!ELEVATION  := peak_height
)

# Plot: reads only df and the constants above
x_min   <- min(df[[BEARING]])
x_max   <- max(df[[BEARING]])
y_floor <- min(df[[VIEW_ANGLE]])
peaks   <- df[df[[PEAK]] != "", ]
peaks   <- peaks[order(peaks[[BEARING]]), ]
skyline_top <- max(df[[VIEW_ANGLE]])

# Stagger the labels in three tiers above the skyline; each label is a name over its height
tier_base  <- ceiling(skyline_top * 10) / 10 + 0.12 + c(0, 0.45, 0.9)
tier_of    <- rep_len(c(1, 3, 2, 1, 3, 1, 2, 1), nrow(peaks))
is_focal   <- peaks[[PEAK]] == FOCAL_PEAK
peaks$height_y <- tier_base[tier_of]
peaks$name_y   <- peaks$height_y + ifelse(is_focal, 0.24, 0.2)
peaks$label    <- paste0(peaks[[ELEVATION]], " m")
peaks$name_size   <- ifelse(is_focal, 4.0, 3.1)
peaks$height_size <- ifelse(is_focal, 3.3, 2.9)
peaks$face        <- ifelse(is_focal, "bold", "plain")
y_ceiling <- max(peaks$name_y) + 0.3

# Sky gradient raster: top row = SKY_TOP, bottom row = SKY_BOTTOM
n_sky   <- 80
sky_mat <- matrix(colorRampPalette(c(SKY_TOP, SKY_BOTTOM))(n_sky), nrow = n_sky, ncol = 1)

# Compass points and degrees on the horizontal axis
x_breaks <- seq(145, 180, by = 5)
x_labels <- ifelse(x_breaks == 180, "S  180°", paste0(x_breaks, "°"))

# Title: long mandated string, size shrinks past 67 characters
title_str  <- "The Churfirsten from Stockberg · area-mountain-panorama · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / nchar(title_str)))

p <- ggplot() +
  annotation_raster(
    raster      = sky_mat,
    xmin        = x_min,
    xmax        = x_max,
    ymin        = y_floor,
    ymax        = y_ceiling,
    interpolate = TRUE
  )
# Layers from the farthest to the nearest, each filled down to the lower edge
for (r in names(RIDGE_FILLS)) {
  p <- p + geom_ribbon(
    data  = df[df[[RIDGE]] == as.integer(r), ],
    aes(x = .data[[BEARING]], ymin = y_floor, ymax = .data[[VIEW_ANGLE]]),
    fill  = RIDGE_FILLS[[r]],
    color = NA
  )
}
p <- p +
  # Leader lines: summit tip to label base
  geom_segment(
    data = peaks,
    aes(x = .data[[BEARING]], xend = .data[[BEARING]],
        y = .data[[VIEW_ANGLE]] + 0.04, yend = height_y - 0.03),
    color     = INK_MUTED,
    linewidth = 0.35
  ) +
  geom_text(
    data  = peaks,
    aes(x = .data[[BEARING]], y = height_y, label = label, size = height_size),
    color = INK_SOFT,
    hjust = 0.5,
    vjust = 0
  ) +
  geom_text(
    data  = peaks,
    aes(x = .data[[BEARING]], y = name_y, label = .data[[PEAK]],
        size = name_size, fontface = face),
    color = INK,
    hjust = 0.5,
    vjust = 0
  ) +
  annotate(
    "text", x = x_min + 0.3, y = y_floor + 0.04, label = "Heights: © swisstopo",
    color = SOURCE_INK, size = 2.7, hjust = 0, vjust = 0
  ) +
  scale_size_identity(guide = "none") +
  scale_x_continuous(
    limits = c(x_min, x_max),
    breaks = x_breaks,
    labels = x_labels,
    expand = expansion(0)
  ) +
  scale_y_continuous(limits = c(y_floor, y_ceiling), expand = expansion(0)) +
  labs(title = title_str, x = "Bearing (degrees, clockwise from north)", y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = NA,      color = NA),
    panel.grid         = element_blank(),
    panel.border       = element_blank(),
    axis.title.x       = element_text(color = INK_SOFT, size = 10, margin = margin(t = 6)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.ticks.x       = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks.length.x = unit(3, "pt"),
    axis.title.y       = element_blank(),
    axis.text.y        = element_blank(),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK, size = title_size,
                                      face = "bold",
                                      margin = margin(b = 8)),
    plot.margin        = margin(16, 16, 12, 16, unit = "pt")
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

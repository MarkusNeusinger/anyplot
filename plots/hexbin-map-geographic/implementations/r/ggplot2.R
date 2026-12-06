#' anyplot.ai
#' hexbin-map-geographic: Hexagonal Binning Map
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-27

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
MAP_WATER   <- if (THEME == "light") "#C8DCE8" else "#1A2530"
MAP_LAND    <- if (THEME == "light") "#E6E0D4" else "#2C2A22"
MAP_BORDER  <- if (THEME == "light") "#9A9890" else "#58584E"

# Imprint sequential ramp, fields stops (coloured cells fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Constants
LON_RANGE <- c(-74.15, -73.75)  # map window, longitude
LAT_RANGE <- c(40.60, 40.83)    # map window, latitude
HEX_BINS  <- 38                 # hexagons across the map width
LABEL_LON <- -73.915            # annotation text, over open water east of the cells
LABEL_LAT <- 40.792

# Columns: set these to your table's column names
LAT <- "lat"  # role: lat
LON <- "lon"  # role: lon

# Data: replace this block with your own table, for example df <- read.csv("pickups.csv", check.names = FALSE)
# NYC metro taxi pickups, simulated density clusters around Midtown, Greenwich Village,
# UWS, Chelsea, S. Brooklyn, Midtown East, Lower Manhattan, JFK, LGA and Jersey City.
set.seed(42)
cluster_centers <- tibble::tibble(
  lat   = c(40.756, 40.730, 40.775, 40.744, 40.676,
            40.762, 40.710, 40.645, 40.769, 40.727),
  lon   = c(-73.989, -74.003, -73.981, -73.995, -73.982,
            -73.971, -73.997, -73.794, -73.863, -74.077),
  n     = c(5000L, 3200L, 2400L, 2600L, 1800L,
            1400L, 1000L, 700L, 600L, 500L),
  s_lat = c(0.010, 0.009, 0.011, 0.009, 0.013,
            0.010, 0.009, 0.009, 0.008, 0.009),
  s_lon = c(0.013, 0.011, 0.013, 0.011, 0.015,
            0.012, 0.011, 0.012, 0.010, 0.011)
)

df <- dplyr::bind_rows(
  lapply(seq_len(nrow(cluster_centers)), function(i) {
    cc <- cluster_centers[i, ]
    tibble::tibble(
      !!LAT := rnorm(cc$n, cc$lat, cc$s_lat),
      !!LON := rnorm(cc$n, cc$lon, cc$s_lon)
    )
  })
) |> dplyr::filter(
  .data[[LAT]] >= LAT_RANGE[1], .data[[LAT]] <= LAT_RANGE[2],
  .data[[LON]] >= LON_RANGE[1], .data[[LON]] <= LON_RANGE[2]
)

# Plot: reads only df and the constants above
# Simplified NYC land outlines (hand-digitized); water is the panel background.
nyc_geo <- dplyr::bind_rows(
  # New Jersey, west of the Hudson
  tibble::tibble(
    group = "nj",
    px    = c(-74.15, -74.15, -73.960, -73.980, -74.015, -74.034, -74.050,
              -74.085, -74.115, -74.15),
    py    = c(40.60,  40.83,  40.830,  40.800,  40.765,  40.725,  40.700,
              40.660,  40.630,  40.60)
  ),
  # Manhattan: east shore south to north, then west shore north to south
  tibble::tibble(
    group = "manhattan",
    px    = c(-73.971, -73.972, -73.975, -73.971, -73.965, -73.952, -73.940, -73.928,
              -73.934, -73.943,
              -73.955, -73.965, -73.973, -73.982, -73.991, -74.001, -74.010, -74.014, -73.971),
    py    = c(40.700, 40.725, 40.742, 40.758, 40.764, 40.788, 40.808, 40.830,
              40.830, 40.822,
              40.813, 40.800, 40.782, 40.764, 40.749, 40.732, 40.715, 40.703, 40.700)
  ),
  # Brooklyn and Queens, south of the East River
  tibble::tibble(
    group = "bq",
    px    = c(-74.030, -73.993, -73.975, -73.960, -73.938, -73.880, -73.800,
              -73.75,  -73.75,  -74.030),
    py    = c(40.700,  40.698,  40.684,  40.672,  40.665,  40.651,  40.636,
              40.628,  40.60,   40.60)
  )
)

plot_title <- "hexbin-map-geographic · r · ggplot2 · anyplot.ai"
title_size <- max(8L, round(12 * min(1.0, 67 / nchar(plot_title))))

# Hexagonal binning: pointy-top hexagons of equal size, HEX_BINS across the map width,
# points assigned to the nearest cell centre via axial coordinates with cube rounding
hex_r <- diff(LON_RANGE) / HEX_BINS / sqrt(3)
fq <- (sqrt(3) / 3 * df[[LON]] - df[[LAT]] / 3) / hex_r
fr <- (2 / 3 * df[[LAT]]) / hex_r
fs <- -fq - fr
rq <- round(fq); rr <- round(fr); rs <- round(fs)
dq <- abs(rq - fq); dr <- abs(rr - fr); ds <- abs(rs - fs)
rq <- ifelse(dq > dr & dq > ds, -rr - rs, rq)
rr <- ifelse(dq <= dr & dr > ds, -rq - rs, rr)
hex_counts <- tibble::tibble(q = rq, r = rr) |>
  dplyr::count(q, r, name = "count") |>
  dplyr::mutate(id = dplyr::row_number(),
                cx = hex_r * sqrt(3) * (q + r / 2),
                cy = hex_r * 1.5 * r)
# Densest cell: the annotation arrow points at it
hotspot <- hex_counts[which.max(hex_counts$count), ]
hex_angles <-pi / 180 * (30 + 60 * 0:5)
hex_cells <- hex_counts[rep(seq_len(nrow(hex_counts)), each = 6), ] |>
  dplyr::mutate(px = cx + hex_r * cos(rep(hex_angles, times = nrow(hex_counts))),
                py = cy + hex_r * sin(rep(hex_angles, times = nrow(hex_counts))))

p <- ggplot() +
  geom_polygon(
    data      = nyc_geo,
    aes(x = .data[["px"]], y = .data[["py"]], group = .data[["group"]]),
    fill      = MAP_LAND,
    color     = MAP_BORDER,
    linewidth = 0.30
  ) +
  geom_polygon(
    data      = hex_cells,
    aes(x = .data[["px"]], y = .data[["py"]], group = .data[["id"]], fill = .data[["count"]]),
    color     = PAGE_BG,
    linewidth = 0.10,
    alpha     = 0.88
  ) +
  annotate("segment",
    x = LABEL_LON, xend = hotspot$cx,
    y = LABEL_LAT - 0.002, yend = hotspot$cy,
    color = INK, linewidth = 0.45,
    arrow = arrow(length = unit(0.18, "cm"), type = "closed")
  ) +
  annotate("text",
    x = LABEL_LON, y = LABEL_LAT,
    label    = "Midtown hotspot",
    color    = INK,
    size     = 3.5,
    fontface = "italic",
    hjust    = 0,
    vjust    = 0
  ) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values  = SEQ_FIELDS$values,
    name    = "Pickup\nCount",
    labels  = scales::comma,
    guide   = guide_colorbar(barwidth = 0.8, barheight = 8)
  ) +
  scale_x_continuous(
    labels = function(x) sprintf("%.2f°W", -x),
    expand = expansion(mult = 0.0)
  ) +
  scale_y_continuous(
    labels = function(y) sprintf("%.2f°N", y),
    expand = expansion(mult = 0.0)
  ) +
  coord_fixed(
    ratio = 1,
    xlim  = LON_RANGE,
    ylim  = LAT_RANGE
  ) +
  labs(
    x     = "Longitude",
    y     = "Latitude",
    title = plot_title
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = MAP_WATER, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = title_size, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 9),
    legend.position   = "right",
    plot.margin       = margin(0.4, 0.4, 0.4, 0.4, "cm")
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

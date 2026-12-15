#' anyplot.ai
#' cartogram-area-distortion: Cartogram with Area Distortion by Data Value
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-15

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint sequential ramp for marks (coloured circles on the page), low -> high
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
STATE      <- "State"                          # role: label
LON        <- "Longitude"                      # role: x
LAT        <- "Latitude"                       # role: y
POPULATION <- "Population (millions)"          # role: size
GDP_PC     <- "GDP per capita (USD thousands)" # role: color
X_LAYOUT   <- "Layout longitude"               # role: x (Dorling position)
Y_LAYOUT   <- "Layout latitude"                # role: y (Dorling position)

# Constants: circle sizing shared by the layout and the plot
PANEL_W_IN <- 6.0   # panel width in inches, fixed so degrees convert to points exactly
MAX_SIZE   <- 19    # ggplot size (mm) of the largest circle
Y_RATIO    <- 1.3   # one degree of latitude is drawn 1.3 times as long as one of longitude
STROKE     <- 0.5   # circle outline width

# Data: 48 contiguous US states, approximate centroids, 2023 population and
# approximate GDP per capita (~2022); replace with your own table, for example
# df <- read.csv("regions.csv", check.names = FALSE)
df <- tibble::tibble(
  !!STATE := c(
    "CA", "TX", "FL", "NY", "PA", "IL", "OH", "GA", "NC", "MI",
    "NJ", "VA", "WA", "AZ", "TN", "MA", "IN", "MO", "MD", "WI",
    "CO", "MN", "SC", "AL", "LA", "KY", "OR", "OK", "CT", "UT",
    "IA", "NV", "AR", "MS", "KS", "NM", "NE", "ID", "WV", "ME",
    "NH", "MT", "RI", "DE", "SD", "ND", "VT", "WY"
  ),
  !!LON := c(
    -119.4,  -99.9,  -81.5,  -74.0,  -77.2,  -89.2,  -82.9,  -83.6,  -79.4,  -84.7,
     -74.4,  -78.7, -120.7, -111.7,  -86.7,  -71.4,  -86.3,  -92.3,  -76.6,  -89.5,
    -105.5,  -94.3,  -81.2,  -86.8,  -92.3,  -84.3, -122.1,  -97.5,  -72.7, -111.1,
     -93.5, -116.4,  -92.4,  -89.7,  -98.4, -106.0,  -99.9, -114.5,  -80.5,  -69.4,
     -71.6, -110.5,  -71.5,  -75.5, -100.2, -100.5,  -72.7, -107.6
  ),
  !!LAT := c(
    36.8, 31.1, 28.1, 42.2, 40.6, 40.6, 40.4, 32.2, 35.5, 43.3,
    40.1, 37.8, 47.4, 34.2, 35.9, 42.2, 40.0, 38.5, 39.0, 44.5,
    38.9, 46.4, 33.8, 32.8, 31.2, 37.5, 44.6, 35.6, 41.6, 39.4,
    42.0, 38.5, 35.0, 32.7, 38.5, 34.5, 41.5, 44.4, 38.9, 44.9,
    43.7, 47.0, 41.7, 39.0, 44.4, 47.5, 44.0, 43.1
  ),
  !!POPULATION := c(
    39.0, 30.5, 22.6, 19.6, 12.96, 12.6, 11.8, 10.9, 10.7, 10.0,
     9.3,  8.7,  7.8,  7.4,  7.1,  7.0,  6.8,  6.2,  6.2,  5.9,
     5.8,  5.7,  5.3,  5.1,  4.6,  4.5,  4.3,  4.0,  3.6,  3.4,
     3.2,  3.2,  3.0,  2.96, 2.94,  2.1,  2.0,  1.96, 1.78, 1.40,
     1.39, 1.12, 1.10, 1.02, 0.91, 0.78, 0.65, 0.58
  ),
  !!GDP_PC := c(
    78, 67, 58, 95, 62, 71, 57, 58, 64, 52,
    72, 66, 78, 60, 57, 89, 56, 57, 72, 60,
    70, 63, 55, 51, 54, 53, 63, 56, 80, 60,
    60, 64, 52, 47, 59, 51, 60, 54, 46, 55,
    70, 56, 67, 71, 56, 62, 64, 70
  )
)

# Dorling layout: circle area is proportional to population, so the radius (in degrees
# of longitude) follows the rendered point size; overlapping circles are pushed apart
# while a weak pull keeps each one near its true centroid
x_lim <- c(min(df[[LON]], na.rm = TRUE) - 8, max(df[[LON]], na.rm = TRUE) + 5.4)
pt_per_deg <- PANEL_W_IN * 72.27 / diff(x_lim)
size_mm    <- MAX_SIZE * sqrt(df[[POPULATION]] / max(df[[POPULATION]], na.rm = TRUE))
radius     <- (size_mm * 72.27 / 25.4 + STROKE * 96 / 25.4 / 2) / 2 / pt_per_deg + 0.12
px <- df[[LON]]
py <- df[[LAT]] * Y_RATIO
for (iter in 1:600) {
  dx <- outer(px, px, "-")
  dy <- outer(py, py, "-")
  dist <- sqrt(dx^2 + dy^2)
  gap <- outer(radius, radius, "+") - dist
  gap[gap < 0 | diag(nrow(df)) == 1] <- 0
  dist[dist == 0] <- 1e-9
  w <- outer(radius^2, radius^2, function(a, b) b / (a + b))
  px <- px + rowSums(gap * dx / dist * w) * 0.5
  py <- py + rowSums(gap * dy / dist * w) * 0.5
  px <- px + (df[[LON]] - px) * 0.01
  py <- py + (df[[LAT]] * Y_RATIO - py) * 0.01
}
df[[X_LAYOUT]] <- px
df[[Y_LAYOUT]] <- py / Y_RATIO


# Plot: reads only df and the constants above
# Label the most populous states (top half of the population range) for coverage
labeled <- df |> filter(.data[[POPULATION]] >= 5.5)

# Label colour follows the fill it sits on: white on dark fills, ink on light ones
ramp_fill <- scales::gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(
  scales::rescale(labeled[[GDP_PC]], from = range(df[[GDP_PC]], na.rm = TRUE))
)
fill_lum <- colSums(col2rgb(ramp_fill) * c(0.2126, 0.7152, 0.0722)) / 255
labeled$label_color <- ifelse(fill_lum > 0.45, "#1A1A17", "#FAF8F1")

plot_title <- "US States by Population · cartogram-area-distortion · r · ggplot2 · anyplot.ai"
title_size <- max(8L, round(12 * 67 / nchar(plot_title)))

# Map extent from the layout, with room for the reference inset in the lower left
lon_lo <- x_lim[1]
lon_hi <- x_lim[2]
lat_lo <- min(df[[Y_LAYOUT]] - radius / Y_RATIO) - 2.5
lat_hi <- max(df[[Y_LAYOUT]] + radius / Y_RATIO) + 1.5
inset_h <- 9.5

# Approximate outline of the contiguous United States (true, undistorted geography)
outline <- tibble::tibble(
  lon = c(-124.7, -123.0, -122.8, -95.2, -89.6, -84.5, -82.5, -82.4, -83.1, -79.0,
          -76.8, -75.0, -71.5, -70.0, -67.8, -67.0, -70.2, -70.8, -70.0, -71.5,
          -73.9, -74.0, -75.5, -75.9, -75.5, -77.0, -79.0, -80.9, -81.4, -80.0,
          -80.4, -81.2, -82.8, -82.7, -84.0, -85.4, -87.5, -89.4, -89.4, -91.0,
          -93.8, -95.0, -97.2, -97.4, -99.1, -99.5, -101.0, -102.4, -103.2, -104.5,
          -106.5, -108.2, -108.2, -111.0, -114.8, -117.1, -118.5, -120.6, -121.9,
          -122.5, -123.8, -124.4, -124.1, -124.1),
  lat = c(48.4, 48.3, 49.0, 49.0, 48.0, 46.5, 45.3, 43.0, 42.0, 42.8,
          43.6, 45.0, 45.0, 46.7, 47.1, 44.8, 43.6, 42.6, 41.8, 41.3,
          40.6, 39.7, 38.5, 37.0, 35.3, 34.6, 33.5, 32.0, 30.5, 27.0,
          25.2, 25.6, 27.8, 29.0, 30.0, 29.7, 30.3, 30.2, 29.0, 29.2,
          29.7, 29.2, 27.6, 25.9, 26.4, 27.5, 29.4, 29.8, 29.0, 29.7,
          31.8, 31.8, 31.3, 31.3, 32.5, 32.5, 34.0, 34.6, 36.6,
          37.8, 39.5, 40.4, 43.0, 46.2)
)

# Reference inset: the real outline with equal-size dots at the true centroids
ref_grob <- ggplotGrob(
  ggplot() +
    geom_polygon(
      data = outline, aes(x = lon, y = lat),
      fill = NA, color = INK_SOFT, linewidth = 0.3
    ) +
    geom_point(
      data = df, aes(x = .data[[LON]], y = .data[[LAT]]),
      fill = INK_MUTED, color = PAGE_BG,
      shape = 21, size = 1.4, stroke = 0.2, alpha = 0.85
    ) +
    coord_fixed(ratio = Y_RATIO) +
    labs(title = "Reference: true positions,\nequal-size dots") +
    theme_void(base_size = 8) +
    theme(
      plot.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.4),
      panel.background = element_rect(fill = ELEVATED_BG, color = NA),
      plot.title       = element_text(color = INK_SOFT, size = 8, hjust = 0.5,
                                      margin = margin(t = 3, b = 2)),
      plot.margin      = margin(2, 4, 4, 4, "pt")
    )
)

# Dorling cartogram: non-overlapping circles near their true positions, area proportional to population
p <- ggplot(df, aes(x = .data[[X_LAYOUT]], y = .data[[Y_LAYOUT]])) +
  annotation_custom(
    grob = ref_grob,
    xmin = lon_lo + 0.5, xmax = lon_lo + 22.5, ymin = lat_lo + 0.3, ymax = lat_lo + 0.3 + inset_h
  ) +
  geom_point(
    aes(size = .data[[POPULATION]], fill = .data[[GDP_PC]]),
    shape  = 21,
    color  = PAGE_BG,
    stroke = STROKE,
    alpha  = 0.9
  ) +
  geom_text(
    data     = labeled,
    aes(label = .data[[STATE]]),
    color    = labeled$label_color,
    size     = 2.8,
    fontface = "bold"
  ) +
  scale_size_area(
    max_size = MAX_SIZE,
    limits   = c(0, max(df[[POPULATION]], na.rm = TRUE)),
    breaks   = c(2, 5, 10, 20, 40)
  ) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    labels  = scales::label_number(suffix = "k")
  ) +
  guides(
    size = guide_legend(
      order = 1,
      override.aes = list(fill = INK_MUTED, color = PAGE_BG, alpha = 0.9)
    ),
    fill = guide_colourbar(order = 2)
  ) +
  coord_fixed(ratio = Y_RATIO, xlim = c(lon_lo, lon_hi), ylim = c(lat_lo, lat_hi), expand = FALSE) +
  labs(
    title = plot_title,
    x     = LON,
    y     = LAT,
    size  = "Population\n(millions)",
    fill  = "GDP per capita\n(USD thousands)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,    color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,    color = NA),
    panel.border      = element_blank(),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.widths      = unit(PANEL_W_IN, "in"),
    panel.heights     = unit(PANEL_W_IN * Y_RATIO * (lat_hi - lat_lo) / (lon_hi - lon_lo), "in"),
    axis.title        = element_text(color = INK,       size = 10),
    axis.text         = element_text(color = INK_SOFT,  size = 8),
    plot.title        = element_text(color = INK,       size = title_size,
                                     face = "bold",
                                     margin = margin(b = 10)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,  size = 8),
    legend.title      = element_text(color = INK,       size = 9),
    legend.key        = element_rect(fill = NA, color = NA),
    legend.position   = "right",
    plot.margin       = margin(t = 10, r = 10, b = 10, l = 10, unit = "pt")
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

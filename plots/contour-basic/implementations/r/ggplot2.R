#' anyplot.ai
#' contour-basic: Basic Contour Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
DIV_MID     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"  # Imprint diverging midpoint for fields

# Columns: set these to your table's column names
LONGITUDE <- "Longitude (°E)"  # role: x
LATITUDE  <- "Latitude (°N)"   # role: y
ANOMALY   <- "ΔT (°C)"         # role: z

# Data: ocean temperature anomaly on a 100x100 regular grid over 150-160 °E, 30-40 °N; replace with your own table, for example df <- read.csv("anomaly.csv", check.names = FALSE)
set.seed(42)
lon <- seq(150, 160, length.out = 100)
lat <- seq(30, 40, length.out = 100)
grid <- expand.grid(lon = lon, lat = lat)
gx <- (grid$lon - 155) * 0.6  # field coordinates, -3 to 3
gy <- (grid$lat - 35) * 0.6
df <- tibble::tibble(
  !!LONGITUDE := grid$lon,
  !!LATITUDE  := grid$lat,
  !!ANOMALY   := 2.8 * exp(-((gx - 1.2)^2 + (gy - 0.8)^2) / 1.5) +
                 1.6 * exp(-((gx + 1.5)^2 + (gy - 1.3)^2) / 2.0) -
                 2.2 * exp(-((gx - 0.3)^2 + (gy + 1.9)^2) / 1.2) -
                 1.5 * exp(-((gx + 1.8)^2 + (gy + 0.6)^2) / 1.8)
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[LONGITUDE]], y = .data[[LATITUDE]])) +
  geom_raster(aes(fill = .data[[ANOMALY]]), interpolate = TRUE) +
  geom_contour(aes(z = .data[[ANOMALY]]), color = INK, linewidth = 0.4, alpha = 0.7, bins = 12) +
  scale_fill_gradient2(
    low      = "#AE3030",
    mid      = DIV_MID,
    high     = "#4467A3",
    midpoint = 0
  ) +
  coord_fixed() +
  labs(
    title = "contour-basic · r · ggplot2 · anyplot.ai",
    x     = LONGITUDE,
    y     = LATITUDE,
    fill  = ANOMALY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    plot.margin       = margin(20, 20, 20, 20)
  )

# Save (square canvas: 6×6 in @ 400 dpi = 2400×2400 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

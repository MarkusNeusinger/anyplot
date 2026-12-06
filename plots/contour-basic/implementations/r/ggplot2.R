#' anyplot.ai
#' contour-basic: Basic Contour Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-25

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
LONGITUDE <- "Longitude"   # role: x
LATITUDE  <- "Latitude"    # role: y
ANOMALY   <- "ΔT (°C)"     # role: z

# Data: ocean temperature anomaly on a 60x60 regular grid; replace with your own table, for example df <- read.csv("anomaly.csv", check.names = FALSE)
set.seed(42)
axis_values <- seq(-3, 3, length.out = 60)
grid <- expand.grid(x = axis_values, y = axis_values)
df <- tibble::tibble(
  !!LONGITUDE := grid$x,
  !!LATITUDE  := grid$y,
  !!ANOMALY   := 2.8 * exp(-((grid$x - 1.2)^2 + (grid$y - 0.8)^2) / 1.5) +
                 1.6 * exp(-((grid$x + 1.5)^2 + (grid$y - 1.3)^2) / 2.0) -
                 2.2 * exp(-((grid$x - 0.3)^2 + (grid$y + 1.9)^2) / 1.2) -
                 1.5 * exp(-((grid$x + 1.8)^2 + (grid$y + 0.6)^2) / 1.8)
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[LONGITUDE]], y = .data[[LATITUDE]])) +
  geom_tile(aes(fill = .data[[ANOMALY]])) +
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

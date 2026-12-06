#' anyplot.ai
#' scatter-color-mapped: Color-Mapped Scatter Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
GRID_MINOR  <- alpha(INK, 0.05)

# Imprint continuous ramp for colored marks (style guide, "Continuous Data")
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names -------------------------
LONGITUDE   <- "Longitude (°)"        # role: x
LATITUDE    <- "Latitude (°)"         # role: y
TEMPERATURE <- "Temperature (°C)"     # role: color

# Data: replace this block with your own table, for example df <- read.csv("stations.csv", check.names = FALSE)
# Weather-station network: temperature rises toward the south and varies with
# elevation-like noise, giving the color channel a real spatial signal.
set.seed(42)
n_stations <- 320
longitude <- runif(n_stations, -9, 9)
latitude <- runif(n_stations, 36, 54)
temperature_c <- 26 - 0.55 * (latitude - 36) + rnorm(n_stations, 0, 2.2)

df <- tibble::tibble(
  !!LONGITUDE   := longitude,
  !!LATITUDE    := latitude,
  !!TEMPERATURE := temperature_c
)

# Plot: reads only df and the constants above ----------------------------
title_text <- "Weather Station Temperatures · scatter-color-mapped · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(title_text)))
subtitle_text <- "Stations warm up steadily from north to south across the network"

p <- ggplot(df, aes(x = .data[[LONGITUDE]], y = .data[[LATITUDE]], fill = .data[[TEMPERATURE]])) +
  geom_point(shape = 21, size = 2.8, alpha = 0.75, stroke = 0.25, color = INK_SOFT) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values = SEQ_MARKS$values,
    guide = guide_colorbar(
      barwidth = 0.6, barheight = 8, ticks.colour = INK, frame.colour = INK_SOFT
    )
  ) +
  labs(
    title = title_text,
    subtitle = subtitle_text,
    x = LONGITUDE,
    y = LATITUDE,
    fill = TEMPERATURE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

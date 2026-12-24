#' anyplot.ai
#' ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
BRAND    <- "#009E73"  # Imprint palette position 1, the single line colour

# Constants
RIDGE_RISE <- 0.3# the highest peak rises this share of the north-south extent

# Columns: set these to your table's column names
X_KM      <- "Distance east (km)"   # role: x_km
Y_KM      <- "Distance north (km)"  # role: y_km
ELEVATION <- "Elevation (m)"        # role: elevation_m

# Data: replace this block with your own table, for example df <- read.csv("terrain.csv", check.names = FALSE)
set.seed(42)
grid <- expand.grid(x = seq(0, 80, length.out = 320), y = seq(0, 30, length.out = 72))
peaks <- data.frame(
  px = c(31, 46, 58, 19, 53, 41),
  py = c(14, 18, 11, 17, 22, 10),
  h  = c(1650, 1320, 980, 760, 520, -450),
  s  = c(4.2, 3.8, 3.4, 3.8, 3.0, 2.6)
)
relief <- Reduce(`+`, lapply(seq_len(nrow(peaks)), function(i) {
  peaks$h[i] * exp(-((grid$x - peaks$px[i])^2 + (grid$y - peaks$py[i])^2) / (2 * peaks$s[i]^2))
}))
waves <- data.frame(fx = runif(8, 0.15, 0.6), fy = runif(8, 0.15, 0.6), phase = runif(8, 0, 2 * pi))
noise <- Reduce(`+`, lapply(seq_len(nrow(waves)), function(i) {
  sin(waves$fx[i] * grid$x + waves$fy[i] * grid$y + waves$phase[i]) / sqrt(i)
}))
shore <- ((grid$x - 40) / 35)^2 + ((grid$y - 15) / 13)^2
elevation <- relief + 70 * noise + 420 - 620 * shore^1.5
basin <- ((grid$x - 41) / 5)^2 + ((grid$y - 10) / 3)^2 < 1
lake_level <- quantile(elevation[basin], 0.35)
elevation[basin & elevation < lake_level] <- lake_level
elevation[elevation <= 0] <- NA
df <- tibble::tibble(
  !!X_KM      := grid$x,
  !!Y_KM      := grid$y,
  !!ELEVATION := round(elevation)
)

# Plot: reads only df and the constants above
north_span <- diff(range(df[[Y_KM]], na.rm = TRUE))
peak_km <- max(df[[ELEVATION]], na.rm = TRUE) / 1000
exaggeration <- max(0.5, round(2 * RIDGE_RISE * north_span / peak_km) / 2)
land_x <- range(df[[X_KM]][!is.na(df[[ELEVATION]])])

ridges <- df |>
  mutate(
    profile = factor(.data[[Y_KM]], levels = sort(unique(.data[[Y_KM]]), decreasing = TRUE)),
    top     = .data[[Y_KM]] + .data[[ELEVATION]] / 1000 * exaggeration
  ) |>
  arrange(profile, .data[[X_KM]])

plot_title <- "Tea Highlands · ridgeline-terrain-map · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot(ridges, aes(x = .data[[X_KM]], ymin = .data[[Y_KM]], ymax = top, group = profile)) +
  geom_ribbon(fill = PAGE_BG, colour = BRAND, linewidth = 0.4, outline.type = "upper") +
  coord_fixed(ratio = 1, xlim = land_x, expand = FALSE, clip = "off") +
  labs(
    title    = plot_title,
    subtitle = "Invented landscape: the tea-growing hills of a fictional island, with an irrigation reservoir",
    caption  = sprintf(
      "Vertical exaggeration %s×: 1 km of height is drawn %s times as long as 1 km west to east",
      format(exaggeration), format(exaggeration)
    )
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    plot.title      = element_text(colour = INK, size = title_size, face = "bold", hjust = 0.5,
                                   margin = margin(b = 4)),
    plot.subtitle   = element_text(colour = INK_SOFT, size = 9, hjust = 0.5, margin = margin(b = 10)),
    plot.caption    = element_text(colour = INK_SOFT, size = 8, hjust = 0.5, margin = margin(t = 10)),
    plot.margin     = margin(16, 24, 14, 24)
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

#' anyplot.ai
#' contour-filled: Filled Contour Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
DIV_MID     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"

# Columns: set these to your table's column names
X_COORD <- "X Coordinate (km)"  # role: x
Y_COORD <- "Y Coordinate (km)"  # role: y
ELEVATION <- "Elevation (m)"    # role: z

# Data: replace this block with your own table, for example df <- read.csv("field.csv", check.names = FALSE)
# Classic "peaks" surface: two Gaussian peaks and a saddle-shaped valley,
# a smooth 2D scalar field with a natural zero midpoint (peak vs. valley).
set.seed(42)
peaks <- function(x, y) {
  3 * (1 - x)^2 * exp(-(x^2) - (y + 1)^2) -
    10 * (x / 5 - x^3 - y^5) * exp(-x^2 - y^2) -
    1 / 3 * exp(-(x + 1)^2 - y^2)
}
grid_axis <- seq(-3, 3, length.out = 80)
grid <- expand.grid(x = grid_axis, y = grid_axis)
df <- tibble::tibble(
  !!X_COORD := grid$x,
  !!Y_COORD := grid$y,
  !!ELEVATION := peaks(grid$x, grid$y)
)

# Plot: reads only df and the constants above
# imprint_div (diverging): matte red -> page-colored midpoint -> blue, centered on 0 m
level_breaks <- pretty(range(df[[ELEVATION]], na.rm = TRUE), n = 12)
band_mid <- head(level_breaks, -1) + diff(level_breaks) / 2
half_range <- max(abs(level_breaks))
div_ramp <- scales::pal_gradient_n(c("#AE3030", DIV_MID, "#4467A3"))
band_colors <- div_ramp(0.5 + band_mid / (2 * half_range))

# Refine the regular grid to 400 x 400 by cubic spline interpolation (x, then y),
# so band edges and isolines are smooth curves; fills and lines share this grid
x_axis <- sort(unique(df[[X_COORD]]))
y_axis <- sort(unique(df[[Y_COORD]]))
z_grid <- tapply(df[[ELEVATION]], list(df[[X_COORD]], df[[Y_COORD]]), mean)
x_fine <- seq(min(x_axis), max(x_axis), length.out = 400)
y_fine <- seq(min(y_axis), max(y_axis), length.out = 400)
if (anyNA(z_grid) || length(x_axis) < 4 || length(y_axis) < 4) {
  df_fine <- df  # not a complete regular grid: nothing to spline
} else {
  z_x <- apply(z_grid, 2, function(v) spline(x_axis, v, xout = x_fine)$y)
  z_fine <- t(apply(z_x, 1, function(v) spline(y_axis, v, xout = y_fine)$y))
  fine <- expand.grid(x = x_fine, y = y_fine)
  df_fine <- tibble::tibble(
    !!X_COORD := fine$x,
    !!Y_COORD := fine$y,
    !!ELEVATION := as.vector(z_fine)
  )
}

# Call out the primary peak and valley
peak_row   <- df[which.max(df[[ELEVATION]]), ]
valley_row <- df[which.min(df[[ELEVATION]]), ]
# Offset labels toward the plot center so they stay inside the data's extent
y_mid <- mean(range(df[[Y_COORD]]))
peak_label_y   <- peak_row[[Y_COORD]] - sign(peak_row[[Y_COORD]] - y_mid) * 0.45
valley_label_y <- valley_row[[Y_COORD]] - sign(valley_row[[Y_COORD]] - y_mid) * 0.45

p <- ggplot(df_fine, aes(.data[[X_COORD]], .data[[Y_COORD]], z = .data[[ELEVATION]])) +
  geom_contour_filled(breaks = level_breaks) +
  geom_contour(breaks = level_breaks, color = INK_SOFT, linewidth = 0.25, alpha = 0.5) +
  geom_point(
    data = dplyr::bind_rows(peak_row, valley_row),
    aes(.data[[X_COORD]], .data[[Y_COORD]]),
    inherit.aes = FALSE, shape = 21, size = 2.2, stroke = 0.6,
    color = INK, fill = PAGE_BG
  ) +
  annotate("label", x = peak_row[[X_COORD]], y = peak_label_y, label = "Peak",
           color = INK, fill = PAGE_BG, border.colour = INK_SOFT, linewidth = 0.2,
           linetype = 1, size = 2.8, fontface = "bold",
           label.padding = unit(0.15, "lines"), label.r = unit(0, "lines")) +
  annotate("label", x = valley_row[[X_COORD]], y = valley_label_y, label = "Valley",
           color = INK, fill = PAGE_BG, border.colour = INK_SOFT, linewidth = 0.2,
           linetype = 1, size = 2.8, fontface = "bold",
           label.padding = unit(0.15, "lines"), label.r = unit(0, "lines")) +
  scale_fill_manual(
    values = band_colors,
    guide = guide_legend(reverse = TRUE, title = ELEVATION)
  ) +
  labs(
    title = "contour-filled · r · ggplot2 · anyplot.ai",
    x = X_COORD,
    y = Y_COORD
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background     = element_rect(fill = PAGE_BG, color = NA),
    panel.grid           = element_blank(),
    panel.border         = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.25),
    axis.title           = element_text(color = INK, size = 10),
    axis.text            = element_text(color = INK_SOFT, size = 8),
    axis.ticks           = element_blank(),
    plot.title           = element_text(color = INK, size = 12),
    legend.background    = element_rect(fill = PAGE_BG, color = NA),
    legend.text          = element_text(color = INK_SOFT, size = 8),
    legend.title         = element_text(color = INK, size = 10),
    legend.key           = element_rect(fill = PAGE_BG, color = NA),
    legend.key.size      = unit(0.35, "cm"),
    legend.key.spacing.y = unit(1, "pt")
  )

# Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

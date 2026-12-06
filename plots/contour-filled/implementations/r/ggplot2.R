#' anyplot.ai
#' contour-filled: Filled Contour Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-04

library(ggplot2)
library(ragg)

set.seed(42)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
DIV_MID     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"

# --- Columns -----------------------------------------------------------------
X_COORD   <- "X Coordinate (km)"  # role: x
Y_COORD   <- "Y Coordinate (km)"  # role: y
ELEVATION <- "Elevation (m)"      # role: z

# Classic "peaks" surface: two Gaussian peaks and a saddle-shaped valley
peaks <- function(x, y) {
  3 * (1 - x)^2 * exp(-(x^2) - (y + 1)^2) -
    10 * (x / 5 - x^3 - y^5) * exp(-x^2 - y^2) -
    1 / 3 * exp(-(x + 1)^2 - y^2)
}

# Data: replace this block with your own grid, for example df <- read.csv("terrain.csv", check.names = FALSE)
set.seed(42)
grid_axis <- seq(-3, 3, length.out = 80)
grid <- expand.grid(x = grid_axis, y = grid_axis)
df <- tibble::tibble(
  !!X_COORD   := grid$x,
  !!Y_COORD   := grid$y,
  !!ELEVATION := peaks(grid$x, grid$y)
)

# Plot: reads only df and the constants above
# imprint_div (diverging): matte-red -> theme-adaptive midpoint -> blue,
# used because the surface has a meaningful zero midpoint (valley vs. peak).
level_breaks <- pretty(range(df[[ELEVATION]], na.rm = TRUE), n = 12)
band_colors <- colorRampPalette(c("#AE3030", DIV_MID, "#4467A3"))(length(level_breaks) - 1)

# --- Storytelling: call out the primary peak and valley -------------------
peak_row   <- df[which.max(df[[ELEVATION]]), ]
valley_row <- df[which.min(df[[ELEVATION]]), ]
# Offset labels toward the plot center so they stay inside the domain.
label_shift <- 0.07 * diff(range(df[[Y_COORD]]))
peak_label_y   <- peak_row[[Y_COORD]] - sign(peak_row[[Y_COORD]]) * label_shift
valley_label_y <- valley_row[[Y_COORD]] - sign(valley_row[[Y_COORD]]) * label_shift

p <- ggplot(df, aes(x = .data[[X_COORD]], y = .data[[Y_COORD]], z = .data[[ELEVATION]])) +
  geom_contour_filled(breaks = level_breaks) +
  geom_contour(breaks = level_breaks, color = INK_SOFT, linewidth = 0.25, alpha = 0.5) +
  geom_point(
    data = rbind(peak_row, valley_row),
    aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
    inherit.aes = FALSE, shape = 21, size = 3.5, stroke = 1,
    color = INK, fill = PAGE_BG
  ) +
  annotate("text", x = peak_row[[X_COORD]], y = peak_label_y, label = "Peak",
           color = INK, size = 2.8, fontface = "bold") +
  annotate("text", x = valley_row[[X_COORD]], y = valley_label_y, label = "Valley",
           color = INK, size = 2.8, fontface = "bold") +
  scale_fill_manual(
    values = band_colors,
    guide = guide_legend(reverse = TRUE, title = ELEVATION)
  ) +
  coord_fixed(ratio = 1) +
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

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' contour-density: Density Contour Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)
library(scales)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint continuous ramp for filled fields, with its own stops per theme
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# --- Columns: set these to your table's column names ----------------------
ERUPTION_DURATION <- "Eruption Duration (min)"           # role: x
WAITING_TIME      <- "Waiting Time to Next Eruption (min)"  # role: y

# Data
set.seed(42)
# Old Faithful geyser: eruption duration vs. waiting time until the next
# eruption. The bivariate distribution is famously bimodal, which makes it a
# clean showcase for density contours (a short wait follows a short eruption,
# a long wait a long one).
df <- tibble::tibble(
  !!ERUPTION_DURATION := faithful$eruptions,
  !!WAITING_TIME      := faithful$waiting
)

# Plot
# stat_density_2d evaluates its KDE grid exactly over the trained scale range,
# so a point at the min/max of that range leaves no room for its contour to
# close. Padding the scale limits by 25% of the data range lets the outermost
# bands close as round shapes; coord_cartesian then shows a window about 8%
# beyond the data, so the clusters keep their size in the frame.
x_rng <- range(df[[ERUPTION_DURATION]])
y_rng <- range(df[[WAITING_TIME]])
x_pad <- diff(x_rng) * 0.25
y_pad <- diff(y_rng) * 0.25
x_view <- c(x_rng[1] - diff(x_rng) * 0.08, x_rng[2] + diff(x_rng) * 0.08)
y_view <- c(y_rng[1] - diff(y_rng) * 0.08, y_rng[2] + diff(y_rng) * 0.08)
x_view <- x_view + c(-1, 1) * diff(x_view) * 0.02
y_view <- y_view + c(-1, 1) * diff(y_view) * 0.02

p <- ggplot(df, aes(x = .data[[ERUPTION_DURATION]], y = .data[[WAITING_TIME]])) +
  stat_density_2d(
    aes(fill = after_stat(level)),
    geom        = "polygon",
    color       = NA,
    contour_var = "density",
    n           = 300,
    bins        = 8
  ) +
  geom_point(color = INK, size = 1.0, alpha = 0.25) +
  scale_fill_gradientn(colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values, name = "Density") +
  scale_x_continuous(limits = c(x_rng[1] - x_pad, x_rng[2] + x_pad), expand = expansion(mult = 0)) +
  scale_y_continuous(limits = c(y_rng[1] - y_pad, y_rng[2] + y_pad), expand = expansion(mult = 0)) +
  coord_cartesian(xlim = x_view, ylim = y_view, expand = FALSE) +
  labs(
    title    = "Old Faithful Eruptions · contour-density · r · ggplot2 · anyplot.ai",
    subtitle = "Two eruption modes: a short wait follows a short eruption, a long wait a long one",
    x        = ERUPTION_DURATION,
    y        = WAITING_TIME
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.4),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.background = element_blank(),
    legend.key        = element_blank()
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

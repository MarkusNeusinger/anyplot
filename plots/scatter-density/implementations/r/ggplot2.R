#' anyplot.ai
#' scatter-density: Scatter Plot Colored by Point Density
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(MASS, include.only = c("kde2d", "bandwidth.nrd"))
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
GRID_MINOR  <- alpha(INK, 0.05)

# Imprint sequential ramp for marks (style guide, "Continuous Data")
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Constants
KDE_GRID <- 300  # grid nodes per axis for the kernel density estimate

# Columns: set these to your table's column names
MEASURED  <- "Ground-measured irradiance (kWh/m² per day)"   # role: x
ESTIMATED <- "Satellite-estimated irradiance (kWh/m² per day)"  # role: y

# Data: replace this block with your own table, for example df <- read.csv("irradiance.csv", check.names = FALSE)
set.seed(42)
n_days   <- 3600
measured <- 7.4 * rbeta(n_days, 3.2, 1.5)
cloud_misread <- runif(n_days) < 0.07
error_sd <- ifelse(cloud_misread, 1.1, 0.12 + 0.04 * measured)
df <- tibble::tibble(
  !!MEASURED  := round(measured, 2),
  !!ESTIMATED := round(pmax(0.05, 0.15 + 0.98 * measured + rnorm(n_days, sd = error_sd)), 2)
)

# Plot: reads only df and the constants above
# 2-D KDE on axes scaled by their bandwidth, read off at each point's nearest grid node
complete <- !is.na(df[[MEASURED]]) & !is.na(df[[ESTIMATED]])
xs <- df[[MEASURED]][complete]
ys <- df[[ESTIMATED]][complete]
kde <- kde2d(xs, ys, h = c(bandwidth.nrd(xs), bandwidth.nrd(ys)), n = KDE_GRID)
ix <- findInterval(xs, kde$x, all.inside = TRUE)
iy <- findInterval(ys, kde$y, all.inside = TRUE)
density <- rep(NA_real_, nrow(df))
density[complete] <- kde$z[cbind(ix, iy)]

df <- df |>
  mutate(density = density / max(density, na.rm = TRUE)) |>
  arrange(density)  # sparse points first, so dense ones are drawn on top

axis_range <- range(c(df[[MEASURED]], df[[ESTIMATED]]), na.rm = TRUE)
axis_pad   <- diff(axis_range) * 0.03
limits     <- c(axis_range[1] - axis_pad, axis_range[2] + axis_pad)
label_at   <- limits[1] + diff(limits) * 0.90

title <- "scatter-density · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[MEASURED]], y = .data[[ESTIMATED]])) +
  geom_abline(slope = 1, intercept = 0, color = INK_SOFT, linewidth = 0.5, linetype = "dashed") +
  annotate("text", x = label_at, y = label_at, label = "1:1 line", angle = 45,
           vjust = -0.6, size = 3, color = INK_SOFT) +
  geom_point(aes(color = density), size = 0.9, stroke = 0, na.rm = TRUE) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
    limits = c(0, 1), breaks = seq(0, 1, 0.25),
    name = "Point density\n(KDE, share of peak)"
  ) +
  coord_equal(xlim = limits, ylim = limits, expand = FALSE) +
  labs(x = MEASURED, y = ESTIMATED, title = title) +
  guides(color = guide_colourbar(barheight = unit(32, "mm"), barwidth = unit(3.5, "mm"))) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title      = element_text(color = INK, size = 9),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.margin     = margin(6, 6, 6, 6),
    legend.position   = "inside",
    legend.position.inside = c(0.02, 0.98),
    legend.justification   = c(0, 1),
    plot.title.position    = "plot",
    plot.margin       = margin(12, 14, 10, 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' polar-scatter: Polar Scatter Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", # 1 — brand green
  "#C475FD", # 2 — lavender
  "#4467A3", # 3 — blue
  "#BD8233", # 4 — ochre
  "#AE3030", # 5 — matte red
  "#2ABCCD", # 6 — cyan
  "#954477", # 7 — rose
  "#99B314"  # 8 — lime
)

# Columns: set these to your table's column names
DIRECTION <- "Wind direction (°)"  # role: theta
SPEED     <- "Wind Speed (m/s)"    # role: radius
PERIOD    <- "Time of Day"         # role: category

# Data: replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
set.seed(42)
periods    <- c("Morning", "Afternoon", "Evening", "Night")
n_per      <- c(40, 35, 35, 20)
dir_mean   <- c(50, 210, 170, 300)  # prevailing bearing per period, degrees
dir_sd     <- c(20, 25, 30, 35)
speed_mean <- c(9, 15, 11, 6)       # m/s
speed_sd   <- c(2, 3, 2.5, 1.5)
n_total    <- sum(n_per)

df <- tibble::tibble(
  !!DIRECTION := rnorm(n_total, rep(dir_mean, times = n_per), rep(dir_sd, times = n_per)) %% 360,
  !!SPEED     := pmax(rnorm(n_total, rep(speed_mean, times = n_per), rep(speed_sd, times = n_per)), 0.5),
  !!PERIOD    := factor(rep(periods, times = n_per), levels = periods)
)

# Plot: reads only df and the constants above
grid_major <- scales::alpha(INK, 0.15)
grid_minor <- scales::alpha(INK, 0.08)

anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = grid_major, linewidth = 0.3),
    panel.grid.minor  = element_line(color = grid_minor, linewidth = 0.15),
    axis.ticks        = element_blank(),
    axis.title.x      = element_blank(),
    axis.title.y      = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_text(color = INK_SOFT, size = 8, margin = margin(r = 8)),
    plot.title        = element_text(color = INK, size = 11, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "bottom",
    legend.direction  = "horizontal"
  )


# Outermost ring: the next multiple of 5 m/s above the fastest observation
radius_max <- ceiling(max(df[[SPEED]], na.rm = TRUE) / 5) * 5

p <- ggplot(df, aes(x = .data[[DIRECTION]], y = .data[[SPEED]], fill = .data[[PERIOD]])) +
  geom_point(shape = 21, size = 3.0, stroke = 0.4, color = PAGE_BG, alpha = 0.75) +
  scale_x_continuous(
    limits = c(0, 360),
    breaks = seq(0, 315, by = 45),
    labels = c("0° N", "45° NE", "90° E", "135° SE", "180° S", "225° SW", "270° W", "315° NW"),
    expand = c(0, 0)
  ) +
  scale_y_continuous(
    limits = c(0, radius_max),
    breaks = seq(0, radius_max, by = 5),
    expand = c(0, 0)
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  coord_radial(theta = "x", start = 0, end = 2 * pi, expand = FALSE, r.axis.inside = FALSE) +
  labs(
    title = "Wind Observations · polar-scatter · r · ggplot2 · anyplot.ai",
    subtitle = "Each time of day carries a distinct prevailing wind direction and speed band",
    y = SPEED,
    fill = PERIOD
  ) +
  guides(fill = guide_legend(nrow = 1, title.position = "left")) +
  anyplot_theme

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

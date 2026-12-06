#' anyplot.ai
#' heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME      <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG    <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK        <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT   <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID       <- alpha(INK, 0.15)

# Imprint sequential ramp for colored cells that fill the plot (fields)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
HOUR   <- "Hour of day"   # role: angular
DAY    <- "Day of week"   # role: radial
VISITS <- "Visits/hr"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("traffic.csv", check.names = FALSE)
# Hourly website visits: angular = hour of day (wraps), radial = day of week (Monday innermost).
set.seed(42)
days <- c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
grid <- expand.grid(day = days, hour = 0:23, stringsAsFactors = FALSE)
baseline <- ifelse(
  grid$day %in% c("Sat", "Sun"),
  20 + 70 * exp(-(grid$hour - 14)^2 / 30),
  40 + 90 * exp(-(grid$hour - 8)^2 / 6) + 100 * exp(-(grid$hour - 18)^2 / 8)
)
df <- tibble::tibble(
  !!HOUR   := grid$hour,
  !!DAY    := grid$day,
  !!VISITS := pmax(0, baseline + rnorm(nrow(grid), mean = 0, sd = 8))
)

# Plot: reads only df and the constants above
# Tiles are offset by +0.5h so cell edges land on whole hours; the radial axis
# leaves a hole below the first ring so rings read outward from a center gap.
day_levels <- unique(df[[DAY]])
n_rings    <- length(day_levels)
n_hours    <- max(df[[HOUR]]) + 1
tick_hours <- seq(0, n_hours - 1, by = n_hours / 4)
tick_names <- ifelse(tick_hours %% 12 == 0, 12, tick_hours %% 12)
tick_names <- paste0(tick_names, ifelse(tick_hours %% 24 < 12, "am", "pm"))
df$ring    <- match(df[[DAY]], day_levels)

p <- ggplot(df, aes(x = .data[[HOUR]] + 0.5, y = ring, fill = .data[[VISITS]])) +
  geom_tile(width = 1, height = 1, color = PAGE_BG, linewidth = 0.2) +
  coord_polar(theta = "x") +
  scale_x_continuous(
    limits = c(0, n_hours), expand = c(0, 0),
    breaks = tick_hours, labels = tick_names
  ) +
  scale_y_continuous(
    limits = c(-1.5, n_rings + 0.5), expand = c(0, 0),
    breaks = seq_len(n_rings), labels = day_levels
  ) +
  scale_fill_gradientn(colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values, name = VISITS) +
  labs(
    title    = "Hourly Website Traffic · heatmap-polar · r · ggplot2 · anyplot.ai",
    subtitle = paste0(HOUR, " (angular) · ", DAY, " (radial)")
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_blank(),
    axis.ticks        = element_blank(),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_text(color = INK, size = 8, face = "bold"),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8, hjust = 0.5),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.background = element_rect(fill = PAGE_BG, color = NA)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

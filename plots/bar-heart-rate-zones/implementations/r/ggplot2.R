#' anyplot.ai
#' bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-14

library(ggplot2)
library(ragg)

# Theme tokens
THEME      <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG    <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK        <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT   <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID       <- alpha(INK, 0.15)

# Zone colors, Z1 to Z5 — semantic Imprint palette mapping (conventional HR zone hues):
# Z1 recovery grey (#6B6A63), Z2 endurance blue, Z3 aerobic brand green,
# Z4 threshold ochre (nearest Imprint hue to orange), Z5 maximum matte red
ZONE_COLORS <- c("#6B6A63", "#4467A3", "#009E73", "#BD8233", "#AE3030")

# Columns: set these to your table's column names
ZONE      <- "Zone"             # role: zone
ZONE_NAME <- "Zone name"        # a descriptive name per zone
MINUTES   <- "Time (minutes)"   # role: minutes
HR_LOW    <- "Lower bound (bpm)"  # role: hr_low
HR_HIGH   <- "Upper bound (bpm)"  # role: hr_high

# Data: replace this block with your own table, for example df <- read.csv("zones.csv", check.names = FALSE)
df <- tibble::tibble(
  !!ZONE      := c("Z1", "Z2", "Z3", "Z4", "Z5"),
  !!ZONE_NAME := c("Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"),
  !!MINUTES   := c(8, 22, 15, 12, 3),
  !!HR_LOW    := c(100, 120, 140, 155, 170),
  !!HR_HIGH   := c(119, 139, 154, 169, 185)
)

# Plot: reads only df and the constants above
n_zones <- nrow(df)
df[[ZONE]] <- factor(df[[ZONE]], levels = unique(df[[ZONE]]))
# Intensity alpha: de-emphasise low zones, fully saturate high zones
intensity <- seq(0.7, 1, length.out = n_zones)
zone_colors <- setNames(rep_len(ZONE_COLORS, n_zones), levels(df[[ZONE]]))
# x-axis labels: zone code + name + bpm range
x_labels <- setNames(
  paste0(df[[ZONE]], " – ", df[[ZONE_NAME]], "\n", df[[HR_LOW]], "–", df[[HR_HIGH]], " bpm"),
  levels(df[[ZONE]])
)

p <- ggplot(df, aes(x = .data[[ZONE]], y = .data[[MINUTES]], fill = .data[[ZONE]])) +
  geom_col(aes(alpha = I(intensity[as.integer(.data[[ZONE]])])), width = 0.62) +
  geom_text(
    aes(label = paste0(.data[[MINUTES]], " min")),
    vjust    = -0.6,
    color    = INK,
    size     = 3.5,
    fontface = "bold"
  ) +
  scale_fill_manual(values = zone_colors, guide = "none") +
  scale_x_discrete(labels = x_labels) +
  scale_y_continuous(
    expand = expansion(mult = c(0, 0.20)),
    labels = function(x) paste0(x, " min")
  ) +
  labs(
    title = "60-Minute Tempo Run · bar-heart-rate-zones · r · ggplot2 · anyplot.ai",
    x     = NULL,
    y     = MINUTES
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.border       = element_blank(),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor.y = element_blank(),
    axis.title.y       = element_text(color = INK, size = 10),
    axis.text.x        = element_text(color = INK_SOFT, size = 8, lineheight = 1.3),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, margin = margin(b = 12)),
    plot.margin        = margin(16, 20, 16, 16)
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

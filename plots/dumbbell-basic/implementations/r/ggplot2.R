#' anyplot.ai
#' dumbbell-basic: Basic Dumbbell Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.12)

# Imprint palette (hybrid-v3 sort order)
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green → Before score
  "#C475FD",  # 2 — lavender    → After score
  "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
FIELD   <- "Field"                # role: category
WITHOUT <- "Without irrigation"   # role: start_value
WITH    <- "With irrigation"      # role: end_value

# Data: grain yield (t/ha) of ten test fields in a dry summer, without and with irrigation
set.seed(42)
df <- tibble::tibble(
  !!FIELD   := c("Sandy Ridge", "Stony Hill", "Dry Terrace", "Lower Plain", "Hawthorn Flat",
                 "Mill Field", "Birch Slope", "Clay Bottom", "Wet Meadow North", "Wet Meadow South"),
  !!WITHOUT := c(3.6, 4.7, 5.6, 6.3, 7.0, 7.7, 8.4, 8.9, 9.4, 9.6),
  !!WITH    := c(8.5, 8.9, 9.2, 9.3, 9.4, 9.5, 9.6, 9.6, 9.7, 9.7)
)

# Plot: reads only df and the constants above
# Largest gain on top: the factor's first level sits at the bottom of the y axis
change <- round(df[[WITH]] - df[[WITHOUT]], 1)
df <- df[order(change), ]
change <- change[order(change)]
df[[FIELD]] <- factor(df[[FIELD]], levels = df[[FIELD]])

# Gain label beside the irrigated dot: right of it for a gain, left of it for a loss
falls <- !is.na(change) & change < 0
labels_df <- data.frame(
  field = df[[FIELD]],
  x     = df[[WITH]],
  text  = paste0(ifelse(falls, "\u2212", "+"), sprintf("%.1f", abs(change)), " t/ha"),
  hjust = ifelse(falls, 1, 0)
)

# Round ticks from below the lowest dot to above the highest dot
rng  <- range(df[[WITHOUT]], df[[WITH]], na.rm = TRUE)
span <- max(diff(rng), 1)
step <- diff(pretty(mean(rng) + c(-1, 1) * span / 2, n = 7))[1]
lo   <- (ceiling(rng[1] / step) - 1) * step
hi   <- (floor(rng[2] / step) + 1) * step
gap  <- 0.02 * (hi - lo)
labels_df$x <- labels_df$x + ifelse(falls, -gap, gap)
room_left  <- if (any(falls, na.rm = TRUE)) 0.14 * (hi - lo) else 0
room_right <- 0.14 * (hi - lo)

p <- ggplot(df) +
  geom_segment(
    aes(x = .data[[WITHOUT]], xend = .data[[WITH]],
        y = .data[[FIELD]], yend = .data[[FIELD]]),
    color     = INK_SOFT,
    linewidth = 0.7,
    alpha     = 0.5
  ) +
  geom_point(
    aes(x = .data[[WITHOUT]], y = .data[[FIELD]], color = WITHOUT),
    size = 3.5
  ) +
  geom_point(
    aes(x = .data[[WITH]], y = .data[[FIELD]], color = WITH),
    size = 3.5
  ) +
  geom_label(
    data = labels_df,
    aes(x = x, y = field, label = text, hjust = hjust),
    fill = PAGE_BG, color = INK, size = 3.2,
    border.colour = NA, label.padding = unit(0.15, "lines")
  ) +
  scale_color_manual(
    values = IMPRINT_PALETTE,
    limits = c(WITHOUT, WITH),
    name   = NULL
  ) +
  scale_x_continuous(
    limits = c(lo - room_left, hi + room_right),
    breaks = seq(lo, hi, by = step),
    expand = expansion(mult = 0)
  ) +
  labs(
    x     = "Grain yield (t/ha)",
    y     = NULL,
    title = "Grain Yield on Ten Test Fields · dumbbell-basic · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major.x = element_line(color = GRID_COLOR, linewidth = 0.4),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.line.x        = element_line(color = INK_SOFT,   linewidth = 0.5),
    axis.ticks.x       = element_line(color = INK_SOFT,   linewidth = 0.5),
    axis.ticks.y       = element_blank(),
    axis.title         = element_text(color = INK,        size = 10),
    axis.text          = element_text(color = INK_SOFT,   size = 8),
    plot.title         = element_text(color = INK,        size = 12,
                                      margin = margin(b = 16)),
    plot.margin        = margin(t = 20, r = 24, b = 16, l = 16),
    legend.position    = "top",
    legend.justification = "left",
    legend.background  = element_blank(),
    legend.box.background = element_blank(),
    legend.text        = element_text(color = INK_SOFT,   size = 8),
    legend.key         = element_rect(fill = NA,           color = NA),
    legend.margin      = margin(b = 4)
  ) +
  guides(color = guide_legend(override.aes = list(size = 4)))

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

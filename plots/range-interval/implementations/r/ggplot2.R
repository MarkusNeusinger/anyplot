#' anyplot.ai
#' range-interval: Range Interval Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
BRAND       <- "#009E73"  # Imprint palette position 1 — first categorical series

# Columns: set these to your table's column names
MONTH    <- "Month"             # role: category
MIN_TEMP <- "Minimum (°C)"      # role: min_value
MAX_TEMP <- "Maximum (°C)"      # role: max_value

# Data: replace this block with your own table, for example df <- read.csv("temps.csv", check.names = FALSE)
df <- tibble::tibble(
  !!MONTH    := c("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
  !!MIN_TEMP := c(-2, 1, 8, 14, 20, 25, 28, 27, 22, 15, 7, 0),
  !!MAX_TEMP := c(5, 9, 16, 22, 28, 32, 35, 34, 28, 20, 12, 6)
)

# Plot: reads only df and the constants above
df <- df %>% mutate(across(all_of(MONTH), \(v) factor(v, levels = unique(v))))
p <- ggplot(df, aes(x = .data[[MONTH]], ymin = .data[[MIN_TEMP]], ymax = .data[[MAX_TEMP]])) +
  geom_linerange(
    color = BRAND,
    linewidth = 2.8,
    alpha = 0.85
  ) +
  geom_point(
    aes(y = .data[[MIN_TEMP]]),
    color = BRAND,
    size = 2.2,
    alpha = 0.95
  ) +
  geom_point(
    aes(y = .data[[MAX_TEMP]]),
    color = BRAND,
    size = 2.2,
    alpha = 0.95
  ) +
  labs(
    title = "range-interval · r · ggplot2 · anyplot.ai",
    x = MONTH,
    y = "Temperature (°C)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    panel.grid.major.y = element_line(
      color = INK_SOFT,
      linewidth = 0.1
    ),
    panel.border = element_blank(),
    axis.title = element_text(color = INK, size = 10),
    axis.text = element_text(color = INK_SOFT, size = 8),
    axis.ticks = element_line(color = INK_SOFT, linewidth = 0.25),
    axis.line.y = element_line(color = INK_SOFT, linewidth = 0.25),
    axis.line.x = element_blank(),
    plot.title = element_text(color = INK, size = 12),
    legend.position = "none"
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

#' anyplot.ai
#' sparkline-basic: Basic Sparkline
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
BRAND <- "#009E73" # position 1 — the trend line, ALWAYS first series
LOW_MARK <- "#AE3030" # position 5 — series minimum
HIGH_MARK <- "#4467A3" # position 3 — series maximum

# Columns: set these to your table's column names
DAY <- "Trading day" # role: extra
CLOSING_PRICE <- "Closing price (USD)" # role: values

# Data: replace this block with your own table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
n_points <- 90
day <- 1:n_points
df <- tibble::tibble(
  !!DAY := day,
  !!CLOSING_PRICE := 142 + 14 * sin(2 * pi * day / 45 - 1) + cumsum(rnorm(n_points, mean = 0.12, sd = 1.3))
)

# Plot: reads only df and the constants above
price <- df[[CLOSING_PRICE]]
i_min <- which.min(price)
i_max <- which.max(price)
i_first <- 1
i_last <- nrow(df)

# geom_ribbon fills the area under the line for the classic sparkline look;
# geom_point marks the series extremes, the starting point, and the latest
# value — the only highlights the spec allows before it stops being "basic".
# aspect.ratio 0.25 gives the 4:1 band the spec allows at its tallest, so the
# mark fills as much of the fixed 3200x1800 canvas as a sparkline can.
p <- ggplot(df, aes(x = .data[[DAY]], y = .data[[CLOSING_PRICE]])) +
  geom_ribbon(aes(ymin = min(.data[[CLOSING_PRICE]]), ymax = .data[[CLOSING_PRICE]]), fill = BRAND, alpha = 0.12) +
  geom_line(color = BRAND, linewidth = 1.9, lineend = "round") +
  geom_point(data = df[i_first, ], shape = 21, color = INK, fill = PAGE_BG, size = 3.6, stroke = 1.3) +
  geom_point(data = df[i_min, ], color = LOW_MARK, size = 4.2) +
  geom_point(data = df[i_max, ], color = HIGH_MARK, size = 4.2) +
  geom_point(data = df[i_last, ], color = BRAND, size = 4.6) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.02))) +
  scale_y_continuous(expand = expansion(mult = c(0.08, 0.08))) +
  labs(title = "sparkline-basic · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    aspect.ratio = 0.25, # 4:1 band — the tallest the spec's 4:1 to 8:1 range allows
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title = element_text(color = INK, size = 15, hjust = 0.5, margin = margin(b = 24)),
    plot.margin = margin(t = 30, r = 30, b = 30, l = 30)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 8,
  height = 4.5,
  units = "in",
  dpi = 400
)

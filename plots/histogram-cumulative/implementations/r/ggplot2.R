#' anyplot.ai
#' histogram-cumulative: Cumulative Histogram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)
BRAND    <- "#009E73"  # Imprint palette position 1, always the first series

# Columns: set these to your table's column names
WEIGHT <- "Box fill weight (g)"  # role: numeric

# Data: replace this block with your own table, for example df <- read.csv("weights.csv", check.names = FALSE)
# Net fill weight of cereal boxes on a packaging line (target 500 g)
set.seed(42)
df <- tibble::tibble(!!WEIGHT := rnorm(600, mean = 500, sd = 9))

# Plot: reads only df and the constants above
weights <- df[[WEIGHT]][!is.na(df[[WEIGHT]])]
bin_width <- 3
breaks <- seq(
  floor(min(weights) / bin_width) * bin_width,
  ceiling(max(weights) / bin_width) * bin_width,
  by = bin_width
)
counts <- hist(weights, breaks = breaks, plot = FALSE)$counts
# Right bin edge + running total up to it; the leading zero anchors the step at the left boundary
cum_df <- data.frame(edge = c(breaks[1], breaks[-1]), cum_count = c(0, cumsum(counts)))
n_total <- length(weights)
x_max <- max(cum_df$edge)

p <- ggplot(cum_df, aes(x = edge, y = cum_count)) +
  geom_hline(yintercept = n_total, linetype = "dashed", color = BRAND, linewidth = 0.6, alpha = 0.45) +
  geom_step(color = BRAND, linewidth = 1.1, direction = "hv") +
  geom_point(data = cum_df[-1, ], color = BRAND, size = 2.75) +
  annotate(
    "text",
    x = x_max, y = n_total, label = sprintf("Total (n = %s)", format(n_total)),
    color = INK_SOFT, size = 3.2, hjust = 1, vjust = -0.7
  ) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.09))) +
  labs(
    title = "histogram-cumulative · r · ggplot2 · anyplot.ai",
    x     = WEIGHT,
    y     = "Cumulative count"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.minor.y = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.line          = element_line(color = INK_SOFT),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12)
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

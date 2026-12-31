#' anyplot.ai
#' bullet-basic: Basic Bullet Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- paste0(INK, "26")  # INK at ~15% opacity for subtle gridlines

# Qualitative band fills (grayscale, theme-adaptive: dark = poor, light = good)
BAND_POOR <- if (THEME == "light") "#C4C4BE" else "#353530"
BAND_SATS <- if (THEME == "light") "#D8D8D2" else "#464641"
BAND_GOOD <- if (THEME == "light") "#EBEBEA" else "#575752"

# Imprint palette position 1 for the actual performance bar
MEASURE_COLOR <- "#009E73"

# Columns: set these to your table's column names
LABEL  <- "Metric"                                                    # role: label
ACTUAL <- "Actual (%)"                                                 # role: actual
TARGET <- "Target (%)"                                                 # role: target
RANGES <- c("Poor up to (%)", "Satisfactory up to (%)", "Good up to (%)")  # role: range_

# Data: replace this block with your own table, for example df <- read.csv("kpis.csv", check.names = FALSE)
# Q2 departmental KPI dashboard: actual performance vs. targets (%)
df <- tibble::tibble(
  !!LABEL  := c("Revenue", "Customer Sat.", "Cost Efficiency", "Product Quality", "Market Share"),
  !!ACTUAL := c(87, 72, 63, 91, 58),
  !!TARGET := c(95, 80, 75, 85, 70),
  !!RANGES[1] := c(60, 50, 40, 60, 40),
  !!RANGES[2] := c(80, 70, 65, 80, 65),
  !!RANGES[3] := c(100, 100, 100, 100, 100)
)

# Plot: reads only df and the constants above
n_met  <- nrow(df)
n_bands <- length(RANGES)
x_max   <- max(unlist(df[RANGES]), na.rm = TRUE)

# Reversed so the first metric appears at the top of the chart
y_pos <- seq(n_met, 1)

band_h <- 0.40  # half-height of qualitative background bands
bar_h  <- 0.20  # half-height of actual performance bar

# Grayscale band fills, darkest (poor) to lightest (good), one per threshold column
band_fills <- colorRampPalette(c(BAND_POOR, BAND_SATS, BAND_GOOD))(n_bands)
zone_names <- if (n_bands == 3) c("Poor", "Satisfactory", "Good") else paste("Band", seq_len(n_bands))

# Background qualitative bands: each runs from the previous threshold to its own
edges <- cbind(0, as.matrix(df[RANGES]))
bands_df <- data.frame(
  xmin = as.vector(edges[, seq_len(n_bands)]),
  xmax = as.vector(edges[, seq_len(n_bands) + 1]),
  ymin = rep(y_pos - band_h, times = n_bands),
  ymax = rep(y_pos + band_h, times = n_bands),
  fill_color = rep(band_fills, each = n_met),
  stringsAsFactors = FALSE
)

# Actual performance bars (narrower than bands)
bars_df <- data.frame(
  xmin = 0, xmax = df[[ACTUAL]],
  ymin = y_pos - bar_h, ymax = y_pos + bar_h
)

# Target markers (vertical lines taller than the bar but shorter than the bands)
targets_df <- data.frame(
  x    = df[[TARGET]],
  ymin = y_pos - band_h * 0.9,
  ymax = y_pos + band_h * 0.9
)

# Value labels beside each bar end
labels_df <- data.frame(
  x     = df[[ACTUAL]] + x_max * 0.015,
  y     = y_pos,
  label = paste0(df[[ACTUAL]], "%"),
  stringsAsFactors = FALSE
)

# Zone key midpoints in the top row
zone_edges <- edges[1, ]
zone_mid   <- (zone_edges[-1] + zone_edges[-(n_bands + 1)]) / 2

# Figure
title_str  <- "bullet-basic · r · ggplot2 · anyplot.ai"
n_ch       <- nchar(title_str)
title_size <- max(8, round(12 * (if (n_ch > 67) 67 / n_ch else 1.0)))

p <- ggplot() +
  # Qualitative background bands
  geom_rect(
    data = bands_df,
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = fill_color),
    color = NA
  ) +
  scale_fill_identity(guide = "none") +
  # Zone labels via annotate() — ggplot2-idiomatic alternative to a side legend
  annotate("text", x = zone_mid, y = y_pos[1] + band_h + 0.17,
           label = zone_names,
           color = INK_MUTED, size = 3.0, fontface = "italic") +
  # Actual performance bars (Imprint palette position 1)
  geom_rect(
    data = bars_df,
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
    fill = MEASURE_COLOR, color = NA
  ) +
  # Target markers as thin vertical lines
  geom_segment(
    data = targets_df,
    aes(x = x, xend = x, y = ymin, yend = ymax),
    color = INK, linewidth = 1.5
  ) +
  # Value labels
  geom_text(
    data = labels_df,
    aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 3.0, hjust = 0
  ) +
  scale_y_continuous(
    breaks = y_pos,
    labels = df[[LABEL]],
    expand = expansion(add = 0.7)
  ) +
  scale_x_continuous(
    limits = c(0, x_max * 1.07),
    expand = expansion(mult = 0),
    labels = \(x) paste0(x, "%"),
    breaks = seq(0, x_max, by = 20)
  ) +
  labs(
    title   = title_str,
    x       = "Performance (% of the top of each metric's Good band)",
    y       = NULL,
    caption = "Bar = actual performance  ·  Vertical line = target  ·  Label = actual value"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 8)),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK, size = 9, hjust = 1),
    axis.ticks         = element_blank(),
    plot.title         = element_text(
      color = INK, size = title_size, face = "bold", margin = margin(b = 10)
    ),
    plot.caption       = element_text(color = INK_MUTED, size = 8, hjust = 0),
    legend.position    = "none",
    plot.margin        = margin(t = 15, r = 20, b = 12, l = 10)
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

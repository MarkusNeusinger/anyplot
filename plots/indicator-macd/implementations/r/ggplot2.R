#' anyplot.ai
#' indicator-macd: MACD Technical Indicator Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.18)  # ggplot2 has no grid alpha; bake it into the color

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
GAIN <- IMPRINT_PALETTE[1]  # semantic: histogram above zero
LOSS <- IMPRINT_PALETTE[5]  # semantic: histogram below zero

# Constants
FAST_SPAN   <- 12  # standard MACD parameters
SLOW_SPAN   <- 26
SIGNAL_SPAN <- 9
WARMUP_ROWS <- 30  # crossovers inside the EMA warm-up are not called out

# Columns: set these to your table's column names
DATE      <- "Date"           # role: date
MACD      <- "MACD (12, 26)"  # role: macd
SIGNAL    <- "Signal (9)"     # role: signal
HISTOGRAM <- "Histogram"      # role: histogram
VALUE     <- "MACD Value"     # role: extra
SERIES    <- "Line"           # role: extra

# Data: replace this block with your own table, for example df <- read.csv("macd.csv", check.names = FALSE)
set.seed(42)
n_days <- 120
close_price <- 100 * cumprod(1 + rnorm(n_days, mean = 0.0006, sd = 0.016))

ema <- function(x, span) {
  alpha <- 2 / (span + 1)
  out <- numeric(length(x))
  out[1] <- x[1]
  for (i in 2:length(x)) {
    out[i] <- alpha * x[i] + (1 - alpha) * out[i - 1]
  }
  out
}

macd_line <- ema(close_price, FAST_SPAN) - ema(close_price, SLOW_SPAN)
signal_line <- ema(macd_line, SIGNAL_SPAN)
df <- tibble::tibble(
  !!DATE      := seq(as.Date("2024-03-01"), by = "day", length.out = n_days),
  !!MACD      := macd_line,
  !!SIGNAL    := signal_line,
  !!HISTOGRAM := macd_line - signal_line
)

# Plot: reads only df and the constants above
n_rows <- nrow(df)
df$hist_sign <- factor(ifelse(df[[HISTOGRAM]] >= 0, "Positive", "Negative"),
                       levels = c("Positive", "Negative"))
lines_df <- tibble::tibble(
  !!DATE   := rep(df[[DATE]], 2),
  !!VALUE  := c(df[[MACD]], df[[SIGNAL]]),
  !!SERIES := factor(rep(c(MACD, SIGNAL), each = n_rows), levels = c(MACD, SIGNAL))
)

# The crossover after the EMA warm-up whose side of the signal line holds longest is the focal point
cross_idx <- which(diff(sign(df[[HISTOGRAM]])) != 0) + 1
cross_idx <- cross_idx[cross_idx > WARMUP_ROWS]
has_cross <- length(cross_idx) > 0
if (has_cross) {
  cross_end <- c(cross_idx[-1], n_rows + 1)
  highlight_idx <- cross_idx[which.max(cross_end - cross_idx)]
} else {
  highlight_idx <- NA_integer_
}
is_bullish <- has_cross && df[[HISTOGRAM]][highlight_idx] > 0
cross_label <- if (is_bullish) "Bullish crossover" else "Bearish crossover"
# Label sits beside the ring: slightly right, and slightly below (bullish) or above (bearish)
label_dx <- as.numeric(diff(range(df[[DATE]]))) * 0.012
label_dy <- diff(range(lines_df[[VALUE]])) * 0.05
label_y <- df[[MACD]][highlight_idx] + if (is_bullish) -label_dy else label_dy
label_vjust <- if (is_bullish) 1 else 0

title_text <- "indicator-macd · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  geom_col(
    data = df,
    aes(x = .data[[DATE]], y = .data[[HISTOGRAM]], fill = hist_sign),
    width = 0.8, alpha = 0.75
  ) +
  geom_hline(yintercept = 0, color = INK, linewidth = 0.6, linetype = "dashed") +
  geom_line(
    data = lines_df,
    aes(x = .data[[DATE]], y = .data[[VALUE]], color = .data[[SERIES]]),
    linewidth = 1.0
  )
if (has_cross) {
  p <- p +
    annotate(
      "point", x = df[[DATE]][highlight_idx], y = df[[MACD]][highlight_idx],
      shape = 21, size = 3.2, fill = PAGE_BG, color = INK, stroke = 1
    ) +
    annotate(
      "text", x = df[[DATE]][highlight_idx] + label_dx, y = label_y, label = cross_label,
      color = INK, size = 2.8, hjust = 0, vjust = label_vjust, fontface = "bold"
    )
}
p <- p +
  scale_fill_manual(values = c("Positive" = GAIN, "Negative" = LOSS), name = NULL) +
  scale_color_manual(values = setNames(c(IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]), c(MACD, SIGNAL)), name = NULL) +
  scale_x_date(date_labels = "%b %Y") +
  labs(title = title_text, x = DATE, y = VALUE) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.minor.y = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.2),
    axis.title         = element_text(color = INK,      size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line          = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12),
    legend.position    = "top",
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.key         = element_rect(fill = PAGE_BG, color = NA)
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

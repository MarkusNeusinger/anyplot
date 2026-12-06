#' anyplot.ai
#' span-basic: Basic Span Plot (Highlighted Region)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
NEUTRAL     <- INK  # theme-adaptive anchor for the span highlight (reference region)
AMBER       <- "#DDCC77"  # semantic anchor: warning / caution threshold band
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# ggplot2 does not expose per-element grid alpha, so blend INK toward PAGE_BG
# to get a faint tint instead of passing the full-opacity ink color.
mix_color <- function(c1, c2, amount) {
  m <- col2rgb(c1) * (1 - amount) + col2rgb(c2) * amount
  rgb(m[1, ], m[2, ], m[3, ], maxColorValue = 255)
}
GRID_COLOR <- mix_color(PAGE_BG, INK, 0.18)

# Constants
VERTICAL       <- "vertical"        # direction value of a span along the x axis
BASELINE       <- 100               # starting level of the index, the edge of the caution zone
BASELINE_LABEL <- "Below baseline"  # text for the horizontal span

# Columns: set these to your table's column names
START     <- "start"              # role: start
END       <- "end"                # role: end
DIRECTION <- "direction"          # role: direction
DATE      <- "Year"               # role: extra
INDEX     <- "Market Index Value" # role: extra

# Data: replace this block with your own table, for example df <- read.csv("spans.csv", check.names = FALSE)
# One row per month of the series, the date as a decimal year; the first rows also carry the spans (start, end, direction).
set.seed(42)
n     <- 13 * 12
dates <- 2000 + (seq_len(n) - 1) / 12  # decimal years, one per month

recession_start <- c(2001 + 2 / 12, 2007 + 11 / 12)
recession_end   <- c(2001 + 10 / 12, 2009 + 5 / 12)

recession_flag <- rep(0, n)
for (i in seq_along(recession_start)) {
  recession_flag <- recession_flag +
    as.numeric(dates >= recession_start[i] & dates <= recession_end[i])
}

monthly_step <- ifelse(recession_flag > 0,
                        rnorm(n, mean = -0.9, sd = 1.0),
                        rnorm(n, mean = 0.5, sd = 1.0))
index <- BASELINE + cumsum(monthly_step)

# Span edges are numbers: decimal years for vertical spans, index values for the horizontal one
span_start <- c(recession_start, floor(min(index)) - 1)
span_end   <- c(recession_end, BASELINE)
span_dir   <- c(VERTICAL, VERTICAL, "horizontal")
pad        <- n - length(span_start)

df <- tibble::tibble(
  !!DATE      := dates,
  !!INDEX     := index,
  !!START     := c(span_start, rep(NA_real_, pad)),
  !!END       := c(span_end, rep(NA_real_, pad)),
  !!DIRECTION := c(span_dir, rep(NA_character_, pad))
)

# Plot: reads only df and the constants above
plot_title <- "Market Index · span-basic · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1.0, 67 / nchar(plot_title)))
title_size <- max(title_size, 8)

spans      <- df[!is.na(df[[DIRECTION]]), ]
vertical   <- spans[spans[[DIRECTION]] == VERTICAL, ]
horizontal <- spans[spans[[DIRECTION]] != VERTICAL, ]
vertical$label    <- paste(floor((vertical[[START]] + vertical[[END]]) / 2), "recession")
x_min <- min(df[[DATE]])
x_max <- max(df[[DATE]])

p <- ggplot(df, aes(x = .data[[DATE]], y = .data[[INDEX]])) +
  geom_rect(
    data        = horizontal,
    aes(ymin = .data[[START]], ymax = .data[[END]]),
    xmin        = -Inf,
    xmax        = Inf,
    inherit.aes = FALSE,
    fill        = AMBER,
    alpha       = 0.2
  ) +
  geom_rect(
    data        = vertical,
    aes(xmin = .data[[START]], xmax = .data[[END]]),
    ymin        = -Inf,
    ymax        = Inf,
    inherit.aes = FALSE,
    fill        = NEUTRAL,
    alpha       = 0.25
  ) +
  geom_text(
    data        = vertical,
    aes(x = .data[[START]] + (.data[[END]] - .data[[START]]) / 2, label = label),
    y           = Inf,
    inherit.aes = FALSE,
    angle       = 90,
    hjust       = 1.05,
    vjust       = 0.5,
    size        = 2.6,
    color       = INK_SOFT
  ) +
  annotate(
    "text",
    x     = x_min + (x_max - x_min) * 0.97,
    y     = (horizontal[[START]] + horizontal[[END]]) / 2,
    label = BASELINE_LABEL,
    hjust = 1,
    size  = 2.6,
    color = INK_SOFT
  ) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.0) +
  scale_x_continuous(breaks = scales::breaks_width(2), labels = \(v) format(v, trim = TRUE, scientific = FALSE)) +
  labs(
    title = plot_title,
    x     = DATE,
    y     = INDEX
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size)
  )

# --- Save ---------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

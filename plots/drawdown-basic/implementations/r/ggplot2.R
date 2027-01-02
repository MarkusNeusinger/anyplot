#' anyplot.ai
#' drawdown-basic: Drawdown Chart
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
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
DD_COLOR    <- "#AE3030"  # Imprint matte red, semantic: loss / drawdown
DD_ALPHA    <- if (THEME == "light") 0.25 else 0.45  # more visible in dark mode

# Columns: set these to your table's column names
DATE  <- "Date"            # role: date
VALUE <- "Portfolio value" # role: price

# Data: replace this block with your own table, for example df <- read.csv("nav.csv", check.names = FALSE)
# Synthetic portfolio NAV: bull, correction, full recovery to new highs, deeper bear, partial recovery
set.seed(42)
n_days  <- 756
returns <- c(
  rnorm(180, mean =  0.0010, sd = 0.011),  # initial bull run
  rnorm(60,  mean = -0.0030, sd = 0.014),  # first correction
  rnorm(100, mean =  0.0020, sd = 0.010),  # strong recovery to new highs
  rnorm(60,  mean =  0.0010, sd = 0.010),  # brief continued bull
  rnorm(100, mean = -0.0030, sd = 0.014),  # rate-hike bear
  rnorm(256, mean =  0.0007, sd = 0.011)   # gradual partial recovery
)
df <- tibble::tibble(
  !!DATE  := seq(as.Date("2021-01-04"), by = "day", length.out = n_days),
  !!VALUE := 100 * cumprod(c(1, 1 + returns))[seq_len(n_days)]
)

# Plot: reads only df and the constants above
# Drawdown: percentage decline from the running maximum
df$drawdown <- (df[[VALUE]] - cummax(df[[VALUE]])) / cummax(df[[VALUE]]) * 100
dates       <- df[[DATE]]
drawdown    <- df$drawdown
n_rows      <- nrow(df)

# Key statistics
max_dd_idx  <- which.min(drawdown)
max_dd_pct  <- drawdown[max_dd_idx]
max_dd_date <- dates[max_dd_idx]

at_peak      <- drawdown >= -0.001
pre_peaks    <- which(at_peak & seq_len(n_rows) < max_dd_idx)
pre_peak_idx <- if (length(pre_peaks) > 0) tail(pre_peaks, 1) else 1L
dd_duration  <- max_dd_idx - pre_peak_idx

post_peaks     <- which(at_peak & seq_len(n_rows) > max_dd_idx)
recovery_days  <- if (length(post_peaks) > 0) post_peaks[1] - max_dd_idx else NA_integer_
recovery_label <- if (!is.na(recovery_days)) sprintf("%d days", recovery_days) else "Not recovered"

# Recovery points: first day back at zero after a drawdown deeper than the threshold
MIN_DEPTH    <- 5  # percent
episode      <- cumsum(at_peak)
episode_low  <- ave(drawdown, episode, FUN = min)
back_at_peak <- which(at_peak & c(FALSE, !at_peak[-n_rows]))
recovery_idx <- back_at_peak[episode_low[back_at_peak - 1] < -MIN_DEPTH]
recovery_df  <- df[recovery_idx, ]
recovery_df$label <- "Recovery to a new high"
max_dd_df    <- df[max_dd_idx, ]

subtitle_text <- sprintf(
  "Maximum drawdown: %.1f%%    |    Duration to trough: %d days    |    Recovery: %s",
  max_dd_pct, dd_duration, recovery_label
)

p <- ggplot(df, aes(x = .data[[DATE]], y = drawdown)) +
  # Highlight max drawdown period: last peak before trough to trough date
  annotate(
    "rect",
    xmin  = dates[pre_peak_idx],
    xmax  = max_dd_date,
    ymin  = -Inf,
    ymax  = Inf,
    fill  = DD_COLOR,
    alpha = 0.07
  ) +
  geom_area(fill = DD_COLOR, alpha = DD_ALPHA) +
  geom_line(color = DD_COLOR, linewidth = 0.7) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.5) +
  # Recovery point markers: where drawdown returns to zero (new highs)
  geom_point(
    data   = recovery_df,
    aes(fill = label),
    shape  = 21,
    size   = 3.5,
    color  = PAGE_BG,
    stroke = 1
  ) +
  scale_fill_manual(values = c("Recovery to a new high" = "#009E73"), name = NULL) +
  geom_point(
    data   = max_dd_df,
    shape  = 21,
    size   = 3.5,
    color  = DD_COLOR,
    fill   = ELEVATED_BG,
    stroke = 1.5
  ) +
  scale_x_date(
    date_breaks = "6 months",
    date_labels = "%b '%y",
    expand      = c(0.01, 0.03)
  ) +
  scale_y_continuous(
    labels = function(x) paste0(x, "%"),
    expand = c(0.03, 0)
  ) +
  labs(
    title    = "drawdown-basic · r · ggplot2 · anyplot.ai",
    subtitle = subtitle_text,
    x        = NULL,
    y        = "Drawdown from Peak (%)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title.y       = element_text(color = INK, size = 10),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle      = element_text(color = INK_MUTED, size = 9),
    legend.position        = "inside",
    legend.position.inside = c(0.02, 0.2),
    legend.justification   = c(0, 0.5),
    legend.background      = element_blank(),
    legend.key             = element_blank(),
    legend.text            = element_text(color = INK_SOFT, size = 9),
    plot.margin        = margin(20, 25, 15, 15)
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

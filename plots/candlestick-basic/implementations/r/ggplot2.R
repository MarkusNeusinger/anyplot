#' anyplot.ai
#' candlestick-basic: Basic Candlestick Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-27

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide grid tone

# Imprint palette — semantic finance mapping (position 1: gain, position 5: loss)
BULL_COLOR <- "#009E73"  # bullish / gain
BEAR_COLOR <- "#AE3030"  # bearish / loss

# Columns: set these to your table's column names
DATE  <- "Date"          # role: date
OPEN  <- "Open (USD)"    # role: open
HIGH  <- "High (USD)"    # role: high
LOW   <- "Low (USD)"     # role: low
CLOSE <- "Close (USD)"   # role: close

# Data: replace this block with your own table, for example df <- read.csv("ohlc.csv", check.names = FALSE)
# NovaTech Corp (NVTK) — 40 trading days, Jan–Feb 2024
set.seed(42)
all_dates   <- seq(as.Date("2024-01-02"), by = "day", length.out = 60)
trade_dates <- all_dates[!weekdays(all_dates) %in% c("Saturday", "Sunday")]
trade_dates <- head(trade_dates, 40)
n           <- length(trade_dates)

price  <- 148.0
opens  <- numeric(n)
highs  <- numeric(n)
lows   <- numeric(n)
closes <- numeric(n)

for (i in seq_len(n)) {
    daily_range <- runif(1, 1.5, 4.5)
    open_i      <- price + rnorm(1, 0, 0.5)
    close_i     <- open_i + rnorm(1, 0.2, daily_range * 0.45)
    high_i      <- max(open_i, close_i) + runif(1, 0.2, daily_range * 0.35)
    low_i       <- min(open_i, close_i) - runif(1, 0.2, daily_range * 0.35)
    opens[i]    <- open_i
    highs[i]    <- high_i
    lows[i]     <- low_i
    closes[i]   <- close_i
    price       <- close_i
}

df <- tibble::tibble(
    !!DATE  := trade_dates,
    !!OPEN  := opens,
    !!HIGH  := highs,
    !!LOW   := lows,
    !!CLOSE := closes
)

# Plot: reads only df and the constants above
n              <- nrow(df)
df$x           <- seq_len(n)
df$direction   <- ifelse(df[[CLOSE]] >= df[[OPEN]], "up", "down")
df$body_top    <- pmax(df[[OPEN]], df[[CLOSE]])
df$body_bottom <- pmin(df[[OPEN]], df[[CLOSE]])
df$xmin        <- df$x - 0.38
df$xmax        <- df$x + 0.38

# Weekly tick labels on the trading-day index (weekend gaps removed)
break_idx    <- seq(1, n, by = 5)
break_labels <- format(df[[DATE]][break_idx], "%b %d")

p <- ggplot(df) +
    # High-low wicks
    geom_segment(
        aes(x = x, xend = x, y = .data[[LOW]], yend = .data[[HIGH]], color = direction),
        linewidth = 0.45, show.legend = FALSE
    ) +
    # Open-close bodies
    geom_rect(
        aes(xmin = xmin, xmax = xmax, ymin = body_bottom, ymax = body_top,
            fill = direction, color = direction),
        linewidth = 0.2
    ) +
    scale_color_manual(
        values = c("up" = BULL_COLOR, "down" = BEAR_COLOR),
        guide  = "none"
    ) +
    scale_fill_manual(
        values = c("up" = BULL_COLOR, "down" = BEAR_COLOR),
        labels = c("up" = "Bullish", "down" = "Bearish"),
        breaks = c("up", "down"),
        name   = NULL
    ) +
    scale_x_continuous(
        breaks = break_idx,
        labels = break_labels,
        expand = expansion(mult = c(0.02, 0.02))
    ) +
    scale_y_continuous(
        labels = label_dollar(accuracy = 0.01),
        expand = expansion(mult = c(0.03, 0.04))
    ) +
    labs(
        title = "NovaTech Corp (NVTK) · candlestick-basic · r · ggplot2 · anyplot.ai",
        x     = NULL,
        y     = "Price (USD)"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG,     color = NA),
        panel.grid.major.y = element_line(color = GRID,       linewidth = 0.3),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        axis.title         = element_text(color = INK,        size = 10),
        axis.text          = element_text(color = INK_SOFT,   size = 8),
        axis.text.x        = element_text(angle = 40, hjust = 1),
        axis.line          = element_line(color = INK_SOFT,   linewidth = 0.3),
        axis.ticks         = element_line(color = INK_SOFT,   linewidth = 0.3),
        plot.title         = element_text(color = INK,        size = 12,
                                          margin = margin(b = 8)),
        legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text        = element_text(color = INK_SOFT,   size = 8),
        legend.key.size    = unit(0.9, "lines"),
        legend.position    = "top",
        legend.direction   = "horizontal",
        plot.margin        = margin(t = 10, r = 14, b = 8, l = 8)
    )

# --- Save --------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)

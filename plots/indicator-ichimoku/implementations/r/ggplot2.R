#' anyplot.ai
#' indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73",  # 1 — brand green
    "#C475FD",  # 2 — lavender
    "#4467A3",  # 3 — blue
    "#BD8233",  # 4 — ochre
    "#AE3030",  # 5 — matte red
    "#2ABCCD",  # 6 — cyan
    "#954477",  # 7 — rose
    "#99B314"   # 8 — lime
)

# Constants
SHIFT <- 26  # Ichimoku displacement in periods; also the future stretch of the cloud

# Columns: set these to your table's column names
DATE   <- "Date"           # role: date
OPEN   <- "Open"           # role: open
HIGH   <- "High"           # role: high
LOW    <- "Low"            # role: low
CLOSE  <- "Close"          # role: close
TENKAN <- "Tenkan-sen"     # role: tenkan_sen
KIJUN  <- "Kijun-sen"      # role: kijun_sen
SPAN_A <- "Senkou Span A"  # role: senkou_span_a
SPAN_B <- "Senkou Span B"  # role: senkou_span_b
CHIKOU <- "Chikou Span"    # role: chikou_span

# Short helpers for the rolling window highs and lows
roll_high <- function(x, k) {
    vapply(seq_along(x), function(i) if (i < k) NA_real_ else max(x[(i - k + 1):i]), numeric(1))
}
roll_low <- function(x, k) {
    vapply(seq_along(x), function(i) if (i < k) NA_real_ else min(x[(i - k + 1):i]), numeric(1))
}

# Data: replace this block with your own table, for example df <- read.csv("index.csv", check.names = FALSE)
set.seed(42)
n_candles <- 160
all_days  <- seq.Date(as.Date("2023-01-03"), by = "day", length.out = 300)
all_days  <- all_days[!weekdays(all_days) %in% c("Saturday", "Sunday")]
dates     <- all_days[seq_len(n_candles + SHIFT)]

close_px <- 27000 * exp(cumsum(rnorm(n_candles, mean = 0.0005, sd = 0.012)))
open_px  <- close_px - rnorm(n_candles, 0, 0.003) * close_px
range_px <- abs(rnorm(n_candles, mean = 0.008, sd = 0.004)) * close_px
high_px  <- pmax(open_px, close_px) + range_px * 0.6
low_px   <- pmin(open_px, close_px) - range_px * 0.4

# Standard Ichimoku parameters 9 / 26 / 52
tenkan <- (roll_high(high_px, 9) + roll_low(low_px, 9)) / 2
kijun  <- (roll_high(high_px, 26) + roll_low(low_px, 26)) / 2
span_a <- (tenkan + kijun) / 2
span_b <- (roll_high(high_px, 52) + roll_low(low_px, 52)) / 2

# Leading spans move SHIFT periods ahead (all values kept); Chikou moves SHIFT periods back
pad_tail <- function(x) c(x, rep(NA_real_, SHIFT))
df <- tibble::tibble(
    !!DATE   := dates,
    !!OPEN   := pad_tail(open_px),
    !!HIGH   := pad_tail(high_px),
    !!LOW    := pad_tail(low_px),
    !!CLOSE  := pad_tail(close_px),
    !!TENKAN := pad_tail(tenkan),
    !!KIJUN  := pad_tail(kijun),
    !!SPAN_A := c(rep(NA_real_, SHIFT), span_a),
    !!SPAN_B := c(rep(NA_real_, SHIFT), span_b),
    !!CHIKOU := c(close_px[-seq_len(SHIFT)], rep(NA_real_, 2 * SHIFT))
)

# Plot: reads only df and the constants above
candles <- df |>
    filter(!is.na(.data[[CLOSE]])) |>
    mutate(direction = if_else(.data[[CLOSE]] >= .data[[OPEN]], "Up", "Down"))

# Cloud runs: one group per stretch of equal tint, so a ribbon never bridges the other tint
cloud <- df |>
    filter(!is.na(.data[[SPAN_A]]), !is.na(.data[[SPAN_B]])) |>
    mutate(
        upper = pmax(.data[[SPAN_A]], .data[[SPAN_B]]),
        lower = pmin(.data[[SPAN_A]], .data[[SPAN_B]]),
        tint  = if_else(.data[[SPAN_A]] >= .data[[SPAN_B]], "Bullish cloud", "Bearish cloud"),
        run   = cumsum(tint != lag(tint, default = first(tint)))
    )

lines_long <- df |>
    pivot_longer(
        cols      = all_of(c(TENKAN, KIJUN, CHIKOU, SPAN_A, SPAN_B)),
        names_to  = "indicator",
        values_to = "value"
    ) |>
    filter(!is.na(value)) |>
    mutate(indicator = factor(indicator, levels = c(TENKAN, KIJUN, CHIKOU, SPAN_A, SPAN_B)))

LINE_BREAKS <- c(TENKAN, KIJUN, CHIKOU, SPAN_A, SPAN_B)

# One colour scale for candle wicks and indicator lines; wick keys stay out of the legend via breaks
ALL_COLORS <- c(
    "Up" = IMPRINT_PALETTE[1], "Down" = IMPRINT_PALETTE[5],
    setNames(
        c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[3], IMPRINT_PALETTE[4], IMPRINT_PALETTE[1], IMPRINT_PALETTE[5]),
        LINE_BREAKS
    )
)
ALL_FILLS <- c(
    "Up" = IMPRINT_PALETTE[1], "Down" = IMPRINT_PALETTE[5],
    "Bullish cloud" = IMPRINT_PALETTE[1], "Bearish cloud" = IMPRINT_PALETTE[5]
)
LINE_TYPES <- setNames(c("solid", "solid", "dotted", "dashed", "dashed"), LINE_BREAKS)

title_str <- "Sample Equity Index · indicator-ichimoku · r · ggplot2 · anyplot.ai"
title_fs  <- max(8, round(12 * 67 / nchar(title_str)))

p <- ggplot(df, aes(x = .data[[DATE]])) +
    # Kumo (cloud), translucent so candles show through
    geom_ribbon(
        data = cloud,
        aes(ymin = lower, ymax = upper, fill = tint, group = run),
        alpha = 0.25
    ) +
    # Candle wicks and bodies
    geom_segment(
        data = candles,
        aes(xend = .data[[DATE]], y = .data[[LOW]], yend = .data[[HIGH]], color = direction),
        linewidth = 0.4
    ) +
    geom_rect(
        data = candles,
        aes(
            xmin = .data[[DATE]] - 0.6, xmax = .data[[DATE]] + 0.6,
            ymin = pmin(.data[[OPEN]], .data[[CLOSE]]), ymax = pmax(.data[[OPEN]], .data[[CLOSE]]),
            fill = direction
        ),
        color = NA
    ) +
    # Tenkan-sen and Kijun-sen: thick solid lines
    geom_line(
        data = filter(lines_long, indicator %in% c(TENKAN, KIJUN)),
        aes(y = value, color = indicator, linetype = indicator),
        linewidth = 0.9
    ) +
    # Chikou Span: dotted, thicker to stay visible among the candles
    geom_line(
        data = filter(lines_long, indicator == CHIKOU),
        aes(y = value, color = indicator, linetype = indicator),
        linewidth = 1.0
    ) +
    # Senkou Span A and B: thin dashed cloud boundaries
    geom_line(
        data = filter(lines_long, indicator %in% c(SPAN_A, SPAN_B)),
        aes(y = value, color = indicator, linetype = indicator),
        linewidth = 0.5
    ) +
    scale_color_manual(name = "Lines", values = ALL_COLORS, breaks = LINE_BREAKS) +
    scale_fill_manual(name = "Cloud", values = ALL_FILLS, breaks = c("Bullish cloud", "Bearish cloud")) +
    scale_linetype_manual(name = "Lines", values = LINE_TYPES, breaks = LINE_BREAKS) +
    scale_x_date(date_breaks = "1 month", date_labels = "%b %Y", expand = expansion(mult = 0.01)) +
    scale_y_continuous(labels = label_number(prefix = "¥", big.mark = ","), expand = expansion(mult = 0.05)) +
    guides(
        fill  = guide_legend(order = 1, override.aes = list(alpha = 0.3, color = NA)),
        color    = guide_legend(order = 2),
        linetype = guide_legend(order = 2)
    ) +
    labs(title = title_str, x = NULL, y = "Price (JPY)") +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.title.y      = element_text(color = INK, size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        axis.text.x       = element_text(angle = 30, hjust = 1, vjust = 1),
        axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.3),
        plot.title        = element_text(color = INK, size = title_fs, face = "bold", margin = margin(b = 8)),
        plot.margin       = margin(12, 16, 10, 12),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.title      = element_text(color = INK, size = 9, face = "bold"),
        legend.key.size   = unit(1.0, "lines"),
        legend.position   = "right",
        legend.margin     = margin(4, 6, 4, 6)
    )

ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)

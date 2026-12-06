#' anyplot.ai
#' indicator-rsi: RSI Technical Indicator Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
BRAND         <- IMPRINT_PALETTE[1] # RSI line — always the brand green
ANYPLOT_AMBER <- "#DDCC77"          # warning anchor — overbought zone

# Constants
RSI_PERIOD <- 14 # standard lookback, noted in the axis title
OVERSOLD   <- 30 # RSI below this is oversold
OVERBOUGHT <- 70 # RSI above this is overbought
CENTERLINE <- 50 # bullish / bearish bias
LABEL_INSET <- 8 # distance of the zone labels from the 0 and 100 edges

# Columns: set these to your table's column names
DATE <- "Date"                                   # role: date
RSI  <- "RSI (14-period)"                        # role: rsi

# Data: replace this block with your own table, for example df <- read.csv("rsi.csv", check.names = FALSE)
set.seed(42)
calendar_days <- seq(as.Date("2024-01-02"), by = "day", length.out = 210)
trade_dates   <- calendar_days[!weekdays(calendar_days) %in% c("Saturday", "Sunday")]

daily_change <- rnorm(length(trade_dates), mean = 0.15, sd = 2.2)
close_price  <- 150 + cumsum(daily_change)

price_delta <- diff(close_price)
gains  <- pmax(price_delta, 0)
losses <- pmax(-price_delta, 0)

avg_gain <- numeric(length(gains))
avg_loss <- numeric(length(losses))
avg_gain[RSI_PERIOD] <- mean(gains[1:RSI_PERIOD])
avg_loss[RSI_PERIOD] <- mean(losses[1:RSI_PERIOD])
for (i in (RSI_PERIOD + 1):length(gains)) {
  avg_gain[i] <- (avg_gain[i - 1] * (RSI_PERIOD - 1) + gains[i]) / RSI_PERIOD
  avg_loss[i] <- (avg_loss[i - 1] * (RSI_PERIOD - 1) + losses[i]) / RSI_PERIOD
}

rsi_values <- 100 - (100 / (1 + avg_gain / avg_loss))

df <- tibble::tibble(
  !!DATE := trade_dates[(RSI_PERIOD + 1):length(trade_dates)],
  !!RSI  := rsi_values[RSI_PERIOD:length(rsi_values)]
) |>
  filter(!is.na(.data[[RSI]])) |>
  slice_tail(n = 120)

# Plot: reads only df and the constants above
chart_start <- min(df[[DATE]])
chart_end   <- max(df[[DATE]])

peak_pt   <- df[which.max(df[[RSI]]), ]
trough_pt <- df[which.min(df[[RSI]]), ]

edge_hjust <- function(d) {
  if (as.numeric(d - chart_start) < 15) 0 else if (as.numeric(chart_end - d) < 15) 1 else 0.5
}
peak_hjust   <- edge_hjust(peak_pt[[DATE]])
trough_hjust <- edge_hjust(trough_pt[[DATE]])

p <- ggplot(df, aes(.data[[DATE]], .data[[RSI]])) +
  geom_ribbon(aes(ymin = OVERBOUGHT, ymax = 100), fill = ANYPLOT_AMBER, alpha = 0.15) +
  geom_ribbon(aes(ymin = 0, ymax = OVERSOLD), fill = INK_MUTED, alpha = 0.15) +
  geom_hline(yintercept = CENTERLINE, linetype = "dotted", linewidth = 0.4, color = INK_SOFT, alpha = 0.85) +
  geom_hline(yintercept = c(OVERSOLD, OVERBOUGHT), linetype = "dashed", linewidth = 0.5, color = INK_SOFT) +
  geom_line(color = BRAND, linewidth = 1.1) +
  annotate("text",
    x = chart_start, y = 100 - LABEL_INSET, label = "Overbought", hjust = 0,
    size = 3.2, color = INK_MUTED
  ) +
  annotate("text",
    x = chart_start, y = LABEL_INSET, label = "Oversold", hjust = 0,
    size = 3.2, color = INK_MUTED
  ) +
  annotate("point", x = peak_pt[[DATE]], y = peak_pt[[RSI]], color = BRAND, size = 2.2) +
  annotate("text",
    x = peak_pt[[DATE]], y = peak_pt[[RSI]] + 5, label = sprintf("Peak %.0f", peak_pt[[RSI]]),
    hjust = peak_hjust, size = 3, color = INK, fontface = "bold"
  ) +
  annotate("point", x = trough_pt[[DATE]], y = trough_pt[[RSI]], color = BRAND, size = 2.2) +
  annotate("text",
    x = trough_pt[[DATE]], y = trough_pt[[RSI]] - 5, label = sprintf("Trough %.0f", trough_pt[[RSI]]),
    hjust = trough_hjust, size = 3, color = INK, fontface = "bold"
  ) +
  scale_y_continuous(limits = c(0, 100), breaks = c(0, OVERSOLD, CENTERLINE, OVERBOUGHT, 100), expand = c(0, 0)) +
  scale_x_date(date_labels = "%b %Y", date_breaks = "1 month", expand = c(0, 0)) +
  labs(
    title = "indicator-rsi · r · ggplot2 · anyplot.ai",
    x = DATE,
    y = RSI
  ) +
  theme_minimal(base_size = 8) +
  theme(
    text              = element_text(size = 7, color = INK),
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "none"
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

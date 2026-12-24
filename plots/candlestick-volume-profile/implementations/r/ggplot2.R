#' anyplot.ai
#' candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)
library(patchwork)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.12)

# Imprint palette: up days green, down days matte red (finance semantics), profile in blue
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
UP_COLOR      <- IMPRINT_PALETTE[1]
DOWN_COLOR    <- IMPRINT_PALETTE[5]
PROFILE_COLOR <- IMPRINT_PALETTE[3]

# Constants
N_BINS         <- 30    # equal-height price bins from the lowest low to the highest high
VALUE_AREA_PCT <- 0.70  # the value area grows until it holds this share of the volume

# Columns: set these to your table's column names
DATE   <- "Date"                # role: date
OPEN   <- "Open (EUR/t)"        # role: open
HIGH   <- "High (EUR/t)"        # role: high
LOW    <- "Low (EUR/t)"         # role: low
CLOSE  <- "Close (EUR/t)"       # role: close
VOLUME <- "Volume (contracts)"  # role: volume

# Data: replace this block with your own table, for example df <- read.csv("carbon_futures.csv", check.names = FALSE)
# An invented carbon emission allowance future, December contract, quoted in EUR per tonne of CO2
set.seed(42)
days <- seq(as.Date("2025-09-01"), by = "day", length.out = 130)
days <- days[as.POSIXlt(days)$wday %in% 1:5][1:90]
drift <- c(rep(0.22, 28), rep(0, 30), rep(-1.9, 6), rep(0.12, 26))
vol_scale <- c(rep(0.55, 28), rep(0.40, 30), rep(1.10, 6), rep(0.60, 26))
close_px <- numeric(90)
open_px <- numeric(90)
level <- 66.8
for (i in seq_len(90)) {
  open_px[i] <- level + rnorm(1, 0, 0.12)
  pull <- if (i > 28 && i <= 58) (73.6 - open_px[i]) * 0.25 else 0
  close_px[i] <- open_px[i] + drift[i] + pull + rnorm(1, 0, vol_scale[i])
  level <- close_px[i]
}
df <- tibble::tibble(
  !!DATE   := days,
  !!OPEN   := round(open_px, 2),
  !!HIGH   := round(pmax(open_px, close_px) + abs(rnorm(90, 0, 0.35 * vol_scale)) + 0.05, 2),
  !!LOW    := round(pmin(open_px, close_px) - abs(rnorm(90, 0, 0.35 * vol_scale)) - 0.05, 2),
  !!CLOSE  := round(close_px, 2),
  !!VOLUME := round(14000 * vol_scale * exp(rnorm(90, 0, 0.25)) + 6000 * abs(close_px - open_px))
)

# Plot: reads only df and the constants above
unit <- if (grepl("\\(.*\\)", CLOSE)) sub(".*\\((.*)\\).*", "\\1", CLOSE) else ""
df <- df |>
  filter(!is.na(.data[[OPEN]]), !is.na(.data[[CLOSE]]), !is.na(.data[[HIGH]]), !is.na(.data[[LOW]])) |>
  mutate(direction = factor(if_else(.data[[CLOSE]] >= .data[[OPEN]], "Up day (close ≥ open)", "Down day"),
                            levels = c("Up day (close ≥ open)", "Down day")))

# Volume profile: each day's volume spread evenly from its low to its high, split by bin overlap
price_lo  <- min(df[[LOW]])
price_hi  <- max(df[[HIGH]])
bin_width <- (price_hi - price_lo) / N_BINS
bins <- tibble::tibble(
  lo  = price_lo + (seq_len(N_BINS) - 1) * bin_width,
  hi  = price_lo + seq_len(N_BINS) * bin_width,
  mid = (lo + hi) / 2
)
day_vol <- ifelse(is.na(df[[VOLUME]]), 0, df[[VOLUME]])
span <- df[[HIGH]] - df[[LOW]]
overlap <- outer(df[[HIGH]], bins$hi, pmin) - outer(df[[LOW]], bins$lo, pmax)
share <- pmax(overlap, 0) / ifelse(span > 0, span, 1)
point_bin <- pmin(floor((df[[LOW]] - price_lo) / bin_width) + 1, N_BINS)
share[span == 0, ] <- 0
share[cbind(which(span == 0), point_bin[span == 0])] <- 1
bins$volume <- colSums(share * day_vol)
total_volume <- sum(bins$volume)

# Point of control: largest bin; ties go to the bin nearest the range's middle, then the lower one
poc_candidates <- which(bins$volume == max(bins$volume))
poc <- poc_candidates[order(abs(bins$mid[poc_candidates] - (price_lo + price_hi) / 2), poc_candidates)][1]

# Value area: grow from the POC, adding the larger neighbour, until it holds VALUE_AREA_PCT
va_lo <- poc
va_hi <- poc
while (sum(bins$volume[va_lo:va_hi]) < VALUE_AREA_PCT * total_volume) {
  below <- if (va_lo > 1) bins$volume[va_lo - 1] else -Inf
  above <- if (va_hi < N_BINS) bins$volume[va_hi + 1] else -Inf
  take_above <- above > below || (above == below && (va_hi + 1 - poc) <= (poc - va_lo + 1))
  if (take_above) va_hi <- va_hi + 1 else va_lo <- va_lo - 1
}
va_share <- sum(bins$volume[va_lo:va_hi]) / total_volume
va_label <- sprintf("Value area · %.1f %% of volume", 100 * va_share)
bins <- bins |>
  mutate(zone = factor(if_else(row_number() >= va_lo & row_number() <= va_hi, va_label, "Outside value area"),
                       levels = c(va_label, "Outside value area")))
poc_price <- bins$mid[poc]
poc_label <- trimws(sprintf("POC %.2f %s", poc_price, unit))

price_scale <- function(...) {
  scale_y_continuous(limits = c(price_lo, price_hi), expand = expansion(mult = 0.02),
                     breaks = breaks_pretty(n = 8), ...)
}

base_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    legend.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.key         = element_rect(fill = PAGE_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_blank(),
    legend.position    = "bottom"
  )

half_body <- 0.34 * as.numeric(median(diff(sort(df[[DATE]]))))
candles <- ggplot(df) +
  geom_hline(yintercept = poc_price, color = INK, linewidth = 0.45, linetype = "22") +
  geom_segment(aes(x = .data[[DATE]], xend = .data[[DATE]], y = .data[[LOW]], yend = .data[[HIGH]],
                   color = direction), linewidth = 0.45, show.legend = FALSE) +
  geom_rect(aes(xmin = .data[[DATE]] - half_body, xmax = .data[[DATE]] + half_body,
                ymin = pmin(.data[[OPEN]], .data[[CLOSE]]), ymax = pmax(.data[[OPEN]], .data[[CLOSE]]),
                fill = direction, color = direction), linewidth = 0.25) +
  scale_fill_manual(values = c(UP_COLOR, DOWN_COLOR), drop = FALSE) +
  scale_color_manual(values = c(UP_COLOR, DOWN_COLOR), drop = FALSE, guide = "none") +
  scale_x_date(date_breaks = "2 weeks", date_labels = "%d %b", expand = expansion(mult = 0.015)) +
  price_scale() +
  labs(x = DATE, y = if (nzchar(unit)) sprintf("Price (%s)", unit) else "Price") +
  base_theme

profile <- ggplot(bins) +
  geom_hline(yintercept = poc_price, color = INK, linewidth = 0.45, linetype = "22") +
  geom_rect(aes(xmin = 0, xmax = volume, ymin = lo, ymax = hi, fill = zone),
            color = PAGE_BG, linewidth = 0.2) +
  annotate("rect", xmin = 0, xmax = bins$volume[poc], ymin = bins$lo[poc], ymax = bins$hi[poc],
           fill = PROFILE_COLOR, color = INK, linewidth = 0.5) +
  scale_fill_manual(values = c(alpha(PROFILE_COLOR, 0.78), alpha(PROFILE_COLOR, 0.38)), drop = FALSE) +
  scale_x_continuous(limits = c(0, max(bins$volume) * 1.05), expand = expansion(mult = c(0, 0.02)),
                     breaks = breaks_pretty(n = 3), labels = label_number(scale_cut = cut_short_scale())) +
  price_scale(sec.axis = dup_axis(breaks = poc_price, labels = poc_label, name = NULL)) +
  labs(x = VOLUME, y = NULL) +
  base_theme +
  theme(
    axis.text.y.left   = element_blank(),
    axis.line.y        = element_blank(),
    axis.text.y.right  = element_text(color = INK, size = 9, face = "bold", margin = margin(l = 3)),
    axis.ticks.y.right = element_blank()
  )

p <- candles + profile +
  plot_layout(widths = c(2.4, 1), guides = "collect") +
  plot_annotation(
    title    = "candlestick-volume-profile · r · ggplot2 · anyplot.ai",
    subtitle = sprintf("Daily candles with the volume traded per price level · %d sessions · %d price bins",
                       nrow(df), N_BINS),
    theme = theme(
      plot.background = element_rect(fill = PAGE_BG, color = NA),
      plot.title      = element_text(color = INK, size = 12, face = "bold"),
      plot.subtitle   = element_text(color = INK_SOFT, size = 9),
      legend.position = "bottom"
    )
  ) &
  theme(legend.position = "bottom", plot.background = element_rect(fill = PAGE_BG, color = NA))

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

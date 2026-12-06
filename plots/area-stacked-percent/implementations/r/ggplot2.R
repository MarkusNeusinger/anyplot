#' anyplot.ai
#' area-stacked-percent: 100% Stacked Area Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
QUARTER <- "Quarter"                 # role: time
VENDOR  <- "Vendor"                  # role: category
REVENUE <- "Revenue (USD billion)"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("market.csv", check.names = FALSE)
# Cloud infrastructure revenue by vendor, quarterly, 2020-2024
set.seed(42)
quarters <- seq(as.Date("2020-01-01"), as.Date("2024-10-01"), by = "quarter")
vendors <- c("Nimbus", "Stratus", "Cumulus", "Aether", "Zephyr")
n_periods <- length(quarters)

trend <- rbind(
  cumsum(rnorm(n_periods, mean = 1.4, sd = 1.0)) + 30,
  cumsum(rnorm(n_periods, mean = 0.6, sd = 1.0)) + 22,
  cumsum(rnorm(n_periods, mean = -0.2, sd = 1.0)) + 20,
  cumsum(rnorm(n_periods, mean = -0.9, sd = 1.0)) + 16,
  cumsum(rnorm(n_periods, mean = -1.1, sd = 1.0)) + 12
)
trend[trend < 2] <- 2

df <- tibble::tibble(
  !!QUARTER := rep(quarters, times = length(vendors)),
  !!VENDOR  := factor(rep(vendors, each = n_periods), levels = vendors),
  !!REVENUE := as.vector(t(trend))
)

# Plot: reads only df and the constants above
# Direct end-of-line labels replace the side legend. Stacking order is
# reverse-factor (bottom-to-top: E, D, C, B, A), so cumulative shares are
# computed in that same order to land labels on the right band.
last_quarter <- max(df[[QUARTER]])
label_df <- df %>%
  filter(.data[[QUARTER]] == last_quarter) %>%
  mutate(pct = .data[[REVENUE]] / sum(.data[[REVENUE]])) %>%
  arrange(desc(.data[[VENDOR]])) %>%
  mutate(ymax = cumsum(pct), ymin = ymax - pct, ymid = (ymin + ymax) / 2) %>%
  arrange(ymid)

# Nudge overlapping labels apart (thin bands, e.g. Vendor D/E, sit within a
# text-height of each other) so labels never collide, and keep the bottom
# label clear of the 0% axis line.
min_gap <- 0.06
label_df$ylabel <- label_df$ymid
label_df$ylabel[1] <- max(label_df$ylabel[1], 0.04)
for (i in seq_len(nrow(label_df))[-1]) {
  if (label_df$ylabel[i] - label_df$ylabel[i - 1] < min_gap) {
    label_df$ylabel[i] <- label_df$ylabel[i - 1] + min_gap
  }
}
label_df$label_x <- last_quarter + 45

title_text <- "Cloud Market Share · area-stacked-percent · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1.0, 67 / nchar(title_text)))

p <- ggplot(df, aes(x = .data[[QUARTER]], y = .data[[REVENUE]], fill = .data[[VENDOR]])) +
  geom_area(position = "fill", color = PAGE_BG, linewidth = 0.3) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  geom_segment(
    data = label_df,
    aes(x = last_quarter, xend = label_x, y = ymid, yend = ylabel, color = .data[[VENDOR]]),
    inherit.aes = FALSE, linewidth = 0.35
  ) +
  geom_text(
    data = label_df,
    aes(x = label_x, y = ylabel, label = .data[[VENDOR]], color = .data[[VENDOR]]),
    inherit.aes = FALSE, hjust = 0, size = 3, fontface = "bold"
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, guide = "none") +
  scale_y_continuous(labels = scales::percent_format(), expand = c(0, 0)) +
  scale_x_date(
    expand = c(0, 0),
    date_labels = "%Y", date_breaks = "1 year"
  ) +
  coord_cartesian(xlim = range(df[[QUARTER]]), expand = FALSE, clip = "off") +
  labs(
    title = title_text,
    x = QUARTER,
    y = "Market Share (%)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    legend.position     = "none",
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor    = element_blank(),
    panel.grid.major.x  = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    axis.ticks          = element_blank(),
    plot.title          = element_text(color = INK, size = title_fontsize),
    plot.margin         = margin(t = 5, r = 85, b = 5, l = 5)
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

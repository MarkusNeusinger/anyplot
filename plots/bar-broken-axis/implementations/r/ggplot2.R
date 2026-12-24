#' anyplot.ai
#' bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: a single series uses position 1 alone
BRAND <- "#009E73"

# Columns: set these to your table's column names
DEPOT  <- "Depot"                    # role: category
PARCEL <- "Parcels held overnight"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("depots.csv", check.names = FALSE)
df <- tibble::tibble(
  !!DEPOT := c("Riverside Hub", "North Gate Depot", "Harbor Terminal", "Airport Cargo Center",
               "Eastfield Sorting Center", "Millbrook", "Lakeside Depot", "Old Town",
               "Westpark Logistics Park"),
  !!PARCEL := c(14, 26, 0, 38, 812, 19, 31, 8, 23)
)

# Plot: reads only df and the constants above
df <- df |> mutate(pos = seq_len(n()))
values <- sort(df[[PARCEL]][!is.na(df[[PARCEL]])])

# The break sits in the widest gap between the sorted values, on whole ticks clearly inside it
split <- which.max(diff(values))
low_max <- values[split]
high_min <- values[split + 1]
high_max <- max(values)
step <- diff(pretty(c(0, low_max), n = 5))[1]
lower_lim <- (floor(low_max / step) + 2) * step
upper_lim <- (ceiling(high_min / step) - 2) * step
axis_top <- high_max + 1.5 * step
lower_lim <- max(lower_lim, ceiling((axis_top - upper_lim) / step) * step)  # lower part >= half the axis
has_break <- upper_lim - lower_lim >= 2 * step
if (!has_break) {
  step <- diff(pretty(c(0, high_max), n = 6))[1]
  lower_lim <- axis_top
  upper_lim <- axis_top
}
gap <- if (has_break) 0.1 * (lower_lim + axis_top - upper_lim) else 0
to_axis <- function(v) ifelse(has_break & v >= upper_lim, v - upper_lim + lower_lim + gap, v)

y_top <- to_axis(axis_top)
cut_dy <- 0.22 * gap                  # rise of each cut across half a bar
bar_half <- 0.35
cut_low <- lower_lim
cut_high <- lower_lim + gap
slash_ext <- 0.07

df <- df |> mutate(cut = has_break & !is.na(.data[[PARCEL]]) & .data[[PARCEL]] >= upper_lim,
                   shown = to_axis(.data[[PARCEL]]))
whole <- df |> filter(!cut)
cut_bars <- df |> filter(cut)

# Pieces of a cut bar: the lower one ends in a slanted cut, the upper one starts in a parallel one
pieces <- bind_rows(
  tibble::tibble(
    piece = rep(sprintf("low%s", cut_bars$pos), each = 4),
    x = as.vector(rbind(cut_bars$pos - bar_half, cut_bars$pos + bar_half,
                        cut_bars$pos + bar_half, cut_bars$pos - bar_half)),
    y = rep(c(0, 0, cut_low + cut_dy, cut_low - cut_dy), times = nrow(cut_bars))
  ),
  tibble::tibble(
    piece = rep(sprintf("high%s", cut_bars$pos), each = 4),
    x = as.vector(rbind(cut_bars$pos - bar_half, cut_bars$pos + bar_half,
                        cut_bars$pos + bar_half, cut_bars$pos - bar_half)),
    y = as.vector(rbind(rep(cut_high - cut_dy, nrow(cut_bars)), rep(cut_high + cut_dy, nrow(cut_bars)),
                        cut_bars$shown, cut_bars$shown))
  )
)

# Break marks: the same slope on the bars and on the axis, one at each cut end
slope <- cut_dy / bar_half
axis_x <- 0.4
axis_half <- 0.08
bar_marks <- tibble::tibble(
  x = rep(cut_bars$pos - bar_half - slash_ext, 2),
  xend = rep(cut_bars$pos + bar_half + slash_ext, 2),
  y = rep(c(cut_low, cut_high), each = nrow(cut_bars)) - slope * (bar_half + slash_ext),
  yend = rep(c(cut_low, cut_high), each = nrow(cut_bars)) + slope * (bar_half + slash_ext)
)
axis_marks <- tibble::tibble(
  x = axis_x - axis_half, xend = axis_x + axis_half,
  y = c(cut_low, cut_high) - slope * axis_half * 2.5,
  yend = c(cut_low, cut_high) + slope * axis_half * 2.5
)[seq_len(2 * has_break), ]
axis_line <- if (has_break) {
  tibble::tibble(y = c(0, cut_high), yend = c(cut_low, y_top))
} else {
  tibble::tibble(y = 0, yend = y_top)
}

lower_breaks <- seq(0, lower_lim, by = step)
upper_breaks <- if (has_break) seq(upper_lim, axis_top, by = step) else numeric(0)
tick_values <- unique(c(lower_breaks, upper_breaks))
label_gap <- 0.012 * y_top

skip_text <- if (has_break) {
  sprintf("Axis skips %s to %s %s", comma(lower_lim), comma(upper_lim), tolower(PARCEL))
} else {
  NULL
}
plot_title <- "Parcels Held Overnight · bar-broken-axis · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot() +
  geom_col(data = whole, aes(x = pos, y = shown), fill = BRAND, width = 2 * bar_half) +
  geom_polygon(data = pieces, aes(x = x, y = y, group = piece), fill = BRAND) +
  geom_segment(data = bar_marks, aes(x = x, xend = xend, y = y, yend = yend),
               color = INK_SOFT, linewidth = 0.9, lineend = "round") +
  geom_segment(data = axis_line, aes(x = axis_x, xend = axis_x, y = y, yend = yend),
               color = INK_SOFT, linewidth = 0.5) +
  geom_segment(data = axis_marks, aes(x = x, xend = xend, y = y, yend = yend),
               color = INK_SOFT, linewidth = 0.9, lineend = "round") +
  geom_text(data = df |> filter(!is.na(shown)),
            aes(x = pos, y = shown + label_gap, label = comma(.data[[PARCEL]])),
            vjust = 0, size = 3.2, fontface = "bold", color = INK) +
  scale_x_continuous(breaks = df$pos, labels = label_wrap(12)(df[[DEPOT]])) +
  scale_y_continuous(breaks = to_axis(tick_values), labels = comma(tick_values)) +
  coord_cartesian(xlim = c(axis_x, nrow(df) + 0.6), ylim = c(0, y_top), expand = FALSE, clip = "off") +
  labs(title = plot_title, subtitle = skip_text, x = DEPOT, y = PARCEL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.title.x       = element_text(margin = margin(t = 8)),
    axis.title.y       = element_text(margin = margin(r = 8)),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.text.x        = element_text(lineheight = 0.95, margin = margin(t = 4)),
    axis.text.y.left   = element_text(margin = margin(r = 10)),
    plot.title         = element_text(color = INK, size = title_size, face = "bold"),
    plot.subtitle      = element_text(color = INK_SOFT, size = 9, margin = margin(b = 10)),
    plot.margin        = margin(14, 18, 10, 14)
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

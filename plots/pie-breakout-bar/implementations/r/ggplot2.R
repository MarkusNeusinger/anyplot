#' anyplot.ai
#' pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
INK_DARK    <- "#1A1A17"  # the theme's two inks, picked per fill by contrast
INK_LIGHT   <- "#F0EFE8"

# Imprint palette: all eight positions, the largest slice first
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
N_BAR         <- 4      # how many of the smallest categories move to the bar
EXPLODE       <- 0.06   # pull of the merged slice, in pie radii
BAR_GAP       <- 0.62   # gap between the pie's rim and the bar, in pie radii
BAR_WIDTH     <- 0.95   # bar width, in pie radii
SHADE_RANGE   <- if (THEME == "light") c(0.30, -0.45) else c(0.50, -0.20)  # tint (+) to shade (-)
INSIDE_MIN_H  <- 0.27   # segment height below which its label moves right of the bar
LABEL_GAP     <- 0.17   # minimum vertical spacing of labels right of the bar
CHAR_W        <- 0.043  # approximate width of one label character, in pie radii

rel_lum <- function(hex) {
  ch <- grDevices::col2rgb(hex)[, 1] / 255
  ch <- ifelse(ch <= 0.04045, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
  sum(c(0.2126, 0.7152, 0.0722) * ch)
}
best_ink <- function(fill) {
  l <- rel_lum(fill)
  dark  <- (l + 0.05) / (rel_lum(INK_DARK) + 0.05)
  light <- (rel_lum(INK_LIGHT) + 0.05) / (l + 0.05)
  if (dark >= light) INK_DARK else INK_LIGHT
}
mix_hex <- function(hex, t) {
  rgb <- grDevices::col2rgb(hex)[, 1]
  target <- if (t >= 0) 255 else 0
  out <- rgb + (target - rgb) * abs(t)
  grDevices::rgb(out[1], out[2], out[3], maxColorValue = 255)
}

# Columns: set these to your table's column names
CAUSE <- "Downtime cause"    # role: category
HOURS <- "Downtime (hours)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("downtime.csv", check.names = FALSE)
df <- tibble(
  !!CAUSE := c("Die changeover", "Machine breakdowns", "Material shortage",
               "Quality holds", "Sensor faults", "Operator training", "Software updates"),
  !!HOURS := c(52.0, 31.5, 18.0, 6.4, 4.6, 3.2, 1.8)
)

# Plot: reads only df and the constants above
cats <- df |>
  filter(!is.na(.data[[HOURS]]), .data[[HOURS]] > 0) |>
  arrange(desc(.data[[HOURS]]))
vals  <- cats[[HOURS]]
names <- as.character(cats[[CAUSE]])
n     <- length(vals)
total <- sum(vals)

# The smallest N_BAR move to the bar; a tie with the last one moved moves too
n_bar <- min(N_BAR, n - 1)
while (n_bar < n - 1 && vals[n - n_bar] == vals[n - n_bar + 1]) n_bar <- n_bar + 1
n_pie   <- n - n_bar
pie_idx <- seq_len(n_pie)
bar_idx <- (n_pie + 1):n
other   <- sum(vals[bar_idx])
pct     <- function(v) sprintf("%.1f%%", 100 * v / total)

# Pie: unit radius, merged slice centred on 0 rad (pointing at the bar),
# the other slices clockwise from its lower edge, the largest first
half <- pi * other / total
pie_shares <- vals[pie_idx] / total
ends   <- -half - 2 * pi * cumsum(pie_shares)
starts <- c(-half, head(ends, -1))
slices <- tibble(
  name  = c(names[pie_idx], "Other"),
  value = c(vals[pie_idx], other),
  from  = c(starts, -half),
  to    = c(ends, half),
  dx    = c(rep(0, n_pie), EXPLODE),
  fill  = IMPRINT_PALETTE[seq_len(n_pie + 1)]
)
slice_poly <- bind_rows(lapply(seq_len(nrow(slices)), function(i) {
  a <- seq(slices$from[i], slices$to[i], length.out = max(3, ceiling(abs(slices$to[i] - slices$from[i]) * 120)))
  tibble(id = i, x = c(0, cos(a), 0) + slices$dx[i], y = c(0, sin(a), 0))
}))
slices <- slices |>
  mutate(
    mid   = (from + to) / 2,
    r_lab = 0.62,
    lx    = r_lab * cos(mid) + dx,
    ly    = r_lab * sin(mid),
    label = paste0(vapply(name, \(s) paste(strwrap(s, width = 11), collapse = "\n"), ""), "\n", pct(value)),
    ink   = vapply(fill, best_ink, "")
  )

# Bar: upright, centred on the pie's middle height, taller than the merged
# slice's corner span and no taller than the diameter
corner_x <- cos(half) + EXPLODE
corner_y <- sin(half)
bar_h  <- min(2, max(1.6, 2.3 * corner_y))
bar_x0 <- 1 + BAR_GAP
bar_x1 <- bar_x0 + BAR_WIDTH
merged_fill <- IMPRINT_PALETTE[n_pie + 1]
seg <- tibble(
  name  = names[bar_idx],
  value = vals[bar_idx]
) |>
  mutate(
    h     = bar_h * value / other,
    ytop  = bar_h / 2 - cumsum(h) + h,
    ybot  = ytop - h,
    ymid  = (ytop + ybot) / 2,
    fill  = vapply(seq(SHADE_RANGE[2], SHADE_RANGE[1], length.out = n()), \(t) mix_hex(merged_fill, t), ""),
    ink   = vapply(fill, best_ink, ""),
    label = paste0(name, "\n", pct(value)),
    inside = h >= INSIDE_MIN_H & nchar(name) * CHAR_W <= BAR_WIDTH * 0.92
  )

# Labels right of the bar keep at least LABEL_GAP apart, top to bottom
outside <- seg |> filter(!inside) |> arrange(desc(ymid))
if (nrow(outside) > 0) {
  outside$ly <- outside$ymid
  for (i in seq_len(nrow(outside))[-1]) {
    outside$ly[i] <- min(outside$ly[i], outside$ly[i - 1] - LABEL_GAP)
  }
  outside$lx <- bar_x1 + 0.16
}

connectors <- tibble(
  x    = c(corner_x, corner_x),
  y    = c(corner_y, -corner_y),
  xend = c(bar_x0, bar_x0),
  yend = c(bar_h / 2, -bar_h / 2)
)

longest_out <- if (nrow(outside) > 0) max(nchar(outside$name)) else 0
x_max <- bar_x1 + 0.25 + max(longest_out * CHAR_W, 0.3)

title <- "Press Line Downtime by Cause · pie-breakout-bar · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_polygon(data = slice_poly, aes(x = x, y = y, group = id),
               fill = rep(slices$fill, table(slice_poly$id)), color = PAGE_BG, linewidth = 0.6) +
  geom_rect(data = seg, aes(xmin = bar_x0, xmax = bar_x1, ymin = ybot, ymax = ytop),
            fill = seg$fill, color = PAGE_BG, linewidth = 0.4) +
  geom_segment(data = connectors, aes(x = x, y = y, xend = xend, yend = yend),
               color = INK_MUTED, linewidth = 0.45) +
  geom_text(data = slices, aes(x = lx, y = ly, label = label),
            color = slices$ink, size = 3.3, lineheight = 0.9, fontface = "bold") +
  geom_text(data = filter(seg, inside), aes(x = (bar_x0 + bar_x1) / 2, y = ymid, label = label),
            color = filter(seg, inside)$ink, size = 2.9, lineheight = 0.9)

if (nrow(outside) > 0) {
  p <- p +
    geom_segment(data = outside, aes(x = bar_x1, y = ymid, xend = lx - 0.04, yend = ly),
                 color = INK_MUTED, linewidth = 0.35) +
    geom_text(data = outside, aes(x = lx, y = ly, label = label),
              color = INK_SOFT, size = 2.9, lineheight = 0.9, hjust = 0)
}

p <- p +
  coord_fixed(xlim = c(-1.12, x_max), ylim = c(-1.08, 1.08), expand = FALSE, clip = "off") +
  labs(title = title) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = title_size, face = "bold",
                                    hjust = 0.5, margin = margin(b = 10)),
    plot.margin      = margin(14, 20, 14, 20)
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

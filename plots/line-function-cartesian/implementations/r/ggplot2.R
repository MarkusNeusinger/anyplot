#' anyplot.ai
#' line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.08)
ASYMPTOTE   <- alpha(INK, 0.5)
BRAND       <- "#009E73"  # Imprint palette position 1, the one curve colour

# Constants
# Key-point vocabulary of the spec's `point` column
ROOT        <- "root"
Y_INTERCEPT <- "y-intercept"
MAXIMUM     <- "maximum"
MINIMUM     <- "minimum"
# The function f(x) = x^3 / (x^2 - POLE_SQ) over a fixed x range
POLE_SQ <- 3
X_MIN   <- -5.5
X_MAX   <- 5.5
f       <- function(x) x^3 / (x^2 - POLE_SQ)
# Asymptotes follow from the formula: poles at the zeros of the denominator, and
# the oblique line y = x, the quotient of x^3 by x^2 - POLE_SQ (remainder tends to 0)
POLES      <- c(-1, 1) * sqrt(POLE_SQ)
OBLIQUE_A  <- 1
OBLIQUE_B  <- 0
OBLIQUE_TEXT <- "y = x"
FORMULA_TEXT <- sprintf("f(x) = x³ / (x² − %g)", POLE_SQ)

# Columns: set these to your table's column names
SEGMENT <- "segment"  # role: segment
X       <- "x"        # role: x
Y       <- "y"        # role: y
POINT   <- "point"    # role: point

# Data: replace this block with your own table, for example df <- read.csv("function.csv")
edges  <- c(X_MIN, POLES, X_MAX)
gap    <- 1e-3        # how close the sampled x values come to a pole
n_rows <- 500
# Turning points: zeros of f'(x) = x^2 (x^2 - 3 POLE_SQ) / (x^2 - POLE_SQ)^2
turns  <- c(-1, 1) * sqrt(3 * POLE_SQ)
h      <- 1e-3
key_all <- bind_rows(
  tibble(x = 0, name = ROOT),          # zero of the numerator x^3
  tibble(x = 0, name = Y_INTERCEPT),   # f(0)
  tibble(x = turns[f(turns) > f(turns - h) & f(turns) > f(turns + h)], name = MAXIMUM),
  tibble(x = turns[f(turns) < f(turns - h) & f(turns) < f(turns + h)], name = MINIMUM)
)
rows <- list()
for (i in seq_len(length(edges) - 1)) {
  lo <- edges[i] + if (i > 1) gap else 0
  hi <- edges[i + 1] - if (i < length(edges) - 1) gap else 0
  grid_x <- lo + (hi - lo) * (1 - cos(pi * seq(0, 1, length.out = n_rows))) / 2
  key <- key_all |>
    filter(x > lo, x < hi) |>
    group_by(x) |>
    summarise(name = paste(name, collapse = ", "), .groups = "drop")
  plain <- grid_x[!round(grid_x, 9) %in% round(key$x, 9)]
  rows[[i]] <- tibble(segment = i, x = c(plain, key$x),
                      point = c(rep("", length(plain)), key$name)) |>
    mutate(y = f(x)) |>
    arrange(x)
}
df <- bind_rows(rows) |>
  transmute(!!SEGMENT := segment, !!X := x, !!Y := y, !!POINT := point)

# Plot: reads only df and the constants above
curve <- df |> filter(is.finite(.data[[X]]), is.finite(.data[[Y]]))
keys  <- curve |> filter(!is.na(.data[[POINT]]), .data[[POINT]] != "")

# Plotted range: the whole x domain; the vertical range keeps every key point
# clear while the pieces run off the top and bottom next to the poles
x_lim  <- range(curve[[X]])
y_top  <- 2.4 * max(abs(keys[[Y]]), na.rm = TRUE)
y_lim  <- c(-y_top, y_top)
x_span <- diff(x_lim)
y_span <- diff(y_lim)

fmt_num <- function(v) {
  v <- ifelse(abs(v) < 0.01 & v != 0, signif(v, 2), round(v, 2))
  s <- sub("\\.?0+$", "", sprintf("%.6f", v + 0))
  sub("^-", "−", s)
}

# Key-point labels: turning points sit beside their arch or bowl, a point on the
# x-axis gets its label up and to the right with a leader line
keys <- keys |>
  mutate(
    turning = grepl(MAXIMUM, .data[[POINT]]) | grepl(MINIMUM, .data[[POINT]]),
    on_axis = !turning,
    name    = sub(paste0("^", ROOT, ", ", Y_INTERCEPT, "$"), paste(ROOT, "and", Y_INTERCEPT),
                  .data[[POINT]]),
    name    = ifelse(turning, paste("local", name), name),
    label   = paste0(name, "\n", sprintf("(%s, %s)", fmt_num(.data[[X]]), fmt_num(.data[[Y]]))),
    lx      = ifelse(on_axis, 0.012 * x_span, .data[[X]]),
    ly      = ifelse(on_axis, 0.12 * y_span,
                     .data[[Y]] + ifelse(grepl(MINIMUM, .data[[POINT]]), 1, -1) * 0.05 * y_span),
    hjust   = ifelse(on_axis, 0, 0.5),
    vjust   = ifelse(on_axis, 0, ifelse(grepl(MINIMUM, .data[[POINT]]), 0, 1))
  )
leaders <- filter(keys, on_axis)

# Axis ticks beside the axis lines; a label that the curve or an asymptote would
# run through is left out
x_breaks <- setdiff(seq(-4, 4, by = 2), 0)
y_breaks <- setdiff(seq(-10, 10, by = 5), 0)
x_tick_hw <- 0.02 * x_span
x_tick_h  <- 0.07 * y_span
y_tick_w  <- 0.05 * x_span
y_tick_hh <- 0.03 * y_span
box_hit <- function(x0, x1, y0, y1) {
  on_curve <- any(curve[[X]] >= x0 & curve[[X]] <= x1 & curve[[Y]] >= y0 & curve[[Y]] <= y1)
  on_pole  <- any(POLES >= x0 & POLES <= x1)
  on_slant <- OBLIQUE_A * c(x0, x1) + OBLIQUE_B
  on_line  <- min(on_slant) <= y1 && max(on_slant) >= y0
  on_curve || on_pole || on_line
}
x_ticks <- tibble(at = x_breaks) |>
  rowwise() |>
  filter(!box_hit(at - x_tick_hw, at + x_tick_hw, -x_tick_h, 0)) |>
  ungroup() |>
  mutate(val = -0.02 * y_span)
y_ticks <- tibble(val = y_breaks) |>
  rowwise() |>
  filter(!box_hit(-y_tick_w, 0, val - y_tick_hh, val + y_tick_hh)) |>
  ungroup() |>
  mutate(at = -0.014 * x_span)

# Asymptote lines and their equations, each beside its own line
asym_v <- tibble(at = POLES,
                 label = paste0("x = ", ifelse(POLES < 0, "−", ""), "√", POLE_SQ),
                 lx = POLES + c(1, -1) * 0.012 * x_span,
                 ly = c(-1, 1) * (y_lim[2] - 0.045 * y_span),
                 hjust = c(0, 1), vjust = c(0, 1))
asym_o <- tibble(at = x_lim, val = OBLIQUE_A * x_lim + OBLIQUE_B)
oblique_label <- tibble(
  label = OBLIQUE_TEXT,
  lx = 0.66 * x_lim[2], ly = OBLIQUE_A * 0.66 * x_lim[2] - 0.06 * y_span)

axis_arrow  <- arrow(length = unit(0.12, "in"), angle = 22, type = "closed")
title_text  <- "line-function-cartesian · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Axes through the origin, arrowheads on the positive side, names beside them
  annotate("segment", x = x_lim[1], xend = x_lim[2], y = 0, yend = 0,
           colour = INK_SOFT, linewidth = 0.5, arrow = axis_arrow, arrow.fill = INK_SOFT) +
  annotate("segment", x = 0, xend = 0, y = y_lim[1], yend = y_lim[2],
           colour = INK_SOFT, linewidth = 0.5, arrow = axis_arrow, arrow.fill = INK_SOFT) +
  annotate("text", x = x_lim[2] - 0.03 * x_span, y = -0.035 * y_span, label = X,
           hjust = 1, vjust = 1, colour = INK, size = 3.8, fontface = "italic") +
  annotate("text", x = 0.014 * x_span, y = y_lim[2] - 0.02 * y_span, label = Y,
           hjust = 0, vjust = 1, colour = INK, size = 3.8, fontface = "italic") +
  annotate("text", x = -0.008 * x_span, y = -0.02 * y_span, label = "0",
           hjust = 1, vjust = 1, colour = INK_SOFT, size = 2.9) +
  geom_text(data = x_ticks, aes(x = at, y = val, label = fmt_num(at)),
            colour = INK_SOFT, size = 2.9, vjust = 1) +
  geom_text(data = y_ticks, aes(x = at, y = val, label = fmt_num(val)),
            colour = INK_SOFT, size = 2.9, hjust = 1) +
  # Asymptotes: dashed, lighter than the curve, each labelled with its equation
  geom_vline(data = asym_v, aes(xintercept = at), colour = ASYMPTOTE,
             linewidth = 0.55, linetype = "dashed") +
  geom_path(data = asym_o, aes(x = at, y = val), colour = ASYMPTOTE,
            linewidth = 0.55, linetype = "dashed") +
  geom_text(data = asym_v, aes(x = lx, y = ly, label = label, hjust = hjust, vjust = vjust),
            colour = INK_SOFT, size = 3.0) +
  geom_text(data = oblique_label, aes(x = lx, y = ly, label = label),
            colour = INK_SOFT, size = 3.0, hjust = 0) +
  # Each piece on its own, never joined across a pole
  geom_path(data = curve, aes(x = .data[[X]], y = .data[[Y]], group = .data[[SEGMENT]]),
            colour = BRAND, linewidth = 1.3, lineend = "butt") +
  geom_segment(data = leaders, aes(x = .data[[X]], y = .data[[Y]], xend = lx, yend = ly),
               colour = INK_SOFT, linewidth = 0.3) +
  # Key points as opaque filled markers on top of the axes
  geom_point(data = keys, aes(x = .data[[X]], y = .data[[Y]]),
             shape = 21, size = 3.6, stroke = 1.1, colour = BRAND, fill = BRAND) +
  geom_text(data = keys, aes(x = lx, y = ly, label = label, hjust = hjust, vjust = vjust),
            colour = INK, size = 3.0, lineheight = 1.0) +
  # The formula, once, in the open lower right
  annotate("text", x = 0.45 * x_lim[2], y = -0.5 * y_lim[2], label = FORMULA_TEXT,
           hjust = 0, vjust = 0.5, colour = INK, size = 3.6, fontface = "italic") +
  scale_x_continuous(breaks = x_breaks) +
  scale_y_continuous(breaks = y_breaks) +
  coord_cartesian(xlim = x_lim, ylim = y_lim, expand = FALSE, clip = "on") +
  labs(title = title_text, x = NULL, y = NULL) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, colour = NA),
    panel.grid.major = element_line(colour = GRID, linewidth = 0.3),
    plot.title       = element_text(colour = INK, size = 12, face = "bold",
                                    hjust = 0.5, margin = margin(b = 8)),
    plot.margin      = margin(14, 18, 14, 18)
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

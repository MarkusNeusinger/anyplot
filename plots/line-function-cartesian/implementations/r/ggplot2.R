#' anyplot.ai
#' line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-25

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
BRAND       <- "#009E73"  # Imprint palette position 1, the one curve colour

# Constants
# Key-point vocabulary of the spec's `point` column
MAXIMUM  <- "local maximum"
MINIMUM  <- "local minimum"
ROOT     <- "root"
Y_INTERC <- "y-intercept"
# The function f(x) = x^3 / (x^2 - DENOM), plotted for x from -X_EDGE to X_EDGE.
# Polynomial division gives x + DENOM * x / (x^2 - DENOM): oblique asymptote y = x,
# vertical asymptotes where the denominator vanishes.
DENOM  <- 3
X_EDGE <- 5.5
POLE   <- sqrt(DENOM)
f <- function(x) x^3 / (x^2 - DENOM)
FORMULA_TEXT <- "f(x) = x³ / (x² − 3)"

# Columns: set these to your table's column names
SEGMENT <- "segment"  # role: segment
X       <- "x"        # role: x
Y       <- "y"        # role: y
POINT   <- "point"    # role: point

# Data: replace this block with your own table, for example df <- read.csv("function.csv", check.names = FALSE)
# Sample points crowd towards each POLE, so that every piece leaves the plot there
approach <- function(len) exp(seq(log(0.002), log(len), length.out = 250))
grids <- list(
  -POLE - rev(approach(X_EDGE - POLE)),
  c(-POLE + approach(POLE), POLE - rev(approach(POLE))),
  POLE + approach(X_EDGE - POLE)
)
# Turning points from f'(x) = 0, i.e. x^2 (x^2 - 3 DENOM) = 0; roots from the numerator
turning_x <- c(-1, 1) * sqrt(3 * DENOM)
key <- bind_rows(
  tibble(x = 0, name = paste(ROOT, Y_INTERC, sep = ", ")),
  tibble(x = turning_x, name = ifelse(f(turning_x) < f(turning_x + 0.01), MINIMUM, MAXIMUM))
)
rows <- list()
for (i in seq_along(grids)) {
  gx <- grids[[i]]
  gx <- gx[gx >= -X_EDGE & gx <= X_EDGE]
  kp <- filter(key, x > min(gx), x < max(gx))
  rows[[i]] <- tibble(segment = i, x = c(gx[!gx %in% kp$x], kp$x),
                      point = c(rep("", sum(!gx %in% kp$x)), kp$name)) |>
    mutate(y = f(x)) |>
    arrange(x)
}
df <- bind_rows(rows) |>
  transmute(!!SEGMENT := segment, !!X := x, !!Y := y, !!POINT := point)

# Plot: reads only df and the constants above
curve <- df |> filter(is.finite(.data[[X]]), is.finite(.data[[Y]]))
keys  <- df |> filter(!is.na(.data[[POINT]]), .data[[POINT]] != "")

# Plotted range: the whole x domain, and a vertical range that keeps the turning
# points clear of the edge while the pieces run off at the POLEs
x_lim  <- range(curve[[X]])
y_top  <- 2.4 * max(abs(keys[[Y]]))
y_lim  <- c(-y_top, y_top)
x_span <- diff(x_lim)
y_span <- diff(y_lim)

fmt_num <- function(v) {
  v <- ifelse(abs(v) < 0.01 & v != 0, signif(v, 2), round(v, 2)) + 0
  s <- sub("\\.?0+$", "", sprintf("%.6f", v))
  sub("^-", "−", s)
}

# Asymptotes as lines: vertical at the POLEs, oblique from the division above
asym_v <- c(-POLE, POLE)
asym_o <- tibble(at_x = x_lim, at_y = x_lim)
asym_labels <- tibble(
  at_x  = c(-POLE - 0.012 * x_span, POLE + 0.012 * x_span, 0.80 * x_lim[2]),
  at_y  = c(0.42 * y_span, -0.40 * y_span, 0.80 * x_lim[2] - 0.04 * y_span),
  label = c(sprintf("x = −√%g", DENOM), sprintf("x = √%g", DENOM), "y = x"),
  hjust = c(1, 0, 0.5)
)

# Key-point labels: a maximum's label below its arch, a minimum's above its bowl,
# the origin's on three short lines in the gap between the y-axis and the POLE
label_lines <- function(nm, coords) {
  parts <- strsplit(nm, ", ", fixed = TRUE)[[1]]
  if (length(parts) > 1) parts <- c(paste(parts[-length(parts)], "and"), parts[length(parts)])
  paste(c(parts, coords), collapse = "\n")
}
keys <- keys |>
  mutate(
    coords = sprintf("(%s, %s)", fmt_num(.data[[X]]), fmt_num(.data[[Y]])),
    label  = vapply(seq_len(n()), \(i) {
      nm <- .data[[POINT]][i]
      if (grepl("maximum|minimum", nm)) paste0(nm, "\n", coords[i]) else label_lines(nm, coords[i])
    }, character(1)),
    is_min = grepl(MINIMUM, .data[[POINT]], fixed = TRUE),
    is_max = grepl(MAXIMUM, .data[[POINT]], fixed = TRUE),
    lx = case_when(is_min | is_max ~ .data[[X]], TRUE ~ 0.4 * POLE),
    ly = case_when(is_min ~ .data[[Y]] + 0.035 * y_span,
                   is_max ~ .data[[Y]] - 0.035 * y_span,
                   TRUE ~ 0.09 * y_span),
    vjust = ifelse(is_max, 1, 0)
  )

# Everything a tick label must stay clear of: the curve and the asymptotes
obstacle_x <- c(curve[[X]], rep(asym_v, each = 600), seq(x_lim[1], x_lim[2], length.out = 1200))
obstacle_y <- c(curve[[Y]], rep(seq(y_lim[1], y_lim[2], length.out = 600), 2),
                seq(x_lim[1], x_lim[2], length.out = 1200))
hits <- function(x0, x1, y0, y1) {
  any(obstacle_x >= x0 & obstacle_x <= x1 & obstacle_y >= y0 & obstacle_y <= y1)
}

# Axis ticks: labels beside the axis lines, left out where a line would cross them
x_breaks <- setdiff(seq(ceiling(x_lim[1]), floor(x_lim[2])), 0)
y_breaks <- setdiff(seq(ceiling(y_lim[1] / 5) * 5, floor(y_lim[2] / 5) * 5, by = 5), 0)
half_w   <- \(v) (nchar(fmt_num(v)) * 0.0085 + 0.006) * x_span
# An x tick label sits just below its axis, else just above, else a little further away
# on either side; it is left out only when all four places are crossed
tick_gaps <- c(0.02, -0.02, 0.07, -0.07) * y_span
tick_gap <- \(v) {
  for (g in tick_gaps) {
    box <- if (g > 0) c(-g - 0.06 * y_span, -g) else c(-g, -g + 0.06 * y_span)
    if (!hits(v - half_w(v), v + half_w(v), box[1], box[2])) return(g)
  }
  NA_real_
}
x_gaps  <- vapply(x_breaks, tick_gap, numeric(1))
x_ticks <- tibble(at = x_breaks, gap = x_gaps) |> filter(!is.na(gap))
y_ticks <- y_breaks[!vapply(y_breaks, \(v) hits(-(0.016 * x_span + 2 * half_w(v)), 0,
                                                 v - 0.03 * y_span, v + 0.03 * y_span), logical(1))]

axis_arrow <- arrow(length = unit(0.12, "in"), angle = 22, type = "closed")
title_text <- "line-function-cartesian · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Asymptotes: dashed, lighter than the curve
  geom_vline(xintercept = asym_v, colour = INK_SOFT, alpha = 0.7,
             linetype = "dashed", linewidth = 0.5) +
  geom_line(data = asym_o, aes(x = at_x, y = at_y), colour = INK_SOFT, alpha = 0.7,
            linetype = "dashed", linewidth = 0.5) +
  # Axes through the origin, arrowheads on the positive side, names beside them
  annotate("segment", x = x_lim[1], xend = x_lim[2], y = 0, yend = 0,
           colour = INK_SOFT, linewidth = 0.5, arrow = axis_arrow, arrow.fill = INK_SOFT) +
  annotate("segment", x = 0, xend = 0, y = y_lim[1], yend = y_lim[2],
           colour = INK_SOFT, linewidth = 0.5, arrow = axis_arrow, arrow.fill = INK_SOFT) +
  annotate("text", x = x_lim[2] - 0.005 * x_span, y = -0.035 * y_span, label = X,
           hjust = 1, vjust = 1, colour = INK, size = 3.6) +
  annotate("text", x = 0.012 * x_span, y = y_lim[2] - 0.01 * y_span, label = Y,
           hjust = 0, vjust = 1, colour = INK, size = 3.6) +
  annotate("text", x = -0.008 * x_span, y = -0.02 * y_span, label = "0",
           hjust = 1, vjust = 1, colour = INK_SOFT, size = 2.9) +
  annotate("text", x = x_ticks$at, y = -x_ticks$gap, label = fmt_num(x_ticks$at),
           vjust = ifelse(x_ticks$gap > 0, 1, 0), colour = INK_SOFT, size = 2.9) +
  annotate("text", x = -0.014 * x_span, y = y_ticks, label = fmt_num(y_ticks),
            hjust = 1, colour = INK_SOFT, size = 2.9) +
  # Asymptote equations beside their own lines
  geom_text(data = asym_labels, aes(x = at_x, y = at_y, label = label, hjust = hjust),
            colour = INK_SOFT, size = 3.0) +
  # Each piece on its own, never joined across a POLE
  geom_path(data = curve, aes(x = .data[[X]], y = .data[[Y]], group = .data[[SEGMENT]]),
            colour = BRAND, linewidth = 1.3, lineend = "butt") +
  # Key points filled, on top of the axes
  geom_point(data = keys, aes(x = .data[[X]], y = .data[[Y]]),
             shape = 21, size = 3.6, stroke = 1.1, colour = BRAND, fill = BRAND) +
  geom_text(data = keys, aes(x = lx, y = ly, label = label, vjust = vjust),
            colour = INK, size = 3.0, hjust = 0.5, lineheight = 1.0) +
  # The formula, once, in the open lower right of the plot area
  annotate("text", x = 0.40 * x_lim[2], y = -0.28 * y_span, label = FORMULA_TEXT,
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

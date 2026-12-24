#' anyplot.ai
#' line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 83/100 | Created: 2026-12-24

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
MAXIMUM    <- "maximum"
MINIMUM    <- "minimum"
OPEN_END   <- "open end"
FILLED_END <- "filled end"
# The function: profit of one harbour boat tour by the number of guests n.
# The ticket costs 90 EUR and drops by 1 EUR per guest (group discount), the
# tour has 1000 EUR fixed costs, and above 30 guests a second boat costs 600 EUR.
TICKET_PRICE  <- 90
DISCOUNT      <- 1
FIXED_COST    <- 1000
SECOND_BOAT   <- 600
BOAT_CAPACITY <- 30
MAX_GUESTS    <- 75
FORMULA_TEXT <- c(
  sprintf("P(n) = %dn − n² − %d   for 0 ≤ n ≤ %d",
          TICKET_PRICE, FIXED_COST, BOAT_CAPACITY),
  sprintf("P(n) = %dn − n² − %d   for n > %d",
          TICKET_PRICE, FIXED_COST + SECOND_BOAT, BOAT_CAPACITY)
)
profit <- function(n, cost) TICKET_PRICE * n - DISCOUNT * n^2 - cost

# Columns: set these to your table's column names
SEGMENT <- "Piece"                  # role: segment
X       <- "Guests n"               # role: x
Y       <- "Tour profit P (EUR)"    # role: y
POINT   <- "Key point"              # role: point

# Data: replace this block with your own table, for example df <- read.csv("function.csv", check.names = FALSE)
pieces <- list(
  list(lo = 0, hi = BOAT_CAPACITY, cost = FIXED_COST, n = 400),
  list(lo = BOAT_CAPACITY, hi = MAX_GUESTS, cost = FIXED_COST + SECOND_BOAT, n = 600)
)
rows <- list()
for (i in seq_along(pieces)) {
  pc <- pieces[[i]]
  grid_x <- seq(pc$lo, pc$hi, length.out = pc$n)
  # Key points from the formula: roots (quadratic formula), vertex, y-intercept, jump ends
  disc  <- TICKET_PRICE^2 - 4 * DISCOUNT * pc$cost
  roots <- if (disc >= 0) (TICKET_PRICE + c(-1, 1) * sqrt(disc)) / (2 * DISCOUNT) else numeric(0)
  key <- tibble(x = roots, name = "root")
  key <- bind_rows(key, tibble(x = TICKET_PRICE / (2 * DISCOUNT), name = MAXIMUM))
  if (pc$lo == 0) key <- bind_rows(key, tibble(x = 0, name = "y-intercept"))
  if (i > 1) key <- bind_rows(key, tibble(x = pc$lo, name = OPEN_END))
  if (i < length(pieces)) key <- bind_rows(key, tibble(x = pc$hi, name = FILLED_END))
  key <- key |>
    filter(x >= pc$lo, x <= pc$hi) |>
    group_by(x) |>
    summarise(name = paste(name, collapse = ", "), .groups = "drop")
  rows[[i]] <- tibble(segment = i, x = c(grid_x[!grid_x %in% key$x], key$x),
                      point = c(rep("", sum(!grid_x %in% key$x)), key$name)) |>
    mutate(y = profit(x, pc$cost)) |>
    arrange(x)
}
df <- bind_rows(rows) |>
  transmute(!!SEGMENT := segment, !!X := x, !!Y := y, !!POINT := point)

# Plot: reads only df and the constants above
curve <- df |> filter(is.finite(.data[[X]]), is.finite(.data[[Y]]))
keys  <- df |>
  filter(!is.na(.data[[POINT]]), .data[[POINT]] != "") |>
  mutate(open = grepl(OPEN_END, .data[[POINT]], fixed = TRUE))

# Plotted range: the whole x domain with room left of the y-axis, and a vertical
# range set by the key points so they stay clear while a steep piece runs off
x_rng  <- range(c(0, curve[[X]]))
x_span <- diff(x_rng)
x_lim  <- c(x_rng[1] - 0.10 * x_span, x_rng[2] + 0.13 * x_span)
y_ref  <- range(c(0, if (nrow(keys) > 0) keys[[Y]] else curve[[Y]]), na.rm = TRUE)
y_span <- max(diff(y_ref), 1)
y_lim  <- c(y_ref[1] - 0.22 * y_span, y_ref[2] + 0.22 * y_span)
x_span <- diff(x_lim)
y_span <- diff(y_lim)

fmt_num <- function(v) {
  v <- ifelse(abs(v) < 0.01 & v != 0, signif(v, 2), round(v, 2))
  s <- sub("\\.?0+$", "", sprintf("%.6f", v))
  sub("^-", "−", s)
}

# Key-point labels: side chosen from the local slope, so the label sits off the curve
keys <- keys |>
  rowwise() |>
  mutate(
    seg_rows = list(curve[curve[[SEGMENT]] == .data[[SEGMENT]], ]),
    first    = .data[[X]] <= min(seg_rows[[X]]),
    last     = .data[[X]] >= max(seg_rows[[X]]),
    slope    = {
      near <- seg_rows[abs(seg_rows[[X]] - .data[[X]]) <= 0.02 * x_span, ]
      if (nrow(near) > 1) unname(coef(lm(near[[Y]] ~ near[[X]]))[2]) else 0
    }
  ) |>
  ungroup() |>
  mutate(
    turning = grepl(MAXIMUM, .data[[POINT]]) | grepl(MINIMUM, .data[[POINT]]),
    hdir = case_when(turning ~ 0, last ~ -1, first ~ 1, slope > 0 ~ -1, TRUE ~ 1),
    vdir = case_when(grepl(MINIMUM, .data[[POINT]]) ~ -1, turning ~ 1,
                     slope * hdir > 0 ~ -1, TRUE ~ 1),
    is_end = grepl(OPEN_END, .data[[POINT]], fixed = TRUE) |
             grepl(FILLED_END, .data[[POINT]], fixed = TRUE),
    names = trimws(gsub(paste0(OPEN_END, "|", FILLED_END, "|,\\s*$|^,\\s*"), "", .data[[POINT]])),
    coords = sprintf("(%s, %s)", fmt_num(.data[[X]]), fmt_num(.data[[Y]])),
    label = ifelse(is_end & names == "", coords, paste(names, coords)),
    lx = .data[[X]] + hdir * 0.012 * x_span,
    ly = .data[[Y]] + vdir * 0.025 * y_span,
    hjust = case_when(hdir > 0 ~ 0, hdir < 0 ~ 1, TRUE ~ 0.5),
    vjust = ifelse(vdir > 0, 0, 1)
  )

# Axis ticks, labelled beside the axis lines; a label the curve would run
# through moves to the other side of its axis
x_breaks <- setdiff(scales::breaks_pretty(n = 8)(x_rng), 0)
x_breaks <- x_breaks[x_breaks > x_lim[1] & x_breaks <= max(curve[[X]])]
y_breaks <- setdiff(scales::breaks_pretty(n = 6)(y_lim), 0)
y_breaks <- y_breaks[y_breaks > y_lim[1] & y_breaks < y_lim[2]]
hits <- function(x0, x1, y0, y1) {
  any(curve[[X]] >= x0 & curve[[X]] <= x1 & curve[[Y]] >= y0 & curve[[Y]] <= y1)
}
x_tick_hw <- 0.02 * x_span
x_tick_h  <- 0.07 * y_span
x_ticks <- tibble(x = x_breaks) |>
  rowwise() |>
  mutate(below_hit = hits(x - x_tick_hw, x + x_tick_hw, -x_tick_h, 0)) |>
  ungroup() |>
  mutate(y = ifelse(below_hit, 0.02 * y_span, -0.02 * y_span), vjust = ifelse(below_hit, 0, 1))
# A key point on the x-axis whose label sits on the same side as a nearby
# tick label lifts its label further out, so both stay readable
tick_side <- ifelse(x_ticks$below_hit, 1, -1)
keys <- keys |>
  mutate(
    near_tick = abs(.data[[Y]]) < 0.03 * y_span &
      vapply(seq_along(vdir), \(i) any(abs(x_ticks$x - .data[[X]][i]) < 0.06 * x_span &
                                         tick_side == vdir[i]), logical(1)),
    ly = ifelse(near_tick, .data[[Y]] + vdir * 0.08 * y_span, ly)
  )
y_tick_w  <- 0.05 * x_span
y_tick_hh <- 0.025 * y_span
y_ticks <- tibble(y = y_breaks) |>
  rowwise() |>
  mutate(left_hit = hits(-y_tick_w, -1e-9 * x_span, y - y_tick_hh, y + y_tick_hh)) |>
  ungroup() |>
  mutate(x = ifelse(left_hit, 0.014 * x_span, -0.014 * x_span), hjust = ifelse(left_hit, 0, 1))

axis_arrow <- arrow(length = unit(0.12, "in"), angle = 22, type = "closed")
title_text <- "Boat Tour Profit with a Second Boat · line-function-cartesian · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title_text))))

p <- ggplot() +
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
  geom_text(data = x_ticks, aes(x = x, y = y, label = fmt_num(x), vjust = vjust),
            colour = INK_SOFT, size = 2.9) +
  geom_text(data = y_ticks, aes(x = x, y = y, label = fmt_num(y), hjust = hjust),
            colour = INK_SOFT, size = 2.9) +
  # Each piece on its own, never joined across the jump
  geom_path(data = curve, aes(x = .data[[X]], y = .data[[Y]], group = .data[[SEGMENT]]),
            colour = BRAND, linewidth = 1.3, lineend = "butt") +
  # Key points filled; the end that does not belong to the graph is a ring
  geom_point(data = filter(keys, !open), aes(x = .data[[X]], y = .data[[Y]]),
             shape = 21, size = 3.6, stroke = 1.1, colour = BRAND, fill = BRAND) +
  geom_point(data = filter(keys, open), aes(x = .data[[X]], y = .data[[Y]]),
             shape = 21, size = 3.6, stroke = 1.3, colour = BRAND, fill = PAGE_BG) +
  geom_text(data = keys, aes(x = lx, y = ly, label = label, hjust = hjust, vjust = vjust),
            colour = INK, size = 3.0) +
  # The formula, once, in the open lower right of the plot area
  annotate("text", x = x_lim[1] + 0.56 * x_span, y = y_lim[1] + 0.14 * y_span,
           label = paste(FORMULA_TEXT, collapse = "\n"), hjust = 0, vjust = 0.5,
           colour = INK, size = 3.4, lineheight = 1.25, fontface = "italic") +
  scale_x_continuous(breaks = x_breaks) +
  scale_y_continuous(breaks = y_breaks) +
  coord_cartesian(xlim = x_lim, ylim = y_lim, expand = FALSE, clip = "on") +
  labs(title = title_text, x = NULL, y = NULL) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, colour = NA),
    panel.grid.major = element_line(colour = GRID, linewidth = 0.3),
    plot.title       = element_text(colour = INK, size = title_size, face = "bold",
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

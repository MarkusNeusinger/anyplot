#' anyplot.ai
#' network-metro-schematic: Schematic Metro Map with Lines and Interchanges
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per metro line in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LW_MM       <- 72.27 / 96   # millimetres per ggplot2 linewidth unit
STROKE_LW   <- 2.6          # line stroke (linewidth units)
LABEL_SIZE  <- 2.8          # station names (mm, about 8 pt)
PANEL_W_MM  <- 7.7 * 25.4   # approximate drawing area of the 8 x 4.5 in canvas
PANEL_H_MM  <- 3.55 * 25.4

# Columns: set these to your table's column names
LINE       <- "Line"        # role: line
STOP_ORDER <- "Stop order"  # role: stop_order
STATION    <- "Station"     # role: station
GRID_EAST  <- "Grid east"   # role: x
GRID_NORTH <- "Grid north"  # role: y

# Data: replace this block with your own table, for example df <- read.csv("metro.csv", check.names = FALSE)
routes <- list(
  "Gulf Stream Line" = list(
    station = c("Lighthouse", "Fog Bank", "Kelp Gardens", "", "Mariners Hall", "Barometer Square",
                "Tide Gauge", "Current Quay", "Marine Institute", "Coral Bay", "Storm Point"),
    x = c(0, 2, 3, 4, 6, 8, 10, 12, 14, 16, 17),
    y = c(7, 7, 6, 5, 5, 5, 5, 5, 5, 5, 6)
  ),
  "Monsoon Line" = list(
    station = c("Anemometer Hill", "Rainfall Park", "Barometer Square", "Ferry Terminal", "",
                "Saltmarsh", "Breakwater"),
    x = c(8, 8, 8, 8, 8, 7, 6),
    y = c(9, 7, 5, 3, 2, 1, 0)
  ),
  "Trade Wind Line" = list(
    station = c("Sandbar", "Driftwood", "Seagrass Bay", "Harbor Master", "Barometer Square",
                "Weather Observatory", "", "Cirrus Point", "Echo Sounder", "Horizon Park"),
    x = c(4, 5, 6, 7, 8, 10, 11, 12, 14, 16),
    y = c(1, 2, 3, 4, 5, 7, 8, 8, 8, 8)
  ),
  "Jet Stream Line" = list(
    station = c("Ice Shelf", "Weather Observatory", "Tide Gauge", "Current Quay", "Marine Institute",
                "Plankton Lab", "Seabed Station"),
    x = c(10, 10, 10, 12, 14, 14, 14),
    y = c(9, 7, 5, 5, 5, 3, 1)
  )
)
df <- bind_rows(lapply(names(routes), \(name) tibble::tibble(
  !!LINE       := name,
  !!STOP_ORDER := seq_along(routes[[name]]$x),
  !!STATION    := routes[[name]]$station,
  !!GRID_EAST  := routes[[name]]$x,
  !!GRID_NORTH := routes[[name]]$y
)))

# Plot: reads only df and the constants above
net <- df |>
  filter(!is.na(.data[[GRID_EAST]]), !is.na(.data[[GRID_NORTH]]), !is.na(.data[[LINE]])) |>
  mutate(line = factor(.data[[LINE]], levels = unique(.data[[LINE]])),
         station = ifelse(is.na(.data[[STATION]]), "", as.character(.data[[STATION]])),
         x = as.numeric(.data[[GRID_EAST]]), y = as.numeric(.data[[GRID_NORTH]])) |>
  arrange(line, .data[[STOP_ORDER]])
lines <- levels(droplevels(net$line))
net$line <- factor(net$line, levels = lines)

# Scale: data units per millimetre on the page, from the network's extent
span_x  <- diff(range(net$x))
span_y  <- diff(range(net$y))
pad     <- 0.05 * max(span_x, span_y, 1e-9)
xlim    <- range(net$x) + c(-1, 1) * 0.14 * span_x
ylim    <- range(net$y) + c(-pad, pad)
unit_mm <- max(diff(xlim) / PANEL_W_MM, diff(ylim) / PANEL_H_MM)
stroke  <- STROKE_LW * LW_MM * unit_mm   # stroke width in data units
gap     <- stroke * 1.15                 # spacing of parallel strokes on shared track
tick    <- stroke * 0.75                 # how far a station tick reaches past the stroke
sym_r   <- stroke * 1.05                 # radius of the interchange symbol

# Segments between consecutive rows; a segment several lines share gets each line its own offset
segs <- net |>
  group_by(line) |>
  mutate(k = row_number(), x2 = lead(x), y2 = lead(y)) |>
  ungroup() |>
  filter(!is.na(x2), (x2 != x) | (y2 != y)) |>
  mutate(len = sqrt((x2 - x)^2 + (y2 - y)^2),
         dx = (x2 - x) / len, dy = (y2 - y) / len,
         flip = ifelse(dx < -1e-9 | (abs(dx) < 1e-9 & dy < 0), -1, 1),
         nx = -dy * flip, ny = dx * flip,
         key = ifelse(flip > 0, sprintf("%.6g,%.6g,%.6g,%.6g", x, y, x2, y2),
                      sprintf("%.6g,%.6g,%.6g,%.6g", x2, y2, x, y))) |>
  group_by(key) |>
  mutate(rank = match(as.integer(line), sort(unique(as.integer(line)))) - 1,
         offset = (rank - (n_distinct(line) - 1) / 2) * gap) |>
  ungroup()

# Offset path per line: mitred corners keep every turn horizontal, vertical or at 45 degrees
paths <- list()
verts <- list()
for (ln in lines) {
  rows <- net |> filter(line == ln) |> mutate(k = row_number())
  s <- segs |> filter(line == ln)
  if (nrow(s) == 0) next
  px <- c(); py <- c()
  for (i in seq_len(nrow(rows))) {
    before <- s[s$k == i - 1, ]
    after  <- s[s$k == i, ]
    if (nrow(before) == 0 && nrow(after) == 0) next
    if (nrow(before) == 0 || nrow(after) == 0) {
      g <- if (nrow(after) > 0) after else before
      vx <- rows$x[i] + g$offset * g$nx; vy <- rows$y[i] + g$offset * g$ny
      px <- c(px, vx); py <- c(py, vy)
      tx <- g$dx; ty <- g$dy; nxv <- g$nx; nyv <- g$ny
    } else {
      ax <- rows$x[i] + before$offset * before$nx; ay <- rows$y[i] + before$offset * before$ny
      bx <- rows$x[i] + after$offset * after$nx;   by <- rows$y[i] + after$offset * after$ny
      cr <- before$dx * after$dy - before$dy * after$dx
      if (abs(cr) > 1e-9) {
        t <- ((bx - ax) * after$dy - (by - ay) * after$dx) / cr
        vx <- ax + t * before$dx; vy <- ay + t * before$dy
        px <- c(px, vx); py <- c(py, vy)
      } else {
        vx <- (ax + bx) / 2; vy <- (ay + by) / 2
        px <- c(px, ax, bx); py <- c(py, ay, by)
      }
      tx <- before$dx + after$dx; ty <- before$dy + after$dy
      tl <- sqrt(tx^2 + ty^2)
      if (tl < 1e-9) { tx <- after$dx; ty <- after$dy } else { tx <- tx / tl; ty <- ty / tl }
      nxv <- -ty; nyv <- tx
    }
    verts[[length(verts) + 1]] <- tibble::tibble(line = ln, station = rows$station[i],
                                                 vx = vx, vy = vy, tx = tx, ty = ty, nx = nxv, ny = nyv,
                                                 endsgn = if (i == 1) -1 else if (i == nrow(rows)) 1 else 0)
  }
  paths[[ln]] <- tibble::tibble(line = ln, px = px, py = py)
}
path_df <- bind_rows(paths) |> mutate(line = factor(line, levels = lines))
stations <- bind_rows(verts) |> filter(station != "")

# Interchanges: a station on more than one line gets one capsule spanning all its strokes
hubs <- stations |>
  group_by(station) |>
  filter(n_distinct(line) > 1) |>
  summarise(
    far = list(arrayInd(which.max(as.matrix(dist(cbind(vx, vy)))), c(n(), n()))),
    x1 = vx[far[[1]][1]], y1 = vy[far[[1]][1]],
    x2 = vx[far[[1]][2]], y2 = vy[far[[1]][2]],
    .groups = "drop"
  ) |>
  mutate(cx = (x1 + x2) / 2, cy = (y1 + y2) / 2,
         half = sqrt((x2 - x1)^2 + (y2 - y1)^2) / 2,
         ax = ifelse(half > 0, (x2 - x1) / (2 * half), 1),
         ay = ifelse(half > 0, (y2 - y1) / (2 * half), 0))
plain <- stations |> filter(!station %in% hubs$station) |> distinct(station, .keep_all = TRUE)

# Station names: try eight sides, keep the one clear of strokes, symbols, other names and the frame
obstacles <- bind_rows(
  path_df |>
    group_by(line) |>
    reframe({
      n <- length(px)
      seg_len <- sqrt(diff(px)^2 + diff(py)^2)
      steps <- pmax(1, ceiling(seg_len / (stroke / 2)))
      tibble::tibble(
        ox = unlist(lapply(seq_len(n - 1), \(j) seq(px[j], px[j + 1], length.out = steps[j] + 1))),
        oy = unlist(lapply(seq_len(n - 1), \(j) seq(py[j], py[j + 1], length.out = steps[j] + 1)))
      )
    }) |>
    mutate(m = stroke / 2, owner = ""),
  hubs |> transmute(ox = cx, oy = cy, m = half + sym_r, owner = station),
  plain |> transmute(ox = vx, oy = vy, m = stroke / 2 + tick, owner = station)
)
dirs <- tibble::tibble(ux = c(1, -1, 0, 0, 1, -1, 1, -1), uy = c(0, 0, 1, -1, 1, 1, -1, -1)) |>
  mutate(l = sqrt(ux^2 + uy^2), ux = ux / l, uy = uy / l, order = row_number())
targets <- bind_rows(
  hubs |> transmute(station, cx, cy, tx = ax, ty = ay, half, base = sym_r, hub = TRUE, endsgn = 0),
  plain |> transmute(station, cx = vx, cy = vy, tx, ty, half = 0, base = stroke / 2 + tick, hub = FALSE, endsgn)
)
char_w <- 0.56 * LABEL_SIZE * unit_mm
text_h <- 1.15 * LABEL_SIZE * unit_mm
placed <- tibble::tibble(station = character(), label = character(), lx = numeric(), ly = numeric(),
                         hj = numeric(), vj = numeric(), x0 = numeric(), x1 = numeric(),
                         y0 = numeric(), y1 = numeric(), hub = logical(), side_x = numeric(),
                         side_y = numeric())
gap_x <- 2 * char_w   # clear space kept between neighbouring names and around symbols
gap_y <- 0.4 * text_h
for (i in seq_len(nrow(targets))) {
  tg <- targets[i, ]
  own <- obstacles |> filter(owner != tg$station)
  # A wrapped multi-word name beside a 45-degree stroke is tried once more on one line, with room
  # for its corners; the one-line placement is kept when it is entirely clear
  diagonal <- !tg$hub && abs(abs(tg$tx * tg$ty) - 0.5) < 1e-6 && grepl(" ", tg$station)
  best <- NULL
  for (mode in c("free", "one_line")) {
    if (mode == "one_line" && !(diagonal && grepl("\n", best$txt))) next
    chosen <- NULL
    variants <- if (mode == "one_line") tg$station else unique(c(tg$station, gsub(" ", "\n", tg$station)))
    for (txt in variants) {
      n_lines <- length(strsplit(txt, "\n")[[1]])
      w <- max(nchar(strsplit(txt, "\n")[[1]])) * char_w * ifelse(tg$hub, 1.08, 1)
      h <- n_lines * text_h
      for (j in seq_len(nrow(dirs))) {
        u <- dirs[j, ]
        r <- abs(u$ux * tg$tx + u$uy * tg$ty) * tg$half + tg$base + 0.35 * text_h +
          if (mode == "one_line") 0.6 * text_h else 0
        lx <- tg$cx + r * u$ux; ly <- tg$cy + r * u$uy
        hj <- ifelse(u$ux > 1e-9, 0, ifelse(u$ux < -1e-9, 1, 0.5))
        vj <- ifelse(u$uy > 1e-9, 0, ifelse(u$uy < -1e-9, 1, 0.5))
        x0 <- lx - hj * w; x1 <- x0 + w; y0 <- ly - vj * h; y1 <- y0 + h
        m_gap <- 0.5 * char_w
        hits <- sum(own$ox >= x0 - own$m - m_gap & own$ox <= x1 + own$m + m_gap &
                      own$oy >= y0 - own$m - m_gap & own$oy <= y1 + own$m + m_gap)
        k <- if (mode == "one_line") 0.25 else 1   # a one-line name may sit closer to its neighbours
        clash <- sum(placed$x0 - k * gap_x < x1 & placed$x1 + k * gap_x > x0 &
                       placed$y0 - k * gap_y < y1 & placed$y1 + k * gap_y > y0)
        outside <- (x0 < xlim[1]) + (x1 > xlim[2]) + (y0 < ylim[1]) + (y1 > ylim[2])
        along <- if (tg$hub || tg$endsgn != 0) 0 else abs(u$ux * tg$tx + u$uy * tg$ty)
        beyond <- if (tg$endsgn != 0) max(0, tg$endsgn * (u$ux * tg$tx + u$uy * tg$ty)) else 0
        score <- 20 * hits - 8 * beyond + 400 * clash + 1000 * outside + 3 * along + 0.1 * u$order +
          2 * (n_lines - 1)
        if (is.null(chosen) || score < chosen$score) {
          chosen <- list(score = score, txt = txt, lx = lx, ly = ly, hj = hj, vj = vj,
                         x0 = x0, x1 = x1, y0 = y0, y1 = y1, side_x = u$ux, side_y = u$uy,
                         clear = hits + clash + outside == 0)
        }
      }
    }
    if (mode == "free" || chosen$clear) best <- chosen
  }
  placed <- bind_rows(placed, tibble::tibble(station = tg$station, label = best$txt, lx = best$lx,
                                             ly = best$ly, hj = best$hj, vj = best$vj,
                                             x0 = best$x0, x1 = best$x1, y0 = best$y0, y1 = best$y1,
                                             hub = tg$hub, side_x = best$side_x, side_y = best$side_y))
}

# Station ticks in the line's colour, on the side of the name, reaching past the stroke
ticks <- plain |>
  left_join(placed |> select(station, side_x, side_y), by = "station") |>
  mutate(sgn = ifelse(nx * side_x + ny * side_y < 0, -1, 1),
         xend = vx + sgn * nx * (stroke / 2 + tick),
         yend = vy + sgn * ny * (stroke / 2 + tick),
         line = factor(line, levels = lines))

title <- "Port Calder Metro · network-metro-schematic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_path(data = path_df, aes(x = px, y = py, colour = line, group = line),
            linewidth = STROKE_LW, lineend = "round", linejoin = "round") +
  geom_segment(data = ticks, aes(x = vx, y = vy, xend = xend, yend = yend, colour = line),
               linewidth = STROKE_LW * 0.62, lineend = "butt", show.legend = FALSE) +
  geom_segment(data = hubs, aes(x = x1, y = y1, xend = x2 + 1e-9 * ax, yend = y2 + 1e-9 * ay),
               colour = INK, linewidth = 2 * sym_r / (unit_mm * LW_MM), lineend = "round") +
  geom_segment(data = hubs, aes(x = x1, y = y1, xend = x2 + 1e-9 * ax, yend = y2 + 1e-9 * ay),
               colour = PAGE_BG, linewidth = 2 * sym_r / (unit_mm * LW_MM) - 1.5, lineend = "round") +
  geom_text(data = placed, aes(x = lx, y = ly, label = label, hjust = hj, vjust = vj,
                               fontface = ifelse(hub, "bold", "plain")),
            size = LABEL_SIZE, colour = INK) +
  scale_colour_manual(values = rep_len(IMPRINT_PALETTE, length(lines)), name = NULL, breaks = lines) +
  coord_equal(xlim = xlim, ylim = ylim, expand = FALSE, clip = "off") +
  labs(title = title) +
  guides(colour = guide_legend(override.aes = list(linewidth = STROKE_LW), nrow = 1)) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    plot.title        = element_text(colour = INK, size = title_size, hjust = 0.5,
                                     margin = margin(b = 6)),
    plot.margin       = margin(10, 14, 8, 14),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.margin     = margin(4, 8, 4, 8),
    legend.key        = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.key.width  = unit(1.6, "lines"),
    legend.text       = element_text(colour = INK_SOFT, size = 8, margin = margin(r = 10, l = 4))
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

#' anyplot.ai
#' network-transport-static: Static Transport Network Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per route type in order of appearance
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE         <- "Departure station"  # role: source
TARGET         <- "Arrival station"    # role: target
ROUTE_ID       <- "Route"              # role: route_id
DEPARTURE_TIME <- "Departure time"     # role: departure_time
ARRIVAL_TIME   <- "Arrival time"       # role: arrival_time
SOURCE_X       <- "Departure x"        # role: source_x
SOURCE_Y       <- "Departure y"        # role: source_y
TARGET_X       <- "Arrival x"          # role: target_x
TARGET_Y       <- "Arrival y"          # role: target_y
ROUTE_TYPE     <- "Route type"         # role: route_type

# Data: replace this block with your own table, for example df <- read.csv("routes.csv", check.names = FALSE)
# A regional rail network: 12 stations, 30 timetabled services
st_name <- c("Central", "North Hub", "West Gate", "East Plaza", "South Terminal",
             "Airport", "Harbor", "Tech Park", "Lindenau", "Riverside", "Oakfield", "Millbrook")
st_x <- c(5, 5, 2, 8, 5, 8, 2, 8, 3, 7, 3, 5)
st_y <- c(6, 9, 6, 6, 3, 9, 3, 3, 8, 8, 1, 5)
src  <- c(1, 1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 10, 11)
dst  <- c(2, 3, 4, 5, 6, 6, 9, 11, 7, 1, 9, 1, 6, 8, 12, 1, 7, 11, 2, 4, 8, 3, 5, 1, 4, 5, 12, 2, 6, 5)
df <- tibble::tibble(
  !!SOURCE         := st_name[src],
  !!TARGET         := st_name[dst],
  !!ROUTE_ID       := c("RE01", "RE02", "RE03", "RE04", "RE05", "EX01", "RE06", "RE07", "LO01", "LO02",
                        "RE08", "LO03", "RE09", "EX02", "LO04", "RE10", "RE11", "LO05", "RE12", "EX03",
                        "EX04", "LO06", "LO07", "LO08", "RE13", "RE14", "EX05", "RE15", "RE16", "RE17"),
  !!DEPARTURE_TIME := c("08:15", "08:30", "08:45", "09:00", "09:30", "07:45", "09:15", "10:00", "08:00", "09:45",
                        "10:15", "10:30", "11:00", "11:15", "11:30", "12:00", "12:30", "13:00", "06:45", "07:15",
                        "08:15", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30", "17:00", "17:30"),
  !!ARRIVAL_TIME   := c("08:45", "09:00", "09:30", "09:45", "10:15", "08:30", "10:00", "10:45", "08:35", "10:30",
                        "11:00", "11:00", "11:45", "12:00", "12:15", "12:45", "13:15", "13:45", "07:30", "08:00",
                        "09:00", "14:15", "14:45", "15:15", "15:45", "16:15", "16:45", "17:15", "17:45", "18:15"),
  !!SOURCE_X       := st_x[src],
  !!SOURCE_Y       := st_y[src],
  !!TARGET_X       := st_x[dst],
  !!TARGET_Y       := st_y[dst],
  !!ROUTE_TYPE     := c("Regional", "Regional", "Regional", "Regional", "Regional", "Express", "Regional", "Regional",
                        "Local", "Local", "Regional", "Local", "Regional", "Express", "Local", "Regional", "Regional",
                        "Local", "Regional", "Express", "Express", "Local", "Local", "Local", "Regional", "Regional",
                        "Express", "Regional", "Regional", "Regional")
)

# Plot: reads only df and the constants above
# Stations: the distinct endpoints with their coordinates
stations <- bind_rows(
  tibble::tibble(name = df[[SOURCE]], x = df[[SOURCE_X]], y = df[[SOURCE_Y]]),
  tibble::tibble(name = df[[TARGET]], x = df[[TARGET_X]], y = df[[TARGET_Y]])
) |> distinct(name, .keep_all = TRUE)

route_types  <- unique(df[[ROUTE_TYPE]])
type_colors  <- setNames(IMPRINT_PALETTE[seq_along(route_types)], route_types)
df[[ROUTE_TYPE]] <- factor(df[[ROUTE_TYPE]], levels = route_types)

# Axis window around the stations; the coordinates are schematic, so x and y
# stretch independently to fill the canvas
x_span <- diff(range(stations$x))
y_span <- diff(range(stations$y))
x_lim  <- range(stations$x) + c(-1, 1) * 0.14 * x_span
y_lim  <- range(stations$y) + c(-0.07, 0.11) * y_span

# Geometry is worked out in inches of the panel, so curves bend and arrowheads
# sit the same way in both directions
PANEL_W <- 7.7
PANEL_H <- 3.5
kx <- PANEL_W / diff(x_lim)
ky <- PANEL_H / diff(y_lim)
NODE_R <- 0.085   # node radius in inches
BULGE  <- 0.3     # control-point offset as a share of the route length
N_PT   <- 40

n  <- nrow(df)
px0 <- (df[[SOURCE_X]] - x_lim[1]) * kx
py0 <- (df[[SOURCE_Y]] - y_lim[1]) * ky
px1 <- (df[[TARGET_X]] - x_lim[1]) * kx
py1 <- (df[[TARGET_Y]] - y_lim[1]) * ky
len <- sqrt((px1 - px0)^2 + (py1 - py0)^2)
ux  <- (px1 - px0) / len
uy  <- (py1 - py0) / len
# shorten both ends by the node radius; bow to the right of travel so opposite
# routes between a pair separate
ax <- px0 + ux * NODE_R
ay <- py0 + uy * NODE_R
bx <- px1 - ux * NODE_R
by <- py1 - uy * NODE_R
bow <- pmin(BULGE * len, 0.55)
cx <- (ax + bx) / 2 + uy * bow
cy <- (ay + by) / 2 - ux * bow

# Quadratic Bezier point of route i at parameter t
curve_x <- function(i, t) (1 - t)^2 * ax[i] + 2 * (1 - t) * t * cx[i] + t^2 * bx[i]
curve_y <- function(i, t) (1 - t)^2 * ay[i] + 2 * (1 - t) * t * cy[i] + t^2 * by[i]

tt <- seq(0, 1, length.out = N_PT)
paths <- tibble::tibble(
  route = rep(seq_len(n), each = N_PT),
  type  = rep(df[[ROUTE_TYPE]], each = N_PT),
  x     = x_lim[1] + curve_x(rep(seq_len(n), each = N_PT), rep(tt, times = n)) / kx,
  y     = y_lim[1] + curve_y(rep(seq_len(n), each = N_PT), rep(tt, times = n)) / ky
)

# Route labels sit on their own curve; the position along it is chosen so a
# label stays clear of the station labels, the nodes and the labels placed before
EDGE_LABEL_MM    <- 2.5
STATION_LABEL_MM <- 3.0
mm_in <- 1 / 25.4
char_w <- function(mm) mm * 0.62 * 2.845 / 72   # generous glyph width in inches, so boxes never undercount

route_label <- paste0(df[[ROUTE_ID]], " | ", df[[DEPARTURE_TIME]], " → ", df[[ARRIVAL_TIME]])
lab_w <- nchar(route_label) * char_w(EDGE_LABEL_MM) + 0.12
lab_h <- EDGE_LABEL_MM * 2.845 / 72 * 1.35 + 0.1

sx <- (stations$x - x_lim[1]) * kx
sy <- (stations$y - y_lim[1]) * ky
sw <- nchar(stations$name) * char_w(STATION_LABEL_MM) * 1.1 + 0.2
sh <- STATION_LABEL_MM * 2.845 / 72 * 1.35 + 0.2
boxes <- data.frame(
  l = c(sx - sw / 2, sx - NODE_R),
  r = c(sx + sw / 2, sx + NODE_R),
  b = c(sy + 0.02, sy - NODE_R),
  t = c(sy + 0.07 + sh, sy + NODE_R),
  wt = rep(c(12, 12), each = nrow(stations))
)

box_overlap <- function(x, y, w, h, boxes) {
  sum(boxes$wt * pmax(0, pmin(x + w / 2, boxes$r) - pmax(x - w / 2, boxes$l)) *
        pmax(0, pmin(y + h / 2, boxes$t) - pmax(y - h / 2, boxes$b)), na.rm = TRUE)
}

cand_t <- seq(0.1, 0.9, by = 0.01)
cand_t <- cand_t[order(abs(cand_t - 0.5))]
label_x <- label_y <- numeric(n)
n_st <- nrow(boxes)
boxes <- rbind(boxes, data.frame(l = rep(0, n), r = 0, b = 0, t = 0, wt = 12))
# Greedy first pass, then two passes that re-place each label against all the others
for (pass in 1:3) {
  for (i in order(len)) {
    qx <- curve_x(i, cand_t)
    qy <- curve_y(i, cand_t)
    others <- boxes[-(n_st + i), ]
    cost <- mapply(function(a, b) box_overlap(a, b, lab_w[i], lab_h, others), qx, qy) +
      100 * (qy + lab_h / 2 > PANEL_H | qy - lab_h / 2 < 0 | qx - lab_w[i] / 2 < 0 | qx + lab_w[i] / 2 > PANEL_W)
    cost[is.na(cost)] <- Inf
    k <- which.min(cost)
    if (length(k) == 0) next
    label_x[i] <- qx[k]
    label_y[i] <- qy[k]
    boxes[n_st + i, c("l", "r", "b", "t")] <- c(qx[k] - lab_w[i] / 2, qx[k] + lab_w[i] / 2,
                                                 qy[k] - lab_h / 2, qy[k] + lab_h / 2)
  }
}
edge_labels <- tibble::tibble(
  x     = x_lim[1] + label_x / kx,
  y     = y_lim[1] + label_y / ky,
  label = route_label
)

anyplot_theme <- theme_minimal(base_size = 14) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 4)),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.margin     = margin(3, 8, 3, 8),
    plot.margin       = margin(6, 8, 4, 8)
  )

p <- ggplot() +
  geom_path(
    data = paths,
    aes(x = x, y = y, group = route, color = type),
    arrow = arrow(length = unit(0.12, "inches"), type = "closed", angle = 20),
    linewidth = 0.55
  ) +
  geom_label(
    data = edge_labels,
    aes(x = x, y = y, label = label),
    size = EDGE_LABEL_MM,
    color = INK,
    fill = ELEVATED_BG,
    label.padding = unit(0.1, "lines"),
    linewidth = 0.15,
    border.colour = INK_SOFT
  ) +
  geom_point(
    data = stations,
    aes(x = x, y = y),
    size = 4.5,
    color = INK_SOFT,
    fill = PAGE_BG,
    stroke = 1,
    shape = 21
  ) +
  geom_label(
    data = stations,
    aes(x = x, y = y, label = name),
    size = STATION_LABEL_MM,
    color = INK,
    fill = ELEVATED_BG,
    label.padding = unit(0.2, "lines"),
    linewidth = 0.2,
    border.colour = INK_SOFT,
    vjust = -0.55,
    hjust = 0.5
  ) +
  scale_color_manual(values = type_colors) +
  guides(color = guide_legend(title = ROUTE_TYPE, nrow = 1, override.aes = list(linewidth = 1.1))) +
  coord_cartesian(xlim = x_lim, ylim = y_lim, expand = FALSE) +
  labs(title = "network-transport-static · r · ggplot2 · anyplot.ai") +
  anyplot_theme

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

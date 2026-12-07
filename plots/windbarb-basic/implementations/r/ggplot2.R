#' anyplot.ai
#' windbarb-basic: Wind Barb Plot for Meteorological Data
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(ragg)

# Theme tokens
THEME      <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG    <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK        <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT   <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID       <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BARB_COLOR <- IMPRINT_PALETTE[1]

# Constants
CALM_KT   <- 2.5    # below this speed a station is drawn as an open circle
STAFF_LEN <- 1.6    # staff length, in degrees of latitude
BARB_LEN  <- 0.5    # full-barb length, in degrees of latitude
BARB_SP   <- 0.26   # spacing between feathers along the staff
PEN_W     <- 0.34   # pennant width along the staff

# Columns: set these to your table's column names
LON   <- "Longitude (°)"          # role: x
LAT   <- "Latitude (°)"           # role: y
U_KT  <- "Eastward wind (kt)"     # role: u
V_KT  <- "Northward wind (kt)"    # role: v

# Data: replace this block with your own table, for example df <- read.csv("stations.csv", check.names = FALSE)
set.seed(42)
grid <- expand.grid(lon = seq(-82, -56, length.out = 9), lat = seq(32, 48, length.out = 7))
dx <- grid$lon + 70                       # offset from the low-pressure centre at 70°W 41°N
dy <- grid$lat - 41
r  <- pmax(sqrt(dx^2 + dy^2), 0.01)
# Rankine vortex: speed rises to the radius of maximum wind, then decays
speed <- ifelse(r < 6, 68 * r / 6, 68 * 6 / r)
# Counterclockwise circulation turned 15° inward towards the centre
dir_x <- (-dy / r) * cos(0.26) + (-dx / r) * sin(0.26)
dir_y <- ( dx / r) * cos(0.26) + (-dy / r) * sin(0.26)
df <- tibble::tibble(
  !!LON  := grid$lon,
  !!LAT  := grid$lat,
  !!U_KT := dir_x * speed,
  !!V_KT := dir_y * speed
)

# Plot: reads only df and the constants above
# Barbs are built in a map-true frame (x scaled by cos of the mean latitude), so staffs keep
# their direction and feathers stay perpendicular; x is scaled back to degrees afterwards.
K   <- cos(mean(df[[LAT]], na.rm = TRUE) * pi / 180)
spd <- sqrt(df[[U_KT]]^2 + df[[V_KT]]^2)

seg_rows <- list()
pen_rows <- list()
calm_rows <- list()
for (i in seq_len(nrow(df))) {
  x0 <- df[[LON]][i] * K
  y0 <- df[[LAT]][i]
  if (is.na(spd[i]) || is.na(x0) || is.na(y0)) next   # a missing value stays missing
  if (spd[i] < CALM_KT) {
    calm_rows[[length(calm_rows) + 1]] <- data.frame(x = x0 / K, y = y0)
    next
  }
  ux <- -df[[U_KT]][i] / spd[i]   # staff points upwind: the direction the wind blows from
  uy <- -df[[V_KT]][i] / spd[i]
  bx <-  uy                       # feathers lie to the right of the staff, looking base to tip
  by <- -ux
  tip_x <- x0 + STAFF_LEN * ux
  tip_y <- y0 + STAFF_LEN * uy
  seg_rows[[length(seg_rows) + 1]] <- data.frame(x = x0, y = y0, xend = tip_x, yend = tip_y)

  kt <- round(spd[i] / 5) * 5
  n50 <- kt %/% 50
  n10 <- (kt - n50 * 50) %/% 10
  n5  <- (kt - n50 * 50 - n10 * 10) %/% 5
  pos <- STAFF_LEN
  for (k in seq_len(n50)) {
    ax <- x0 + pos * ux;  ay <- y0 + pos * uy
    cx <- x0 + (pos - PEN_W) * ux;  cy <- y0 + (pos - PEN_W) * uy
    pen_rows[[length(pen_rows) + 1]] <- data.frame(
      x = c(ax, cx, ax + BARB_LEN * bx) / c(K, K, K),
      y = c(ay, cy, ay + BARB_LEN * by),
      id = paste(i, k)
    )
    pos <- pos - PEN_W - BARB_SP / 2
  }
  for (k in seq_len(n10)) {
    ax <- x0 + pos * ux;  ay <- y0 + pos * uy
    seg_rows[[length(seg_rows) + 1]] <- data.frame(
      x = ax, y = ay, xend = ax + BARB_LEN * bx, yend = ay + BARB_LEN * by)
    pos <- pos - BARB_SP
  }
  for (k in seq_len(n5)) {
    # a lone half barb sits one step in from the tip so it is not mistaken for a staff end
    if (n50 + n10 == 0 && k == 1) pos <- pos - BARB_SP
    ax <- x0 + pos * ux;  ay <- y0 + pos * uy
    seg_rows[[length(seg_rows) + 1]] <- data.frame(
      x = ax, y = ay, xend = ax + 0.5 * BARB_LEN * bx, yend = ay + 0.5 * BARB_LEN * by)
    pos <- pos - BARB_SP
  }
}
barb_segs <- do.call(rbind, seg_rows)
barb_segs[, c("x", "xend")] <- barb_segs[, c("x", "xend")] / K
pennants  <- do.call(rbind, pen_rows)
calm_pts  <- do.call(rbind, calm_rows)

# Limits come from everything drawn, so no barb is cut off at the panel edge
all_x <- c(barb_segs$x, barb_segs$xend, pennants$x)
all_y <- c(barb_segs$y, barb_segs$yend, pennants$y)
pad_x <- 0.04 * diff(range(all_x, na.rm = TRUE))
pad_y <- 0.04 * diff(range(all_y, na.rm = TRUE))

p <- ggplot() +
  geom_segment(data = barb_segs,
               aes(x = x, y = y, xend = xend, yend = yend),
               color = BARB_COLOR, linewidth = 0.55, lineend = "round")
if (!is.null(pennants)) {
  p <- p + geom_polygon(data = pennants, aes(x = x, y = y, group = id),
                        fill = BARB_COLOR, color = BARB_COLOR, linewidth = 0.2)
}
if (!is.null(calm_pts)) {
  p <- p + geom_point(data = calm_pts, aes(x = x, y = y),
                      shape = 1, color = BARB_COLOR, size = 3, stroke = 0.8)
}

p <- p +
  scale_x_continuous(labels = \(v) paste0(abs(v), "°W")) +
  scale_y_continuous(labels = \(v) paste0(v, "°N")) +
  coord_fixed(ratio = 1 / K,
              xlim = range(all_x, na.rm = TRUE) + c(-pad_x, pad_x),
              ylim = range(all_y, na.rm = TRUE) + c(-pad_y, pad_y)) +
  labs(
    title    = "Surface Winds · windbarb-basic · r · ggplot2 · anyplot.ai",
    subtitle = "Simulated NH cyclone  ·  half barb = 5 kt  ·  full barb = 10 kt  ·  pennant = 50 kt",
    x        = "Longitude",
    y        = "Latitude"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.25),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.25),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.2),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12, face = "bold"),
    plot.subtitle    = element_text(color = INK_SOFT, size = 9),
    plot.margin      = margin(t = 12, r = 12, b = 10, l = 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

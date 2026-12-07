#' anyplot.ai
#' windbarb-basic: Wind Barb Plot for Meteorological Data
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
LON <- "Longitude"       # role: x
LAT <- "Latitude"        # role: y
U   <- "U wind (kt)"     # role: u
V   <- "V wind (kt)"     # role: v

# Data: replace this block with your own table, for example df <- read.csv("winds.csv", check.names = FALSE)
# Simulated Northern Hemisphere cyclone (counterclockwise) over eastern North America,
# observed on a grid of weather stations; the lat axis is stretched by 1/cos(lat) so
# distances are isotropic when the vortex is built.
set.seed(42)
stations <- expand.grid(lon = seq(-88, -52, length.out = 9),
                        lat = seq(34, 48, length.out = 7))
centre_lon <- -70
centre_lat <- 41
dx <- stations$lon - centre_lon
dy <- (stations$lat - centre_lat) / cos(centre_lat * pi / 180)
r  <- sqrt(dx^2 + dy^2)

r_max   <- 6      # radius of maximum wind, in degrees of longitude
max_spd <- 62     # knots at the radius of maximum wind
speed   <- ifelse(r < r_max, max_spd * r / r_max, max_spd * r_max / pmax(r, 1e-6))

# Counterclockwise tangent blended with 15 % inflow, renormalised to the target speed
tx <- -dy / pmax(r, 1e-6);  ty <- dx / pmax(r, 1e-6)
ix <- -dx / pmax(r, 1e-6);  iy <- -dy / pmax(r, 1e-6)
bx <- 0.85 * tx + 0.15 * ix
by <- 0.85 * ty + 0.15 * iy
bn <- pmax(sqrt(bx^2 + by^2), 1e-6)

df <- tibble::tibble(
  !!LON := stations$lon,
  !!LAT := stations$lat,
  !!U   := round(speed * bx / bn, 1),
  !!V   := round(speed * by / bn, 1)
)

# Plot: reads only df and the constants above
# Barbs are drawn in screen-isotropic units: longitude as is, latitude stretched
# by 1 / cos(mean latitude), so staff directions and barb angles are true on the canvas.
lat_stretch <- 1 / cos(mean(df[[LAT]], na.rm = TRUE) * pi / 180)
lon_step    <- min(diff(sort(unique(df[[LON]]))))
STAFF_LEN   <- 0.45 * lon_step
BARB_LEN    <- 0.17 * lon_step
BARB_SP     <- 0.07 * lon_step

# One station's geometry: staff and barb segments, pennant triangles, or a calm marker.
# Standard barb notation (Northern Hemisphere): the staff points to where the wind comes
# from, feathers sit on one side of it; half barb 5 kt, full barb 10 kt, pennant 50 kt.
barb_geometry <- function(x0, y0, u, v) {
  spd <- sqrt(u^2 + v^2)
  if (is.na(spd)) return(NULL)
  if (spd < 2.5) return(list(calm = data.frame(x = x0, y = y0)))

  ux <- -u / spd;  uy <- -v / spd      # unit vector of the staff (upwind), screen space
  fx <-  uy;       fy <- -ux           # feather side: right of the staff, base to tip
  at <- function(d, side = 0) c(x = x0 + d * ux + side * fx,
                                y = y0 + (d * uy + side * fy) / lat_stretch)

  n   <- round(spd / 5) * 5
  n50 <- n %/% 50;  n10 <- (n %% 50) %/% 10;  n5 <- (n %% 10) %/% 5

  tip  <- at(STAFF_LEN)
  segs <- list(data.frame(x = x0, y = y0, xend = tip[["x"]], yend = tip[["y"]]))
  pens <- list()
  pos  <- STAFF_LEN
  for (i in seq_len(n50)) {              # pennants: filled triangles from the tip
    a <- at(pos);  b <- at(pos - 1.4 * BARB_SP);  c <- at(pos - 1.4 * BARB_SP, BARB_LEN)
    pens[[i]] <- data.frame(x = c(a[["x"]], b[["x"]], c[["x"]]),
                            y = c(a[["y"]], b[["y"]], c[["y"]]), id = i)
    pos <- pos - 1.4 * BARB_SP
  }
  if (n50 > 0) pos <- pos - BARB_SP      # clear gap so a barb never hides on the pennant's edge
  for (len in c(rep(BARB_LEN, n10), rep(0.5 * BARB_LEN, n5))) {
    a <- at(pos);  b <- at(pos, len)
    segs[[length(segs) + 1]] <- data.frame(x = a[["x"]], y = a[["y"]],
                                           xend = b[["x"]], yend = b[["y"]])
    pos <- pos - BARB_SP
  }
  list(segs = do.call(rbind, segs),
       pens = if (length(pens) > 0) do.call(rbind, pens) else NULL)
}

geoms <- lapply(seq_len(nrow(df)), function(i) {
  g <- barb_geometry(df[[LON]][i], df[[LAT]][i], df[[U]][i], df[[V]][i])
  if (!is.null(g$pens)) g$pens$id <- paste(i, g$pens$id)
  g
})
barb_segs <- do.call(rbind, lapply(geoms, `[[`, "segs"))
pennants  <- do.call(rbind, lapply(geoms, `[[`, "pens"))
calm_pts  <- do.call(rbind, lapply(geoms, `[[`, "calm"))

lon_lim <- range(df[[LON]], na.rm = TRUE) + c(-1, 1) * 0.55 * lon_step
lat_lim <- range(df[[LAT]], na.rm = TRUE) + c(-0.55, 0.9) * lon_step / lat_stretch

p <- ggplot() +
  geom_point(data = df, aes(x = .data[[LON]], y = .data[[LAT]]),
             color = IMPRINT_PALETTE[1], size = 1)
if (!is.null(barb_segs)) {
  p <- p + geom_segment(data = barb_segs, aes(x = x, y = y, xend = xend, yend = yend),
                        color = IMPRINT_PALETTE[1], linewidth = 0.5, lineend = "round")
}
if (!is.null(pennants)) {
  p <- p + geom_polygon(data = pennants, aes(x = x, y = y, group = id),
                        fill = IMPRINT_PALETTE[1], color = IMPRINT_PALETTE[1], linewidth = 0.2)
}
if (!is.null(calm_pts)) {
  p <- p + geom_point(data = calm_pts, aes(x = x, y = y),
                      shape = 1, color = IMPRINT_PALETTE[1], size = 3, stroke = 0.8)
}

p <- p +
  scale_x_continuous(breaks = scales::breaks_pretty(5),
                     labels = function(x) paste0(abs(x), ifelse(x < 0, "°W", "°E"))) +
  scale_y_continuous(breaks = scales::breaks_pretty(5),
                     labels = function(y) paste0(abs(y), ifelse(y < 0, "°S", "°N"))) +
  coord_fixed(ratio = lat_stretch, xlim = lon_lim, ylim = lat_lim, expand = FALSE) +
  labs(
    title    = "Surface Winds · windbarb-basic · r · ggplot2 · anyplot.ai",
    subtitle = "Simulated NH cyclone — half barb = 5 kt  ·  full barb = 10 kt  ·  pennant = 50 kt",
    x        = LON,
    y        = LAT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.25),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.2),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12, face = "bold"),
    plot.subtitle    = element_text(color = INK_SOFT, size = 8),
    plot.margin      = margin(t = 10, r = 10, b = 8, l = 8)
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

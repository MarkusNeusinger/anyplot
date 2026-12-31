#' anyplot.ai
#' map-route-path: Route Path Map
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-31

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: start marker = position 1, end marker = matte red (position 5)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
# Imprint sequential ramp for marks (a colored line sits on the page)
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
LON       <- "Longitude (°)"   # role: x
LAT       <- "Latitude (°)"    # role: y
SEQUENCE  <- "Waypoint"        # role: order
ELEVATION <- "Elevation (m)"   # role: color

# Data: coastal cycling route south of Monterey, California; replace with your own
# table, for example df <- read.csv("track.csv", check.names = FALSE)
set.seed(42)
n_points <- 240
s <- seq(0, 1, length.out = n_points)
# Anchor waypoints follow the shore on land; a smooth spline joins them
anchor_s   <- seq(0, 1, length.out = 11)
anchor_lon <- c(-121.9405, -121.9217, -121.9117, -121.9017, -121.8842, -121.8717,
                -121.8590, -121.8517, -121.8442, -121.8305, -121.8211)
anchor_lat <- c(36.6282, 36.6197, 36.6086, 36.5995, 36.5939, 36.5817,
                36.5728, 36.5826, 36.5957, 36.5966, 36.5905)
df <- tibble::tibble(
  !!LON       := splinefun(anchor_s, anchor_lon, method = "monoH.FC")(s) +
                 0.0004 * sin(s * 25 * pi) + rnorm(n_points, 0, 0.00006),
  !!LAT       := splinefun(anchor_s, anchor_lat, method = "fmm")(s) +
                 0.0003 * cos(s * 21 * pi) + rnorm(n_points, 0, 0.00006),
  !!SEQUENCE  := seq_len(n_points),
  !!ELEVATION := pmax(2, 8 + 70 * sin(s * 3 * pi)^2 * (0.4 + 0.6 * s) +
                 12 * sin(s * 17 * pi) + rnorm(n_points, 0, 2))
)

# Basemap: USGS The National Map topographic tiles (zoom 13), cropped to
# lon -121.955..-121.810 / lat 36.566..36.658, resampled to a 160 x 127 lon/lat grid and
# reduced to 4 bits per channel. R here has no image decoder, so the pixels travel as
# base64 of zlib-compressed RGB bytes (row by row, top to bottom).
BASEMAP_EXTENT <- c(xmin = -121.955, xmax = -121.810, ymin = 36.566, ymax = 36.658)
BASEMAP_DIM    <- c(width = 160, height = 127)
BASEMAP_PIXELS <- paste0(
    "eNrtXYt1HLmuTHVDcAgKQSF0CAwBISAEhMAQXpMggALIHtneu+9ad2fOHFmWZWmm0fhVFUCSTu/nN3k27jIfHR6ttas1+vxkIv9X",
    "/VPeF+17PVnUdMW+dD/Avvh4X7Rv5rzMyb4i1/XZzH/Nc9/2/Z7OO8y723c8hn1bU/vOj12/633dvovzsrlkzw+imX+vi6+r2Pft",
    "v98uOPftMXLvbdz7j4/Pd/79pk8Gk93eOZ/rwfoY9v0YN4A6uPS3fb9P5o2qqUd81s9HRr7rq2FhS8Gemt/2/SbOqxm1F89FUw5H",
    "ni5co/f7An6DzNvBrJINq05t1tQQ/bbvt3qefdZRKrTm54fMLvht329UNm/2fTC3+u/bvt+wsspee9dS7f5YXflt3+/JJmz2lWHf",
    "rRce1bLaF8rs92X8w52XD3Y8+O+on6/rtu9dRd9dkrzt+x0A5yMgOb/G7qHKONyP9uNH6n/f9v1uVO+hgr6NO711eO7Enx28etv3",
    "O1C9O+AsQCLIQq/++isjV535bd8/vy3q6L8yMWYIy8STFhzGzTUz/sf3xfyTdRpuJh4s4EVWOPEk9GkWVMLw3QBTv/mF75J5hwXV",
    "edWLp1RjPK8L1FZ3rHZ9h0TH9L6kfx4VWOi/23O121W3HQ1Sa87m1wfH3fG275/Z82IaVfmctrdq08QDJsFkic3D1u9L+gdF5uW8",
    "YeJh3GlKngqN+x9u48qmo9sZpX9Wv3E//M65P7mf9+NtwZ9wXqSEKBt3wY8zUKOf1jI7+S//E7XfnS+02JvKr6nObdf4fHzxetv6",
    "Z9BmNa5oqm1Ny6qHGrmGdJDx/IMVfjzTV5jeSeHrnmhEPNay+RrV8mZcAZ2kOGC1Phow8h/Pv/w209/uiQZ5sBqfkW1HNTX+mgNv",
    "+G/JuQ5OLuv/zRd2cb/ofsr9yf0i749vY/1mWeWRefa22g0h8CjPjy7nb/ib8RlhtMaj8bqfNA19P2t8fj+fL2MP52Wa2XZcUjMu",
    "2tHtia0uAhqSXf1vKuq9Zrso3WQ8Gjeao23zfnxb+YvLWGvm9vGDYB4BNBqiedlpwaSY7VVJ+/fqgfi5jCFiAWUqu76zxyyi39Z8",
    "6onccDQ8Yly6CSyDsRbRT7NLurQ3qZyCFHLhb/kvP8r5Im5wGHq8JOK3NR8Y/PXHpTOetx1//KgwhZreml+fMltc/4M17v/0m3Uy",
    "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"
)

# Plot: reads only df and the constants above
# Basemap pixels -> color matrix, mixed with the page color so the map stays quieter than the route
MAP_STRENGTH <- if (THEME == "light") 0.6 else 0.3
rgb_bytes    <- as.integer(memDecompress(base64enc::base64decode(BASEMAP_PIXELS), type = "gzip"))
rgb_cube     <- aperm(array(rgb_bytes, c(3, BASEMAP_DIM[["width"]], BASEMAP_DIM[["height"]])), c(3, 2, 1))
page_rgb     <- col2rgb(PAGE_BG)[, 1]
mix_channel  <- function(k) (MAP_STRENGTH * rgb_cube[, , k] + (1 - MAP_STRENGTH) * page_rgb[k]) / 255
basemap      <- matrix(rgb(mix_channel(1), mix_channel(2), mix_channel(3)),
                       nrow = BASEMAP_DIM[["height"]])

ends <- df[c(1, n_points), ]
ends$role <- factor(c("Start", "End"), levels = c("Start", "End"))

# Sparse direction arrows: each spans seven waypoints so the jitter cannot reverse it
arrow_i <- seq(20, n_points - 20, by = 40)
arrows_df <- data.frame(
  x = df[[LON]][arrow_i - 3],  y = df[[LAT]][arrow_i - 3],
  xend = df[[LON]][arrow_i + 3], yend = df[[LAT]][arrow_i + 3]
)

p <- ggplot(df, aes(x = .data[[LON]], y = .data[[LAT]])) +
  annotation_raster(basemap,
                    xmin = BASEMAP_EXTENT[["xmin"]], xmax = BASEMAP_EXTENT[["xmax"]],
                    ymin = BASEMAP_EXTENT[["ymin"]], ymax = BASEMAP_EXTENT[["ymax"]],
                    interpolate = TRUE) +
  geom_path(color = PAGE_BG, linewidth = 3.4, lineend = "round", linejoin = "round") +
  geom_path(aes(color = .data[[ELEVATION]]), linewidth = 2.2,
            lineend = "round", linejoin = "round") +
  geom_segment(
    data = arrows_df, aes(x = x, y = y, xend = xend, yend = yend),
    inherit.aes = FALSE, color = INK, linewidth = 0.6,
    arrow = arrow(length = unit(2.6, "mm"), type = "closed", angle = 28)
  ) +
  geom_point(
    data = ends, aes(shape = role, fill = role),
    size = 6.5, color = PAGE_BG, stroke = 1.6
  ) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
    guide = guide_colorbar(order = 2, barwidth = 0.6, barheight = 7, title.position = "top")
  ) +
  scale_fill_manual(values = c(Start = IMPRINT_PALETTE[1], End = IMPRINT_PALETTE[5])) +
  scale_shape_manual(values = c(Start = 21, End = 22)) +
  scale_x_continuous(expand = expansion(mult = 0.04), n.breaks = 6) +
  scale_y_continuous(expand = expansion(mult = 0.06)) +
  coord_fixed(ratio = 1 / cos(mean(df[[LAT]]) * pi / 180)) +
  guides(fill = guide_legend(order = 1, title = NULL),
         shape = guide_legend(order = 1, title = NULL)) +
  labs(
    title = "Coastal Cycling Route · map-route-path · r · ggplot2 · anyplot.ai",
    x = LON, y = LAT, color = ELEVATION,
    caption = "Basemap: USGS The National Map"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.border      = element_blank(),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12),
    plot.caption      = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.margin     = margin(6, 10, 6, 10),
    legend.box.margin = margin(0, 0, 0, 12),
    plot.margin       = margin(10, 20, 10, 10, unit = "pt")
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

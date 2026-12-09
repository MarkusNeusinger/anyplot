#' anyplot.ai
#' heatmap-geographic: Geographic Heatmap for Spatial Density
#' Library: ggplot2 | R
#' Quality: pending | Updated: 2026-12-09

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for filled fields, with this theme's stops
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
LONGITUDE <- "Longitude"  # role: longitude
LATITUDE  <- "Latitude"   # role: latitude
REGION    <- "Region"     # role: extra

# Data: replace this block with your own table, for example df <- read.csv("events.csv", check.names = FALSE)
set.seed(42)
regions <- list(
  list(name = "Gulf Coast",    n = 420, lon = c(-90, 3.0), lat = c(30, 1.8)),
  list(name = "Tornado Alley", n = 500, lon = c(-96, 4.5), lat = c(37, 3.0)),
  list(name = "Appalachians",  n = 330, lon = c(-79, 2.5), lat = c(40, 2.2)),
  list(name = "Florida",       n = 250, lon = c(-82, 1.5), lat = c(27, 1.5))
)
df <- do.call(rbind, lapply(regions, function(r) {
  tibble::tibble(
    !!LONGITUDE := rnorm(r$n, mean = r$lon[1], sd = r$lon[2]),
    !!LATITUDE  := rnorm(r$n, mean = r$lat[1], sd = r$lat[2]),
    !!REGION    := r$name
  )
}))

# Simplified basemap (coastline, Canadian border, Lake Michigan) as lon/lat paths:
# kept apart from the events because it is geography, not data
basemap_paths <- list(
  coast = rbind(
    c(-103.1, 29.0), c(-102.4, 29.8), c(-101.4, 29.8), c(-100.3, 28.3), c(-99.5, 27.5),
    c(-99.1, 26.4), c(-97.15, 25.95), c(-97.4, 27.3), c(-96.4, 28.4), c(-95.0, 29.2),
    c(-94.0, 29.7), c(-92.0, 29.6), c(-90.5, 29.1), c(-89.4, 29.0), c(-89.4, 30.2),
    c(-88.4, 30.3), c(-87.5, 30.3), c(-86.0, 30.4), c(-85.0, 29.7), c(-84.0, 30.1),
    c(-83.0, 29.1), c(-82.7, 28.0), c(-82.8, 27.0), c(-81.8, 26.1), c(-81.1, 25.2),
    c(-80.4, 25.2), c(-80.1, 26.5), c(-80.5, 28.0), c(-81.2, 29.5), c(-81.4, 30.7),
    c(-80.9, 32.0), c(-79.5, 33.0), c(-77.9, 33.9), c(-76.5, 34.7), c(-75.5, 35.3),
    c(-75.7, 36.8), c(-75.9, 37.2), c(-75.1, 38.4), c(-75.0, 39.3), c(-74.0, 40.5),
    c(-72.0, 41.0), c(-71.2, 41.5), c(-70.0, 41.7), c(-70.7, 42.7), c(-70.2, 43.6),
    c(-69.0, 44.1), c(-67.0, 44.8)
  ),
  border = rbind(
    c(-67.0, 44.8), c(-67.8, 45.7), c(-67.8, 47.1), c(-69.2, 47.45), c(-70.0, 46.4),
    c(-71.5, 45.0), c(-74.7, 45.0), c(-76.3, 44.2), c(-79.0, 43.3), c(-83.1, 42.2),
    c(-82.4, 43.1), c(-82.6, 45.3), c(-84.5, 46.5), c(-88.4, 48.3), c(-89.6, 48.0),
    c(-94.6, 48.7), c(-95.2, 49.0), c(-110.0, 49.0)
  ),
  mexico = rbind(
    c(-117.1, 32.5), c(-114.7, 32.7), c(-111.0, 31.3), c(-108.2, 31.8), c(-106.5, 31.8),
    c(-104.5, 29.6), c(-103.1, 29.0)
  ),
  michigan = rbind(
    c(-87.6, 41.8), c(-87.0, 41.7), c(-86.3, 42.4), c(-86.5, 44.0), c(-85.5, 45.2),
    c(-85.0, 45.7), c(-86.5, 45.9), c(-87.6, 45.1), c(-87.9, 44.2), c(-87.7, 43.0),
    c(-87.8, 42.0), c(-87.6, 41.8)
  )
)
basemap <- do.call(rbind, lapply(names(basemap_paths), function(path_name) {
  path <- basemap_paths[[path_name]]
  data.frame(path = path_name, lon = path[, 1], lat = path[, 2])
}))

# Plot: reads only df, the basemap and the constants above
lon <- df[[LONGITUDE]]
lat <- df[[LATITUDE]]
lon_pad <- 0.12 * diff(range(lon, na.rm = TRUE))
lat_pad <- 0.12 * diff(range(lat, na.rm = TRUE))
lon_range <- range(lon, na.rm = TRUE) + c(-lon_pad, lon_pad)
lat_range <- range(lat, na.rm = TRUE) + c(-lat_pad, lat_pad)

# Kernel density estimate; the bandwidth follows the rule of thumb of the data's own spread
ok <- is.finite(lon) & is.finite(lat)
kde <- MASS::kde2d(
  x    = lon[ok],
  y    = lat[ok],
  n    = 250,
  h    = c(MASS::bandwidth.nrd(lon[ok]), MASS::bandwidth.nrd(lat[ok])),
  lims = c(lon_range, lat_range)
)
grid <- expand.grid(lon = kde$x, lat = kde$y)
grid$density <- as.vector(kde$z)

# Region labels sit at the centroid of each region's events
centroids <- aggregate(df[c(LONGITUDE, LATITUDE)], by = list(region = df[[REGION]]), FUN = mean)

p <- ggplot() +
  geom_raster(
    data        = grid,
    mapping     = aes(x = lon, y = lat, fill = density, alpha = density),
    interpolate = TRUE
  ) +
  geom_path(
    data      = basemap[basemap$path != "michigan", ],
    mapping   = aes(x = lon, y = lat, group = path),
    color     = INK_SOFT, linewidth = 0.5
  ) +
  geom_path(
    data      = basemap[basemap$path == "michigan", ],
    mapping   = aes(x = lon, y = lat),
    color     = INK_SOFT, linewidth = 0.4, linetype = "dashed"
  ) +
  geom_label(
    data      = centroids,
    mapping   = aes(x = .data[[LONGITUDE]], y = .data[[LATITUDE]], label = region),
    fill      = ELEVATED_BG, color = INK, alpha = 0.85,
    linewidth = 0, size = 3.2, fontface = "italic"
  ) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values  = SEQ_FIELDS$values,
    name    = "Event density\n(relative)",
    breaks  = range(grid$density),
    labels  = c("sparse", "dense"),
    guide   = guide_colorbar(
      theme = theme(legend.key.width = unit(0.25, "in"), legend.key.height = unit(1.6, "in"))
    )
  ) +
  scale_alpha_continuous(range = c(0, 0.9), transform = "sqrt", guide = "none") +
  coord_fixed(
    ratio  = 1 / cos(mean(lat_range) * pi / 180),
    xlim   = lon_range,
    ylim   = lat_range,
    expand = FALSE
  ) +
  scale_x_continuous(labels = function(v) sprintf("%d°%s", abs(round(v)), ifelse(v < 0, "W", "E"))) +
  scale_y_continuous(labels = function(v) sprintf("%d°%s", abs(round(v)), ifelse(v < 0, "S", "N"))) +
  labs(
    title = "Convective Storm Event Density · heatmap-geographic · r · ggplot2 · anyplot.ai",
    x     = LONGITUDE,
    y     = LATITUDE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 11, margin = margin(b = 8)),
    plot.title.position = "plot",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 9),
    legend.position   = "right",
    plot.margin       = margin(10, 12, 10, 10)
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

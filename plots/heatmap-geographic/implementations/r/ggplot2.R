#' anyplot.ai
#' heatmap-geographic: Geographic Heatmap for Spatial Density
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2027-01-01

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Constants
KM_PER_DEG    <- 111.32  # length of one degree of latitude, in km
SMOOTH_KM     <- 110     # standard deviation of the Gaussian smoothing kernel, in km
ALPHA_MAX     <- 0.85    # opacity of the layer at and above the opaque density level
ALPHA_FULL_AT <- 0.25    # share of the peak density at which the layer reaches ALPHA_MAX
AREA_KM2      <- 1e4     # the color bar counts events per this many km2

# Columns: set these to your table's column names
LONGITUDE <- "Longitude"  # role: longitude
LATITUDE  <- "Latitude"   # role: latitude

# Data: replace this block with your own table, for example df <- read.csv("events.csv", check.names = FALSE)
# Simulated convective storm events in four regions of the eastern United States
set.seed(42)
gulf_coast   <- data.frame(lon = rnorm(420, -90, 3.0), lat = rnorm(420, 30, 1.8))
great_plains <- data.frame(lon = rnorm(500, -96, 4.5), lat = rnorm(500, 37, 3.0))
appalachians <- data.frame(lon = rnorm(330, -79, 2.5), lat = rnorm(330, 40, 2.2))
florida_pen  <- data.frame(lon = rnorm(250, -82, 1.5), lat = rnorm(250, 27, 1.5))
events <- rbind(gulf_coast, great_plains, appalachians, florida_pen)
df <- tibble::tibble(
  !!LONGITUDE := events$lon,
  !!LATITUDE  := events$lat
)

# Plot: reads only df and the constants above
df <- df[stats::complete.cases(df), ]
lon <- df[[LONGITUDE]]
lat <- df[[LATITUDE]]

# Map extent: the events plus a margin of four smoothing lengths
pad_lat   <- 4 * SMOOTH_KM / KM_PER_DEG
mid_lat   <- mean(range(lat))
km_per_lon_deg <- KM_PER_DEG * cos(mid_lat * pi / 180)
pad_lon   <- 4 * SMOOTH_KM / km_per_lon_deg
lon_range <- range(lon) + c(-1, 1) * pad_lon
lat_range <- range(lat) + c(-1, 1) * pad_lat

# Gaussian kernel density with a round-km bandwidth (kde2d takes 4 x the kernel sd)
kde <- MASS::kde2d(
  lon, lat,
  n    = 300,
  h    = 4 * SMOOTH_KM / c(km_per_lon_deg, KM_PER_DEG),
  lims = c(lon_range, lat_range)
)
grid <- expand.grid(lon = kde$x, lat = kde$y)
# events per AREA_KM2 at each cell (a degree of longitude is shorter away from the equator)
cell_km2     <- KM_PER_DEG^2 * cos(grid$lat * pi / 180)
grid$density <- as.vector(kde$z) * nrow(df) / cell_km2 * AREA_KM2
# opacity rises from zero with the density
grid$opacity <- ALPHA_MAX * pmin(1, grid$density / (ALPHA_FULL_AT * max(grid$density)))

# State abbreviations at the centers of R's built-in state data, inside the map extent
states <- data.frame(abb = datasets::state.abb, lon = datasets::state.center$x, lat = datasets::state.center$y)
states <- states[states$lon > lon_range[1] & states$lon < lon_range[2] &
                   states$lat > lat_range[1] & states$lat < lat_range[2], ]

p <- ggplot() +
  geom_raster(
    data        = grid,
    mapping     = aes(x = lon, y = lat, fill = density, alpha = opacity),
    interpolate = TRUE
  ) +
  scale_alpha_identity() +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values  = SEQ_FIELDS$values,
    limits  = c(0, NA),
    breaks  = scales::breaks_pretty(n = 5),
    name    = "Storm Density (events per 10,000 km²)",
    guide   = guide_colorbar(
      position       = "bottom",
      direction      = "horizontal",
      theme          = theme(legend.key.width = unit(2.6, "in"), legend.key.height = unit(0.14, "in")),
      title.position = "top",
      title.hjust    = 0.5,
      ticks.colour   = PAGE_BG,
      frame.colour   = NA
    )
  )

# Halo: the state labels are also drawn in the page color, shifted around their ink, so they read on any cell
halo_step <- 0.12  # degrees of latitude
angles    <- seq(0, 2 * pi, length.out = 13)[-13]
halo <- do.call(rbind, lapply(angles, \(a) transform(
  states,
  lon = lon + halo_step * cos(a) / cos(mid_lat * pi / 180),
  lat = lat + halo_step * sin(a)
)))
p <- p + geom_text(data = halo, mapping = aes(x = lon, y = lat, label = abb),
                   color = PAGE_BG, size = 2.5, fontface = "bold")

p <- p +
  geom_text(data = states, mapping = aes(x = lon, y = lat, label = abb),
            color = INK, size = 2.5, fontface = "bold") +
  coord_fixed(
    ratio  = 1 / cos(mid_lat * pi / 180),  # 1 km spans the same length east-west and north-south
    xlim   = lon_range,
    ylim   = lat_range,
    expand = FALSE
  ) +
  scale_x_continuous(labels = \(x) paste0(abs(x), "°", ifelse(x < 0, "W", "E"))) +
  scale_y_continuous(labels = \(y) paste0(abs(y), "°", ifelse(y < 0, "S", "N"))) +
  labs(
    title = "Storm Events · heatmap-geographic · r · ggplot2 · anyplot.ai",
    x     = LONGITUDE,
    y     = LATITUDE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major    = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor    = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    plot.title          = element_text(color = INK, size = 11, margin = margin(b = 8)),
    plot.title.position = "plot",
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 9),
    plot.margin         = margin(12, 16, 12, 12)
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

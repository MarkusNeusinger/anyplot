#' anyplot.ai
#' scatter-3d: 3D Scatter Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

set.seed(42)

# --- Theme tokens ------------------------------------------------------------
THEME            <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG          <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK              <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT         <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint sequential ramp for marks (colored points on the page), stops per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
X_MM        <- "X (mm)"         # role: x
Y_MM        <- "Y (mm)"         # role: y
Z_MM        <- "Z (mm)"         # role: z
DEFECT_SIZE <- "Defect size (µm)" # role: color
ZONE        <- "Zone"           # role: extra

# Data: replace this block with your own table, for example df <- read.csv("defects.csv", check.names = FALSE)
# CT-scanned porosity defects inside a 3D-printed titanium bracket: three weak
# layer-adhesion zones plus scattered background porosity, in build-plate
# coordinates (mm). Defect size (micrometers) is the 4th variable.
set.seed(42)
n_zone      <- 55
zone_x      <- c(-9, 7, 1)
zone_y      <- c(6, -7, 9)
zone_z      <- c(5, 7, -6)
zone_spread <- c(2.6, 3.1, 2.3)

x <- c(
  rnorm(n_zone, zone_x[1], zone_spread[1]),
  rnorm(n_zone, zone_x[2], zone_spread[2]),
  rnorm(n_zone, zone_x[3], zone_spread[3]),
  runif(20, -15, 15)
)
y <- c(
  rnorm(n_zone, zone_y[1], zone_spread[1]),
  rnorm(n_zone, zone_y[2], zone_spread[2]),
  rnorm(n_zone, zone_y[3], zone_spread[3]),
  runif(20, -15, 15)
)
z <- c(
  rnorm(n_zone, zone_z[1], zone_spread[1]),
  rnorm(n_zone, zone_z[2], zone_spread[2]),
  rnorm(n_zone, zone_z[3], zone_spread[3]),
  runif(20, -15, 15)
)
defect_size_um <- c(
  rgamma(n_zone, shape = 6, scale = 8) + 15,
  rgamma(n_zone, shape = 5, scale = 7) + 15,
  rgamma(n_zone, shape = 7, scale = 6) + 15,
  rgamma(20, shape = 2, scale = 6) + 10
)
df <- tibble::tibble(
  !!X_MM        := x,
  !!Y_MM        := y,
  !!Z_MM        := z,
  !!DEFECT_SIZE := defect_size_um,
  !!ZONE        := c(rep(c("Zone A", "Zone B", "Zone C"), each = n_zone), rep(NA_character_, 20))
)

# Plot: reads only df and the constants above
# --- Orthographic projection (azimuth 35°, elevation 20°) --------------------
# ggplot2 has no native 3D geom, so the third axis is folded into 2D screen
# space via a standard rotate-then-project transform (the same math a 3D
# chart library applies internally), rendered with geom_point/geom_segment.
az <- 35 * pi / 180
el <- 20 * pi / 180

project <- function(px, py, pz) {
  x_rot <- px * cos(az) + py * sin(az)
  y_rot <- -px * sin(az) + py * cos(az)
  list(proj_x = x_rot, proj_y = y_rot * cos(el) - pz * sin(el))
}

proj  <- project(df[[X_MM]], df[[Y_MM]], df[[Z_MM]])
depth <- (-df[[X_MM]] * sin(az) + df[[Y_MM]] * cos(az)) * sin(el) + df[[Z_MM]] * cos(el) # larger = closer

points_df <- tibble(
  proj_x = proj$proj_x,
  proj_y = proj$proj_y,
  depth  = depth,
  size_value = df[[DEFECT_SIZE]]
) %>%
  mutate(
    depth_norm  = rescale(depth, to = c(0, 1)),
    # Power curve (not linear) spreads size/alpha further apart across depth,
    # so overlapping points in the densest cluster cores separate more clearly.
    point_size  = 1.8 + depth_norm^1.3 * 3.0,
    point_alpha = 0.32 + depth_norm^1.3 * 0.55
  ) %>%
  arrange(depth)

# --- Bounding-box wireframe (static 3D reference frame) ----------------------
pad <- 1.15
xr  <- range(df[[X_MM]], na.rm = TRUE) * pad
yr  <- range(df[[Y_MM]], na.rm = TRUE) * pad
zr  <- range(df[[Z_MM]], na.rm = TRUE) * pad

corners       <- expand.grid(cx = xr, cy = yr, cz = zr)
corner_proj   <- project(corners$cx, corners$cy, corners$cz)
corners$proj_x <- corner_proj$proj_x
corners$proj_y <- corner_proj$proj_y

edge_from <- c(1, 3, 5, 7, 1, 2, 5, 6, 1, 2, 3, 4)
edge_to   <- c(2, 4, 6, 8, 3, 4, 7, 8, 5, 6, 7, 8)
edges_df <- tibble(
  x    = corners$proj_x[edge_from],
  y    = corners$proj_y[edge_from],
  xend = corners$proj_x[edge_to],
  yend = corners$proj_y[edge_to]
)

# --- Axis labels, extended past the box tips along their own direction -------
tip_idx  <- c(2, 3, 5) # X, Y, Z edges all start at corner 1
dir_x    <- corners$proj_x[tip_idx] - corners$proj_x[1]
dir_y    <- corners$proj_y[tip_idx] - corners$proj_y[1]
dir_len  <- sqrt(dir_x^2 + dir_y^2)
unit_x   <- dir_x / dir_len
unit_y   <- dir_y / dir_len
label_gap <- 8.2 # generous clearance so axis titles clear nearby data points

axis_labels <- tibble(
  label = c(X_MM, Y_MM, Z_MM),
  x     = corners$proj_x[tip_idx] + unit_x * label_gap,
  y     = corners$proj_y[tip_idx] + unit_y * label_gap
)

# --- Numeric tick references along each axis edge (mid/high mm values) -------
# Reviewers noted the box had no coordinate scale; nudge each tick label
# perpendicular to its edge so it reads as a ruler mark, not edge clutter.
# The low end (-15) sits at the shared tri-axis corner for all three axes, so
# it is skipped here — labeling it three times over would just overlap.
tick_hi     <- 5 * floor(min(abs(c(xr, yr, zr))) / 5)
tick_vals   <- c(0, tick_hi)
tick_nudge  <- c(-2.6, 1.4, 1.4) # X edge runs through Zone B, so its ruler marks sit on the far side
tick_x_proj <- project(tick_vals, rep(yr[1], 2), rep(zr[1], 2))
tick_y_proj <- project(rep(xr[1], 2), tick_vals, rep(zr[1], 2))
tick_z_proj <- project(rep(xr[1], 2), rep(yr[1], 2), tick_vals)

tick_labels <- tibble(
  label = as.character(rep(tick_vals, 3)),
  x = c(tick_x_proj$proj_x, tick_y_proj$proj_x, tick_z_proj$proj_x) -
    rep(unit_y * tick_nudge, each = 2),
  y = c(tick_x_proj$proj_y, tick_y_proj$proj_y, tick_z_proj$proj_y) +
    rep(unit_x * tick_nudge, each = 2)
)

# --- Zone callouts, linking the projected scatter back to the CT-scan narrative
# Each callout sits well outside its dense point cluster, with a thin leader
# segment back to the cluster centroid, so the label never lands on top of
# 55+ overlapping alpha-blended points. Offsets are hand-tuned per zone (not
# a single radial push-out) because Zone B's cluster sits almost exactly
# along the same sightline as the X-axis tip/title, so pushing it further
# out along that line would just collide with "X (mm)" instead.
zone_centers <- df %>%
  filter(!is.na(.data[[ZONE]])) %>%
  group_by(zone = .data[[ZONE]]) %>%
  summarise(cx = mean(.data[[X_MM]], na.rm = TRUE), cy = mean(.data[[Y_MM]], na.rm = TRUE),
            cz = mean(.data[[Z_MM]], na.rm = TRUE), .groups = "drop")
zone_proj    <- project(zone_centers$cx, zone_centers$cy, zone_centers$cz)
zone_off_x   <- rep_len(c(-6.5, -8.5, 6.5), nrow(zone_centers)) # in zone order A, B, C
zone_off_y   <- rep_len(c(7.5, -6.5, 7.5), nrow(zone_centers))

zone_labels <- tibble(
  label = zone_centers$zone,
  x     = zone_proj$proj_x + zone_off_x,
  y     = zone_proj$proj_y + zone_off_y
)

zone_leaders <- tibble(
  x    = zone_proj$proj_x,
  y    = zone_proj$proj_y,
  xend = zone_proj$proj_x + zone_off_x * 0.82,
  yend = zone_proj$proj_y + zone_off_y * 0.82
)

# --- Plot ---------------------------------------------------------------------
p <- ggplot() +
  geom_segment(
    data = edges_df,
    aes(x = x, y = y, xend = xend, yend = yend),
    color = INK_SOFT, linewidth = 0.35, alpha = 0.5
  ) +
  geom_point(
    data = points_df,
    aes(x = proj_x, y = proj_y, color = size_value,
        size = point_size, alpha = point_alpha)
  ) +
  geom_text(
    data = tick_labels,
    aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 2.6, alpha = 0.9
  ) +
  geom_text(
    data = axis_labels,
    aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 3.2, fontface = "bold"
  ) +
  geom_segment(
    data = zone_leaders,
    aes(x = x, y = y, xend = xend, yend = yend),
    color = INK_SOFT, linewidth = 0.3, alpha = 0.7
  ) +
  geom_text(
    data = zone_labels,
    aes(x = x, y = y, label = label),
    color = INK, size = 3.1, fontface = "italic"
  ) +
  scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
                        name = DEFECT_SIZE) +
  scale_size_identity() +
  scale_alpha_identity() +
  coord_fixed(ratio = 1, clip = "off") +
  labs(
    title   = "scatter-3d · r · ggplot2 · anyplot.ai",
    caption = sprintf("CT porosity defects in a 3D-printed titanium bracket · build-plate coords, ±%g mm", tick_hi)
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5,
                                      margin = margin(b = 10)),
    plot.caption      = element_text(color = INK_SOFT, size = 8, hjust = 0.5,
                                      margin = margin(t = 10)),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.position   = "bottom",
    legend.key.width  = unit(0.9, "in"),
    plot.margin       = margin(15, 25, 15, 15)
  )

# --- Save (PNG, both themes) ---------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' wireframe-3d-basic: Basic 3D Wireframe Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-09-10

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
BRAND    <- "#009E73"

# Constants
TICK_CLEARANCE <- 7  # sideways screen shift of the X/Y tick labels, in projected units

# --- Camera: orthographic projection (elevation 30, azimuth 45) ---------------
# ggplot2 has no 3D grammar, so the mesh is projected to 2D screen coordinates
# ourselves (the same technique any static 3D renderer uses under the hood),
# then drawn with plain geom_polygon/geom_segment/geom_text.
elev <- 30 * pi / 180
azim <- 45 * pi / 180

view_dir  <- c(cos(elev) * cos(azim), cos(elev) * sin(azim), sin(elev))
world_up  <- c(0, 0, 1)
right_axis <- c(
  view_dir[2] * world_up[3] - view_dir[3] * world_up[2],
  view_dir[3] * world_up[1] - view_dir[1] * world_up[3],
  view_dir[1] * world_up[2] - view_dir[2] * world_up[1]
)
right_axis <- right_axis / sqrt(sum(right_axis^2))
up_axis <- c(
  right_axis[2] * view_dir[3] - right_axis[3] * view_dir[2],
  right_axis[3] * view_dir[1] - right_axis[1] * view_dir[3],
  right_axis[1] * view_dir[2] - right_axis[2] * view_dir[1]
)

z_lift <- 3.5  # visual height exaggeration so the shallow ripple reads clearly
project_x <- function(x, y, z) x * right_axis[1] + y * right_axis[2] + z * z_lift * right_axis[3]
project_y <- function(x, y, z) x * up_axis[1]    + y * up_axis[2]    + z * z_lift * up_axis[3]
depth_toward_camera <- function(x, y, z) x * view_dir[1] + y * view_dir[2] + z * z_lift * view_dir[3]

# Columns: set these to your table's column names
X_AXIS <- "X"  # role: x
Y_AXIS <- "Y"  # role: y
Z_AXIS <- "Z"  # role: z

# Data: replace this block with your own long table, for example df <- read.csv("surface.csv", check.names = FALSE)
set.seed(42)
grid_vals <- seq(-6, 6, length.out = 30)
df <- tibble::as_tibble(expand.grid(x = grid_vals, y = grid_vals))
df <- tibble::tibble(
  !!X_AXIS := df$x,
  !!Y_AXIS := df$y,
  !!Z_AXIS := sin(sqrt(df$x^2 + df$y^2))
)

# Plot: reads only df and the constants above
x_vals <- sort(unique(df[[X_AXIS]]))
y_vals <- sort(unique(df[[Y_AXIS]]))
nx <- length(x_vals)
ny <- length(y_vals)
z_grid <- tapply(df[[Z_AXIS]], list(df[[X_AXIS]], df[[Y_AXIS]]), mean)
x_lo <- min(x_vals); x_hi <- max(x_vals)
y_lo <- min(y_vals); y_hi <- max(y_vals)

z_range <- range(df[[Z_AXIS]], na.rm = TRUE)
floor_z <- z_range[1] - 0.3
ceil_z  <- z_range[2] + 0.3

# --- Mesh quads with painter's-algorithm hidden-line removal ------------------
# Each grid cell becomes a filled quad. Quads are drawn back-to-front (farthest
# from the camera first) with an opaque page-background fill, so nearer quads
# occlude the grid lines sitting behind them - the same trick base R's persp()
# uses instead of a real z-buffer. This lets the mesh resolution sit inside the
# spec's recommended 20x20-50x50 range without the interior crosshatching a
# flat semi-transparent wireframe produces.
n_cells <- (nx - 1) * (ny - 1)
i_idx <- rep(seq_len(nx - 1), each = ny - 1)
j_idx <- rep(seq_len(ny - 1), times = nx - 1)
corner_i <- cbind(i_idx, i_idx + 1, i_idx + 1, i_idx)
corner_j <- cbind(j_idx, j_idx,     j_idx + 1, j_idx + 1)
cx <- matrix(x_vals[corner_i], ncol = 4)
cy <- matrix(y_vals[corner_j], ncol = 4)
cz <- matrix(z_grid[cbind(as.vector(corner_i), as.vector(corner_j))], ncol = 4)
quad_depth <- rowMeans(depth_toward_camera(cx, cy, cz))
mesh <- data.frame(
  quad_id = rep(seq_len(n_cells), times = 4),
  corner  = rep(1:4, each = n_cells),
  px      = as.vector(project_x(cx, cy, cz)),
  py      = as.vector(project_y(cx, cy, cz))
)

# Farthest quad gets draw_rank 1 (painted first); nearest gets n_cells (painted
# last, on top). The fill itself must stay fully opaque for the occlusion to
# work - only the edge colour's alpha channel is faded with depth, as a subtle
# depth cue (bolder edges up close, softer far away).
draw_rank      <- rank(quad_depth, ties.method = "first")
mesh$draw_rank <- draw_rank[mesh$quad_id]
fade           <- 0.55 + 0.45 * (mesh$draw_rank - 1) / (n_cells - 1)
brand_rgb      <- col2rgb(BRAND) / 255
mesh$edge_color <- rgb(brand_rgb[1], brand_rgb[2], brand_rgb[3], alpha = fade)
mesh <- mesh[order(mesh$draw_rank, mesh$corner), ]

# --- Floor reference plane (spatial grounding) ---------------------------------
x_span <- x_hi - x_lo
y_span <- y_hi - y_lo
floor_plane <- data.frame(
  x = c(x_lo, x_hi, x_hi, x_lo),
  y = c(y_lo, y_lo, y_hi, y_hi),
  z = floor_z
)
floor_plane$px <- project_x(floor_plane$x, floor_plane$y, floor_plane$z)
floor_plane$py <- project_y(floor_plane$x, floor_plane$y, floor_plane$z)

# --- Axis box: three edges meeting at the front-left-bottom corner ------------
axis_lines <- data.frame(
  x    = c(x_lo, x_lo, x_lo),
  y    = c(y_lo, y_lo, y_lo),
  z    = c(floor_z, floor_z, floor_z),
  xend = c(x_hi, x_lo, x_lo),
  yend = c(y_lo, y_hi, y_lo),
  zend = c(floor_z, floor_z, ceil_z)
)
axis_lines$px    <- project_x(axis_lines$x, axis_lines$y, axis_lines$z)
axis_lines$py    <- project_y(axis_lines$x, axis_lines$y, axis_lines$z)
axis_lines$pxend <- project_x(axis_lines$xend, axis_lines$yend, axis_lines$zend)
axis_lines$pyend <- project_y(axis_lines$xend, axis_lines$yend, axis_lines$zend)

x_breaks <- seq(x_lo, x_hi, length.out = 5)
y_breaks <- seq(y_lo, y_hi, length.out = 5)
z_breaks <- seq(round(z_range[1]), round(z_range[2]))

ticks <- rbind(
  data.frame(x = x_breaks, y = y_lo - 0.3 * y_span, z = floor_z, label = x_breaks, label_side = TRUE),
  data.frame(x = x_lo - 0.3 * x_span, y = y_breaks, z = floor_z, label = y_breaks, label_side = FALSE)
)
ticks$px <- project_x(ticks$x, ticks$y, ticks$z)
ticks$py <- project_y(ticks$x, ticks$y, ticks$z)

# The X- and Y-tick label columns sit on the mesh's near side, where the
# wireframe's screen footprint is widest. Shift each column sideways, away from
# the vertical Z axis, by a fixed screen offset so no label lands in the mesh.
tick_clearance <- TICK_CLEARANCE
ticks$px <- ticks$px + ifelse(ticks$label_side, tick_clearance, -tick_clearance)

# Z ticks sit on the vertical axis line itself; nudge the label text
# (not the axis line) sideways into the open gap left of the mesh, well past
# the Y-axis tick column so the two label groups don't merge into one line.
z_ticks <- data.frame(x = x_lo, y = y_lo, z = z_breaks, label = z_breaks)
z_ticks$px <- project_x(z_ticks$x, z_ticks$y, z_ticks$z) - 13
z_ticks$py <- project_y(z_ticks$x, z_ticks$y, z_ticks$z)

axis_labels <- data.frame(
  x     = c(x_hi + 0.28 * x_span, x_lo, x_lo),
  y     = c(y_lo, y_hi + 0.28 * y_span, y_lo),
  z     = c(floor_z, floor_z, ceil_z + 1.0),
  label = c(X_AXIS, Y_AXIS, Z_AXIS)
)
axis_labels$px <- project_x(axis_labels$x, axis_labels$y, axis_labels$z)
axis_labels$py <- project_y(axis_labels$x, axis_labels$y, axis_labels$z)

# --- Plot -----------------------------------------------------------------
p <- ggplot() +
  geom_polygon(data = floor_plane, aes(px, py),
               fill = NA, color = INK_SOFT, linewidth = 0.4, alpha = 0.4) +
  geom_polygon(data = mesh, aes(px, py, group = draw_rank, colour = I(edge_color)),
               fill = PAGE_BG, linewidth = 0.25) +
  geom_segment(data = axis_lines, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, linewidth = 0.6) +
  geom_text(data = ticks, aes(px, py, label = label),
            color = INK_SOFT, size = 3.3) +
  geom_text(data = z_ticks, aes(px, py, label = label),
            color = INK_SOFT, size = 3.3) +
  geom_text(data = axis_labels, aes(px, py, label = label),
            color = INK, size = 3.6, fontface = "bold") +
  labs(title = "wireframe-3d-basic · r · ggplot2 · anyplot.ai") +
  coord_fixed(ratio = 1, clip = "off") +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 14)),
    plot.margin      = margin(t = 20, r = 30, b = 10, l = 30)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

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
X_COL <- "x"  # role: x
Y_COL <- "y"  # role: y
Z_COL <- "z"  # role: z

# Data: ripple surface z = sin(sqrt(x^2 + y^2)); replace with your own long table of grid points
set.seed(42)
grid_n <- 30
grid <- expand.grid(x = seq(-6, 6, length.out = grid_n), y = seq(-6, 6, length.out = grid_n))
df <- tibble::tibble(
  !!X_COL := grid$x,
  !!Y_COL := grid$y,
  !!Z_COL := sin(sqrt(grid$x^2 + grid$y^2))
)

# Plot: reads only df and the constants above
df <- df[stats::complete.cases(df[[X_COL]], df[[Y_COL]]), ]
x_vals <- sort(unique(df[[X_COL]]))
y_vals <- sort(unique(df[[Y_COL]]))
nx <- length(x_vals)
ny <- length(y_vals)
z_mat  <- matrix(NA_real_, nrow = length(x_vals), ncol = length(y_vals))
z_mat[cbind(match(df[[X_COL]], x_vals), match(df[[Y_COL]], y_vals))] <- df[[Z_COL]]

z_range <- range(z_mat, na.rm = TRUE)
floor_z <- z_range[1] - 0.3
ceil_z  <- z_range[2] + 0.3
x_lim <- range(x_vals)
y_lim <- range(y_vals)

# --- Mesh quads with painter's-algorithm hidden-line removal ------------------
# Each grid cell becomes a filled quad. Quads are drawn back-to-front (farthest
# from the camera first) with an opaque page-background fill, so nearer quads
# occlude the grid lines sitting behind them - the same trick base R's persp()
# uses instead of a real z-buffer. This lets the mesh resolution sit inside the
# spec's recommended 20x20-50x50 range without the interior crosshatching a
# flat semi-transparent wireframe produces.
n_cells <- (nx - 1) * (ny - 1)
mesh <- data.frame(
  quad_id = integer(n_cells * 4),
  corner  = integer(n_cells * 4),
  px      = numeric(n_cells * 4),
  py      = numeric(n_cells * 4)
)
quad_depth <- numeric(n_cells)

row  <- 1
quad <- 1
for (i in seq_len(nx - 1)) {
  for (j in seq_len(ny - 1)) {
    cx <- c(x_vals[i], x_vals[i + 1], x_vals[i + 1], x_vals[i])
    cy <- c(y_vals[j], y_vals[j],     y_vals[j + 1],  y_vals[j + 1])
    cz <- c(z_mat[i, j], z_mat[i + 1, j], z_mat[i + 1, j + 1], z_mat[i, j + 1])
    if (anyNA(cz)) next  # cell with a missing corner: no quad
    idx <- row:(row + 3)
    mesh$quad_id[idx] <- quad
    mesh$corner[idx]  <- 1:4
    mesh$px[idx] <- project_x(cx, cy, cz)
    mesh$py[idx] <- project_y(cx, cy, cz)
    quad_depth[quad] <- mean(depth_toward_camera(cx, cy, cz))
    row  <- row + 4
    quad <- quad + 1
  }
}

n_cells <- quad - 1
mesh <- mesh[seq_len(row - 1), ]
quad_depth <- quad_depth[seq_len(n_cells)]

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
floor_plane <- data.frame(
  x = c(-6, 6, 6, -6),
  y = c(-6, -6, 6, 6),
  z = floor_z
)
floor_plane$px <- project_x(floor_plane$x, floor_plane$y, floor_plane$z)
floor_plane$py <- project_y(floor_plane$x, floor_plane$y, floor_plane$z)

# --- Axes: X along the front-left floor edge, Y along the front-right edge,
# Z on a vertical line at the left corner. All sit outside the mesh footprint,
# so ticks and labels never touch the mesh lines.
x_breaks <- c(-6, -3, 0, 3, 6)
y_breaks <- c(-6, -3, 0, 3, 6)
z_breaks <- c(-1, 0, 1)
tick_len <- 0.5
label_gap <- 1.7

# Tick marks (px/py = start on the axis, pxend/pyend = outward end)
tick_marks <- rbind(
  data.frame(x = x_breaks, y = 6, z = floor_z, xend = x_breaks, yend = 6 + tick_len, zend = floor_z),
  data.frame(x = 6, y = y_breaks, z = floor_z, xend = 6 + tick_len, yend = y_breaks, zend = floor_z)
)
tick_marks$px    <- project_x(tick_marks$x, tick_marks$y, tick_marks$z)
tick_marks$py    <- project_y(tick_marks$x, tick_marks$y, tick_marks$z)
tick_marks$pxend <- project_x(tick_marks$xend, tick_marks$yend, tick_marks$zend)
tick_marks$pyend <- project_y(tick_marks$xend, tick_marks$yend, tick_marks$zend)

ticks <- rbind(
  data.frame(x = x_breaks, y = 6 + label_gap, z = floor_z, label = x_breaks),
  data.frame(x = 6 + label_gap, y = y_breaks, z = floor_z, label = y_breaks)
)
ticks$px <- project_x(ticks$x, ticks$y, ticks$z)
ticks$py <- project_y(ticks$x, ticks$y, ticks$z)

# Z axis line at the left corner, with short tick marks pointing left
z_axis <- data.frame(px = project_x(-6, 6, floor_z), py = project_y(-6, 6, floor_z),
                     pxend = project_x(-6, 6, ceil_z), pyend = project_y(-6, 6, ceil_z))
z_ticks <- data.frame(label = z_breaks)
z_ticks$py    <- project_y(-6, 6, z_breaks)
z_ticks$px    <- project_x(-6, 6, z_breaks)
z_ticks$pxend <- z_ticks$px - 0.35
z_ticks$pxlab <- z_ticks$px - 0.95

axis_labels <- data.frame(
  x     = c(0, 6 + 4.6, -6),
  y     = c(6 + 4.6, 0, 6),
  z     = c(floor_z, floor_z, ceil_z + 0.9),
  label = c("X", "Y", "Z")
)
axis_labels$px <- project_x(axis_labels$x, axis_labels$y, axis_labels$z)
axis_labels$py <- project_y(axis_labels$x, axis_labels$y, axis_labels$z)

# --- Plot -----------------------------------------------------------------
p <- ggplot() +
  geom_polygon(data = floor_plane, aes(px, py),
               fill = NA, color = INK_SOFT, linewidth = 0.4) +
  geom_segment(data = z_axis, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, linewidth = 0.5) +
  geom_segment(data = z_ticks, aes(x = px, y = py, xend = pxend, yend = py),
               color = INK_SOFT, linewidth = 0.4) +
  geom_segment(data = tick_marks, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, linewidth = 0.4) +
  geom_polygon(data = mesh, aes(px, py, group = draw_rank, colour = I(edge_color)),
               fill = PAGE_BG, linewidth = 0.25) +
  geom_text(data = ticks, aes(px, py, label = label),
            color = INK_SOFT, size = 3.3) +
  geom_text(data = z_ticks, aes(pxlab, py, label = label),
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

#' anyplot.ai
#' contour-3d: 3D Contour Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp (fields stops): the colored cells fill the plot
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
X <- "x (m)"       # role: x
Y <- "y (m)"       # role: y
Z <- "E (kV/m)"    # role: z

# Data: replace this block with your own table, for example df <- read.csv("field.csv", check.names = FALSE)
# Electric field intensity around a point charge on a 40x40 grid, one row per grid point.
# A single smooth peak keeps the isolines nested and legible in projection.
set.seed(42)
grid_n <- 40
field_intensity <- function(x1, x2) {
  3.4 * exp(-((x1 - 0.4)^2 / 5.0 + (x2 + 0.3)^2 / 7.2))
}
df <- expand.grid(
  x = seq(-4, 4, length.out = grid_n),
  y = seq(-4, 4, length.out = grid_n)
)
df <- tibble::tibble(
  !!X := df$x,
  !!Y := df$y,
  !!Z := field_intensity(df$x, df$y)
)

# Plot: reads only df and the constants above
x_vals <- sort(unique(df[[X]]))
y_vals <- sort(unique(df[[Y]]))
z_mat <- matrix(NA_real_, nrow = length(x_vals), ncol = length(y_vals))
cell <- cbind(match(df[[X]], x_vals), match(df[[Y]], y_vals))
filled <- !is.na(df[[Z]]) & !is.na(cell[, 1]) & !is.na(cell[, 2])
z_mat[cell[filled, , drop = FALSE]] <- df[[Z]][filled]

x_min <- min(x_vals); x_max <- max(x_vals)
y_min <- min(y_vals); y_max <- max(y_vals)
z_min <- min(z_mat, na.rm = TRUE)
z_max <- max(z_mat, na.rm = TRUE)

# Base plane at the lower whole number of the field; E ticks on whole steps
floor_z <- floor(z_min)
z_breaks <- pretty(c(floor_z, z_max), n = 4)
z_breaks <- z_breaks[z_breaks >= floor_z & z_breaks <= z_max]
z_step <- (max(z_breaks) - min(z_breaks)) / max(length(z_breaks) - 1, 1)
z_top <- max(z_max, max(z_breaks) + z_step / 2)
x_breaks <- pretty(x_vals, n = 4); x_breaks <- x_breaks[x_breaks >= x_min & x_breaks <= x_max]
y_breaks <- pretty(y_vals, n = 4); y_breaks <- y_breaks[y_breaks >= y_min & y_breaks <= y_max]

span_xy <- max(x_max - x_min, y_max - y_min)
u <- span_xy / 8  # drawing unit: the sizes below scale with the grid

# --- Camera: orthographic, elevation 28, azimuth 40 --------------------------
# ggplot2 has no 3D grammar, so the mesh, the level curves and the axes are
# projected to the screen here and drawn as polygons. The camera stands beyond
# the (x_min, y_min) corner: x runs to the right, y to the left, E upward, so
# the turn from x to y is counter-clockwise seen from above (right-handed).
elev <- 28 * pi / 180
azim <- 40 * pi / 180
right_axis <- c(sin(azim), -cos(azim), 0)
up_axis <- c(cos(azim) * sin(elev), sin(azim) * sin(elev), cos(elev))
Z_LIFT <- 0.56 * span_xy / (z_top - floor_z)  # vertical exaggeration
project_x <- function(x, y, z) x * right_axis[1] + y * right_axis[2] + z * Z_LIFT * right_axis[3]
project_y <- function(x, y, z) x * up_axis[1] + y * up_axis[2] + z * Z_LIFT * up_axis[3]
# Distance behind the camera: larger values lie farther away
depth_of <- function(x, y) x * cos(azim) + y * sin(azim)

# Cut a polygon (rows x, y, z) at one level and keep the part above or below it
clip_level <- function(poly, level, keep_above) {
  s <- if (keep_above) poly[, 3] - level else level - poly[, 3]
  out <- NULL
  for (k in seq_len(nrow(poly))) {
    m <- if (k == nrow(poly)) 1 else k + 1
    if (s[k] >= 0) out <- rbind(out, poly[k, ])
    if ((s[k] >= 0) != (s[m] >= 0)) {
      out <- rbind(out, poly[k, ] + s[k] / (s[k] - s[m]) * (poly[m, ] - poly[k, ]))
    }
  }
  out
}

# Thin quadrilaterals along segments: lines that can be depth-sorted with the surface
ribbon <- function(px1, py1, px2, py2, half_width) {
  len <- pmax(sqrt((px2 - px1)^2 + (py2 - py1)^2), 1e-9)
  tx <- (px2 - px1) / len * half_width
  ty <- (py2 - py1) / len * half_width
  list(
    px = c(t(cbind(px1 - tx - ty, px2 + tx - ty, px2 + tx + ty, px1 - tx + ty))),
    py = c(t(cbind(py1 - ty + tx, py2 + ty + tx, py2 + ty - tx, py1 - ty - tx)))
  )
}

# --- Level curves and color bands ---------------------------------------------
contour_levels <- pretty(c(z_min, z_max), n = 6)
contour_levels <- contour_levels[contour_levels > z_min & contour_levels < z_max]
band_edges <- c(z_min, contour_levels, z_max)
band_mid <- (band_edges[-length(band_edges)] + band_edges[-1]) / 2

# One ramp colors the bands; the stepped scale draws the matching color bar
band_scale <- scale_colour_stepsn(
  colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
  breaks = contour_levels, limits = c(z_min, z_max), name = Z
)
band_ramp <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
band_cols <- band_ramp((band_mid - z_min) / (z_max - z_min))

# --- Surface as triangles, cut exactly at every level --------------------------
# A band polygon ends on a level curve and the curve is drawn on that very edge.
cell_i <- rep(seq_len(length(x_vals) - 1), times = length(y_vals) - 1)
cell_j <- rep(seq_len(length(y_vals) - 1), each = length(x_vals) - 1)
tri_i <- rbind(outer(cell_i, c(0, 1, 1), "+"), outer(cell_i, c(0, 1, 0), "+"))
tri_j <- rbind(outer(cell_j, c(0, 0, 1), "+"), outer(cell_j, c(0, 1, 1), "+"))
tri_x <- matrix(x_vals[tri_i], ncol = 3)
tri_y <- matrix(y_vals[tri_j], ncol = 3)
tri_z <- matrix(z_mat[cbind(as.vector(tri_i), as.vector(tri_j))], ncol = 3)
tri_depth <- depth_of(rowMeans(tri_x), rowMeans(tri_y))

band_list <- list()
curve_list <- list()
for (t in which(!is.na(rowSums(tri_z)))) {
  tri <- cbind(tri_x[t, ], tri_y[t, ], tri_z[t, ])
  k_lo <- findInterval(min(tri[, 3]), contour_levels) + 1
  k_hi <- findInterval(max(tri[, 3]), contour_levels) + 1
  for (k in k_lo:k_hi) {
    poly <- tri
    if (k > 1) poly <- clip_level(poly, contour_levels[k - 1], TRUE)
    if (!is.null(poly) && k <= length(contour_levels)) poly <- clip_level(poly, contour_levels[k], FALSE)
    if (!is.null(poly) && nrow(poly) >= 3) {
      band_list[[length(band_list) + 1]] <- cbind(poly, t, k)
    }
  }
  for (j in seq_len(k_hi - k_lo) + k_lo - 1) {
    above <- clip_level(tri, contour_levels[j], TRUE)
    ends <- above[abs(above[, 3] - contour_levels[j]) < 1e-9, , drop = FALSE]
    if (nrow(ends) > 1) curve_list[[length(curve_list) + 1]] <- c(ends[1, ], ends[nrow(ends), ], t)
  }
}
bands <- do.call(rbind, band_list)
curves <- do.call(rbind, curve_list)

# --- Draw items: every polygon, curve piece and dash is sorted far to near ------
# Painter's algorithm in one layer: whatever lies behind the relief is painted
# over by the nearer surface, so the hidden parts of the curves vanish.
band_id <- match(paste(bands[, 4], bands[, 5]), unique(paste(bands[, 4], bands[, 5])))
band_items <- data.frame(
  item = band_id, px = project_x(bands[, 1], bands[, 2], bands[, 3]),
  py = project_y(bands[, 1], bands[, 2], bands[, 3]),
  col = band_cols[bands[, 5]], depth = tri_depth[bands[, 4]], layer = 0
)

curve_x <- project_x(curves[, 1], curves[, 2], curves[, 3])
curve_y <- project_y(curves[, 1], curves[, 2], curves[, 3])
curve_xe <- project_x(curves[, 4], curves[, 5], curves[, 6])
curve_ye <- project_y(curves[, 4], curves[, 5], curves[, 6])
rb <- ribbon(curve_x, curve_y, curve_xe, curve_ye, 0.012 * u)
curve_items <- data.frame(
  item = max(band_items$item) + rep(seq_len(nrow(curves)), each = 4), px = rb$px, py = rb$py,
  col = INK, depth = rep(tri_depth[curves[, 7]], each = 4), layer = 1
)

# Dashed rings on the base plane, directly below the level curves
RING_COL <- grDevices::colorRampPalette(c(PAGE_BG, INK_SOFT))(11)[7]
ring_pieces <- lapply(grDevices::contourLines(x_vals, y_vals, z_mat, levels = contour_levels), function(ln) {
  arc <- c(0, cumsum(sqrt(diff(ln$x)^2 + diff(ln$y)^2)))
  grid <- seq(0, max(arc), by = 0.05 * u)
  gx <- approx(arc, ln$x, xout = grid)$y
  gy <- approx(arc, ln$y, xout = grid)$y
  from <- seq_len(length(grid) - 1)
  on <- ((grid[from] + 0.025 * u) %% (0.5 * u)) < 0.3 * u
  data.frame(x1 = gx[from], y1 = gy[from], x2 = gx[from + 1], y2 = gy[from + 1])[on, ]
})
rings <- do.call(rbind, ring_pieces)
rb <- ribbon(
  project_x(rings$x1, rings$y1, floor_z), project_y(rings$x1, rings$y1, floor_z),
  project_x(rings$x2, rings$y2, floor_z), project_y(rings$x2, rings$y2, floor_z), 0.01 * u
)
ring_items <- data.frame(
  item = max(curve_items$item) + rep(seq_len(nrow(rings)), each = 4), px = rb$px, py = rb$py,
  col = RING_COL, depth = rep(depth_of((rings$x1 + rings$x2) / 2, (rings$y1 + rings$y2) / 2), each = 4), layer = 1
)

# The E axis stands at the left corner of the base plane and can be hidden by relief
rb <- ribbon(
  project_x(x_min, y_max, floor_z), project_y(x_min, y_max, floor_z),
  project_x(x_min, y_max, z_top), project_y(x_min, y_max, z_top), 0.02 * u
)
e_axis_items <- data.frame(
  item = max(ring_items$item) + 1, px = rb$px, py = rb$py,
  col = INK_SOFT, depth = depth_of(x_min, y_max), layer = 1
)

items <- bind_rows(band_items, curve_items, ring_items, e_axis_items)
meta <- unique(items[, c("item", "depth", "layer")])
meta <- meta[order(-meta$depth, meta$layer, meta$item), ]
items$group <- match(items$item, meta$item)
items <- items[order(items$group), ]

# --- Axes: x and y along the two front edges, E at the left corner ---------------
front <- data.frame(
  x = c(x_min, x_min), y = c(y_min, y_min), xe = c(x_max, x_min), ye = c(y_min, y_max)
)
front$px <- project_x(front$x, front$y, floor_z)
front$py <- project_y(front$x, front$y, floor_z)
front$pxe <- project_x(front$xe, front$ye, floor_z)
front$pye <- project_y(front$xe, front$ye, floor_z)
back <- data.frame(x = c(x_min, x_max), y = c(y_max, y_min), xe = c(x_max, x_max), ye = c(y_max, y_max))
back$px <- project_x(back$x, back$y, floor_z)
back$py <- project_y(back$x, back$y, floor_z)
back$pxe <- project_x(back$xe, back$ye, floor_z)
back$pye <- project_y(back$xe, back$ye, floor_z)

# Ticks point away from the plane; each numeral sits right beside its tick
dir_x <- c(project_x(1, 0, 0), project_y(1, 0, 0)); dir_x <- dir_x / sqrt(sum(dir_x^2))
dir_y <- c(project_x(0, 1, 0), project_y(0, 1, 0)); dir_y <- dir_y / sqrt(sum(dir_y^2))
away_x <- c(dir_x[2], -dir_x[1])   # normal to the x axis, pointing down
away_y <- c(-dir_y[2], dir_y[1])   # normal to the y axis, pointing down
away_e <- c(-1, 0)
tick_len <- 0.2 * u
tick_gap <- 0.08 * u
tick_base <- rbind(
  data.frame(px = project_x(x_breaks, y_min, floor_z), py = project_y(x_breaks, y_min, floor_z),
             label = x_breaks, dx = away_x[1], dy = away_x[2], hj = 0, vj = 1),
  data.frame(px = project_x(x_min, y_breaks, floor_z), py = project_y(x_min, y_breaks, floor_z),
             label = y_breaks, dx = away_y[1], dy = away_y[2], hj = 1, vj = 1),
  data.frame(px = project_x(x_min, y_max, z_breaks), py = project_y(x_min, y_max, z_breaks),
             label = z_breaks, dx = away_e[1], dy = away_e[2], hj = 1, vj = 0.5)
)
ticks <- transform(
  tick_base,
  pxe = px + dx * tick_len, pye = py + dy * tick_len,
  tx = px + dx * (tick_len + tick_gap), ty = py + dy * (tick_len + tick_gap)
)

# Axis names stand beside the middle of their own axis, beyond the numerals
name_gap <- 1.05 * u
mid_x <- c(project_x((x_min + x_max) / 2, y_min, floor_z), project_y((x_min + x_max) / 2, y_min, floor_z))
mid_y <- c(project_x(x_min, (y_min + y_max) / 2, floor_z), project_y(x_min, (y_min + y_max) / 2, floor_z))
axis_names <- data.frame(
  label = c(X, Y, Z),
  px = c(mid_x[1] + dir_x[2] * name_gap, mid_y[1] - dir_y[2] * name_gap,
         project_x(x_min, y_max, floor_z) - name_gap),
  py = c(mid_x[2] - dir_x[1] * name_gap, mid_y[2] + dir_y[1] * name_gap,
         project_y(x_min, y_max, (floor_z + z_top) / 2)),
  angle = c(atan2(dir_x[2], dir_x[1]) * 180 / pi, atan2(dir_y[2], dir_y[1]) * 180 / pi - 180, 90)
)

# --- Plot ---------------------------------------------------------------------
p <- ggplot() +
  geom_segment(
    data = back, aes(x = px, y = py, xend = pxe, yend = pye),
    color = INK_SOFT, linewidth = 0.3, alpha = 0.35
  ) +
  geom_polygon(data = items, aes(px, py, group = group, fill = col), color = NA) +
  scale_fill_identity() +
  geom_segment(
    data = front, aes(x = px, y = py, xend = pxe, yend = pye),
    color = INK_SOFT, linewidth = 0.5, lineend = "round"
  ) +
  geom_segment(
    data = ticks, aes(x = px, y = py, xend = pxe, yend = pye),
    color = INK_SOFT, linewidth = 0.4
  ) +
  geom_text(data = ticks, aes(tx, ty, label = label, hjust = hj, vjust = vj), color = INK_SOFT, size = 3.3) +
  geom_text(
    data = axis_names, aes(px, py, label = label, angle = angle),
    color = INK, size = 4, fontface = "bold"
  ) +
  geom_point(data = data.frame(px = 0, py = 0, v = z_min), aes(px, py, colour = v), alpha = 0) +
  band_scale +
  labs(title = "contour-3d · r · ggplot2 · anyplot.ai") +
  scale_x_continuous(expand = expansion(mult = 0.04)) +
  coord_fixed(ratio = 1, clip = "off") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 14)),
    plot.margin       = margin(t = 20, r = 30, b = 10, l = 20),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10)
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

#' anyplot.ai
#' scatter-3d: 3D Scatter Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME            <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG          <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK              <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT         <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID             <- alpha(INK, 0.13)
# Imprint sequential ramp for marks (colored points on the page), stops per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
X_MM      <- "X (mm)"        # role: x
Y_MM      <- "Y (mm)"        # role: y
Z_MM      <- "Height (mm)"   # role: z
PORE_SIZE <- "Pore size (µm)" # role: color
LAYER     <- "Layer"         # role: extra

# Data: replace this block with your own table, for example df <- read.csv("pores.csv", check.names = FALSE)
# CT-scanned pores inside a printed metal part, in build coordinates (mm):
# two thin weak layers (72 larger pores each, at 9 and 21 mm) plus 41 small
# pores scattered anywhere. Pore size (micrometers) is the 4th variable.
set.seed(42)
n_layer  <- 72
n_small  <- 41
layer_z  <- c(9, 21)
layer_nm <- c("Weak layer A", "Weak layer B")

x_all <- runif(2 * n_layer + n_small, -14.5, 14.5)
y_all <- runif(2 * n_layer + n_small, -14.5, 14.5)
z_all <- c(
  rnorm(n_layer, layer_z[1], 0.25),
  rnorm(n_layer, layer_z[2], 0.25),
  runif(n_small, 0.8, 29.2)
)
size_all <- c(runif(2 * n_layer, 55, 125), runif(n_small, 15, 45))
size_all[c(1, 2 * n_layer + 1)] <- c(125, 15)

df <- tibble::tibble(
  !!X_MM      := round(x_all, 2),
  !!Y_MM      := round(y_all, 2),
  !!Z_MM      := round(z_all, 2),
  !!PORE_SIZE := round(size_all, 1),
  !!LAYER     := c(rep(layer_nm, each = n_layer), rep(NA_character_, n_small))
)

# Plot: reads only df and the constants above
# --- Orthographic projection: azimuth 35 deg, elevation 14 deg, z up ----------
# ggplot2 has no native 3D geom, so the three axes are folded into 2D screen
# space by a rotate-then-project transform and drawn with geoms.
az <- 35 * pi / 180
el <- 14 * pi / 180

project <- function(px, py, pz) {
  d <- -px * sin(az) + py * cos(az) # larger = farther from the viewer
  list(sx = px * cos(az) + py * sin(az), sy = d * sin(el) + pz * cos(el))
}

seg3 <- function(x1, y1, z1, x2, y2, z2) {
  a <- project(x1, y1, z1)
  b <- project(x2, y2, z2)
  tibble(x = a$sx, y = a$sy, xend = b$sx, yend = b$sy)
}

# Box limits on a 5 mm grid, one scale for all three axes
lo <- function(v) 5 * floor(min(v, na.rm = TRUE) / 5)
hi <- function(v) max(5 * ceiling(max(v, na.rm = TRUE) / 5), lo(v) + 5)
xlo <- lo(df[[X_MM]]); xhi <- hi(df[[X_MM]])
ylo <- lo(df[[Y_MM]]); yhi <- hi(df[[Y_MM]])
zlo <- lo(df[[Z_MM]]); zhi <- hi(df[[Z_MM]])
xt <- seq(xlo, xhi, by = 5)
yt <- seq(ylo, yhi, by = 5)
zt <- seq(zlo, zhi, by = 5)
x_far <- if (sin(az) > 0) xlo else xhi # the two walls behind the data
y_far <- if (cos(az) > 0) yhi else ylo

# Faint grid on floor and the two far walls, stronger frame edges on top
grid_df <- bind_rows(
  seg3(xt, ylo, zlo, xt, yhi, zlo), seg3(xlo, yt, zlo, xhi, yt, zlo),
  seg3(x_far, yt, zlo, x_far, yt, zhi), seg3(x_far, ylo, zt, x_far, yhi, zt),
  seg3(xt, y_far, zlo, xt, y_far, zhi), seg3(xlo, y_far, zt, xhi, y_far, zt)
)
frame_df <- bind_rows(
  seg3(xlo, ylo, zlo, xhi, ylo, zlo), seg3(xhi, ylo, zlo, xhi, yhi, zlo),
  seg3(xlo, yhi, zlo, xhi, yhi, zlo), seg3(xlo, ylo, zlo, xlo, yhi, zlo),
  seg3(x_far, ylo, zlo, x_far, ylo, zhi), seg3(x_far, yhi, zlo, x_far, yhi, zhi),
  seg3(xlo, y_far, zhi, xhi, y_far, zhi), seg3(x_far, ylo, zhi, x_far, yhi, zhi),
  seg3(xhi, y_far, zlo, xhi, y_far, zhi)
)

# --- Pores: opaque, one size, nearer ones drawn last; faint shadow on the floor
shown <- project(df[[X_MM]], df[[Y_MM]], df[[Z_MM]])
shade <- project(df[[X_MM]], df[[Y_MM]], rep(zlo, nrow(df)))
closeness <- (df[[X_MM]] * sin(az) - df[[Y_MM]] * cos(az)) * cos(el) + df[[Z_MM]] * sin(el)
points_df <- tibble(
  sx = shown$sx, sy = shown$sy, shx = shade$sx, shy = shade$sy,
  size_value = df[[PORE_SIZE]]
)[order(closeness), ]

# --- Rulers: ticks every 5 mm on one visible edge per axis ---------------------
# Directions on screen: X along the front-left floor edge, Y along the front-right
# floor edge, height up the left corner; labels sit outside, away from the box.
edge_dir <- function(a, b) {
  v <- c(b$sx - a$sx, b$sy - a$sy)
  v / sqrt(sum(v^2))
}
ux <- edge_dir(project(xlo, ylo, zlo), project(xhi, ylo, zlo))
uy <- edge_dir(project(xhi, ylo, zlo), project(xhi, yhi, zlo))
out_x <- c(ux[2], -ux[1])  # points down and left of the X edge
out_y <- c(uy[2], -uy[1])  # points down and right of the Y edge
out_z <- c(-1, 0)          # points left of the height edge

tick_x <- project(xt, rep(ylo, length(xt)), rep(zlo, length(xt)))
tick_y <- project(rep(xhi, length(yt)), yt, rep(zlo, length(yt)))
tick_z <- project(rep(xlo, length(zt)), rep(ylo, length(zt)), zt)
tick_len <- 0.8
ticks_df <- bind_rows(
  tibble(x = tick_x$sx, y = tick_x$sy, label = xt, ox = out_x[1], oy = out_x[2], axis = "x"),
  tibble(x = tick_y$sx, y = tick_y$sy, label = yt, ox = out_y[1], oy = out_y[2], axis = "y"),
  tibble(x = tick_z$sx, y = tick_z$sy, label = zt, ox = out_z[1], oy = out_z[2], axis = "z")
) %>%
  mutate(
    xend = x + ox * tick_len, yend = y + oy * tick_len,
    lx = x + ox * (tick_len + 1.0), ly = y + oy * (tick_len + 1.0),
    hj = c(x = 1, y = 0, z = 1)[axis], vj = c(x = 1, y = 1, z = 0.5)[axis]
  )

mid_x <- project((xlo + xhi) / 2, ylo, zlo)
mid_y <- project(xhi, (ylo + yhi) / 2, zlo)
mid_z <- project(xlo, ylo, (zlo + zhi) / 2)
titles_df <- tibble(
  label = c(X_MM, Y_MM, Z_MM),
  x = c(mid_x$sx + out_x[1] * 6.3, mid_y$sx + out_y[1] * 6.3, mid_z$sx - 6.4),
  y = c(mid_x$sy + out_x[2] * 6.3, mid_y$sy + out_y[2] * 6.3, mid_z$sy),
  angle = c(0, 0, 90)
)

# --- Layer names to the right of the box, at each layer's own height -----------
layer_df <- df %>%
  filter(!is.na(.data[[LAYER]])) %>%
  group_by(name = .data[[LAYER]]) %>%
  summarise(z = median(.data[[Z_MM]], na.rm = TRUE), .groups = "drop") %>%
  mutate(
    edge_x = project(xhi, y_far, z)$sx, edge_y = project(xhi, y_far, z)$sy,
    xend = edge_x + 2.2
  )

# --- Colour scale limits and ends of the key -------------------------------------
lim <- range(df[[PORE_SIZE]], na.rm = TRUE)
if (diff(lim) == 0) lim <- lim + c(-1, 1)
key_breaks <- seq(lim[1], lim[2], length.out = 3)

# Drawing area from the geometry, so the picture fills the canvas
all_x <- c(frame_df$x, frame_df$xend, titles_df$x, layer_df$xend)
all_y <- c(frame_df$y, frame_df$yend, titles_df$y)
x_range <- c(min(all_x) - 1.5, max(all_x) + 11)
y_range <- c(min(all_y) - 2.5, max(all_y) + 1.5)

# --- Plot ---------------------------------------------------------------------
p <- ggplot() +
  geom_segment(data = grid_df, aes(x = x, y = y, xend = xend, yend = yend),
               color = GRID, linewidth = 0.25) +
  geom_segment(data = frame_df, aes(x = x, y = y, xend = xend, yend = yend),
               color = INK_SOFT, linewidth = 0.4, alpha = 0.7) +
  geom_point(data = points_df, aes(x = shx, y = shy),
             color = INK, alpha = 0.08, size = 3.4, shape = 16) +
  geom_point(data = points_df, aes(x = sx, y = sy, fill = size_value),
             color = PAGE_BG, size = 3.4, stroke = 0.25, shape = 21) +
  geom_segment(data = ticks_df, aes(x = x, y = y, xend = xend, yend = yend),
               color = INK_SOFT, linewidth = 0.3) +
  geom_text(data = ticks_df, aes(x = lx, y = ly, label = label, hjust = hj, vjust = vj),
            color = INK_SOFT, size = 3.1) +
  geom_text(data = titles_df, aes(x = x, y = y, label = label, angle = angle),
            color = INK, size = 4.0, fontface = "bold") +
  geom_segment(data = layer_df, aes(x = edge_x + 0.5, y = edge_y, xend = xend, yend = edge_y),
               color = INK_SOFT, linewidth = 0.3) +
  geom_text(data = layer_df, aes(x = xend + 0.6, y = edge_y, label = name),
            color = INK, size = 3.8, hjust = 0, fontface = "italic") +
  scale_fill_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
                       limits = lim, breaks = key_breaks,
                       labels = function(b) format(round(b), trim = TRUE),
                       name = PORE_SIZE,
                       guide = guide_colourbar(title.position = "top", title.hjust = 0.5,
                                              theme = theme(legend.key.width = unit(3.4, "in"),
                                                            legend.key.height = unit(0.16, "in")))) +
  coord_fixed(ratio = 1, xlim = x_range, ylim = y_range, expand = FALSE, clip = "off") +
  labs(title = "Pores in a Printed Metal Part · scatter-3d · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 10.5, hjust = 0.5,
                                      margin = margin(b = 8)),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8.5),
    legend.position   = "bottom",
    legend.key.width  = unit(3.4, "in"),
    legend.key.height = unit(0.16, "in"),
    plot.margin       = margin(14, 14, 14, 14)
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

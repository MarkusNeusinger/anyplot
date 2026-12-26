#' anyplot.ai
#' line-3d-trajectory: 3D Line Plot for Trajectory Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette, marks ramp (single-polarity), stops per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Camera: orthographic projection, elevation 22 and azimuth -55 degrees
ELEV <- 22 * pi / 180
AZIM <- -55 * pi / 180

# Columns: set these to your table's column names
EAST   <- "East (m)"        # role: x
NORTH  <- "North (m)"       # role: y
HEIGHT <- "Height (m)"      # role: z
SPEED  <- "Speed (m/s)"     # role: color

# Data: replace this block with your own table, for example df <- read.csv("parcel.csv", check.names = FALSE)
n_points <- 1200
turns    <- 5
h        <- seq(0, 30, length.out = n_points)
ease     <- function(t) (1 - cos(pi * t)) / 2  # smooth step between two radii
radius   <- ifelse(h <= 10, 24 + (6 - 24) * ease(h / 10), 6 + (12 - 6) * ease((h - 10) / 20))
phase    <- 2 * pi * turns * h / max(h)        # counter-clockwise seen from above
df <- tibble::tibble(
  !!EAST   := radius * cos(phase),
  !!NORTH  := radius * sin(phase),
  !!HEIGHT := h,
  !!SPEED  := 1 + 60 / radius
)

# Plot: reads only df and the constants above
view_dir   <- c(cos(ELEV) * cos(AZIM), cos(ELEV) * sin(AZIM), sin(ELEV))
right_axis <- -c(view_dir[2], -view_dir[1], 0)  # sign flipped: east-to-north runs counter-clockwise
right_axis <- right_axis / sqrt(sum(right_axis^2))
up_axis    <- c(  # view x right keeps height pointing up
  view_dir[2] * right_axis[3] - view_dir[3] * right_axis[2],
  view_dir[3] * right_axis[1] - view_dir[1] * right_axis[3],
  view_dir[1] * right_axis[2] - view_dir[2] * right_axis[1]
)
project_x <- function(x, y, z) x * right_axis[1] + y * right_axis[2] + z * right_axis[3]
project_y <- function(x, y, z) x * up_axis[1] + y * up_axis[2] + z * up_axis[3]
project   <- function(x, y, z) data.frame(px = project_x(x, y, z), py = project_y(x, y, z))

ok <- complete.cases(df[, c(EAST, NORTH, HEIGHT, SPEED)])
traj_df <- cbind(
  project(df[[EAST]][ok], df[[NORTH]][ok], df[[HEIGHT]][ok]),
  v = df[[SPEED]][ok]
)

# Box around the path: floor and the two walls behind it
pad <- function(r, f = 0.06) c(r[1] - diff(r) * f, r[2] + diff(r) * f)
xr  <- pad(range(df[[EAST]], na.rm = TRUE))
yr  <- pad(range(df[[NORTH]], na.rm = TRUE))
zr  <- c(min(df[[HEIGHT]], na.rm = TRUE), max(df[[HEIGHT]], na.rm = TRUE) * 1.06)
in_range <- function(b, r) b[b >= r[1] & b <= r[2]]
x_breaks <- in_range(pretty(xr, n = 4), xr)
y_breaks <- in_range(pretty(yr, n = 4), yr)
z_breaks <- in_range(pretty(zr, n = 4), zr)

# Camera sits at +x, -y: the walls stand at x = min and y = max, the axes run on the near edges
quad <- function(id, x, y, z) cbind(data.frame(id = id), project(x, y, z))
panels <- rbind(
  quad("floor", xr[c(1, 2, 2, 1)], yr[c(1, 1, 2, 2)], rep(zr[1], 4)),
  quad("wall_x", rep(xr[1], 4), yr[c(1, 2, 2, 1)], zr[c(1, 1, 2, 2)]),
  quad("wall_y", xr[c(1, 2, 2, 1)], rep(yr[2], 4), zr[c(1, 1, 2, 2)])
)
seg <- function(x, y, z, xe, ye, ze) {
  a <- project(x, y, z)
  b <- project(xe, ye, ze)
  data.frame(px = a$px, py = a$py, pxend = b$px, pyend = b$py)
}
grid_lines <- rbind(
  seg(x_breaks, yr[1], zr[1], x_breaks, yr[2], zr[1]),
  seg(xr[1], y_breaks, zr[1], xr[2], y_breaks, zr[1]),
  seg(xr[1], y_breaks, zr[1], xr[1], y_breaks, zr[2]),
  seg(xr[1], yr[2], z_breaks, xr[2], yr[2], z_breaks),
  seg(x_breaks, yr[2], zr[1], x_breaks, yr[2], zr[2]),
  seg(xr[1], yr[2], z_breaks, xr[1], yr[1], z_breaks)
)
axis_lines <- rbind(
  seg(xr[1], yr[1], zr[1], xr[2], yr[1], zr[1]),   # East
  seg(xr[2], yr[1], zr[1], xr[2], yr[2], zr[1]),   # North
  seg(xr[1], yr[1], zr[1], xr[1], yr[1], zr[2])    # Height
)

# Tick numbers and titles sit outside the box, pushed away from its centre on the screen
centre <- project(mean(xr), mean(yr), mean(zr))
span   <- diff(range(c(panels$px, panels$py)))
outward <- function(p, dist) {
  d <- cbind(p$px - centre$px, p$py - centre$py)
  d <- d / sqrt(rowSums(d^2))
  data.frame(px = p$px + d[, 1] * dist * span, py = p$py + d[, 2] * dist * span)
}
shift_left <- function(p, dist) data.frame(px = p$px - dist * span, py = p$py)
tick_labels <- rbind(
  cbind(outward(project(x_breaks, yr[1], zr[1]), 0.03), label = x_breaks),
  cbind(outward(project(xr[2], y_breaks, zr[1]), 0.03), label = y_breaks),
  cbind(shift_left(project(xr[1], yr[1], z_breaks), 0.032), label = z_breaks)
)
edge_angle <- function(a, b) {
  p <- project(c(a[1], b[1]), c(a[2], b[2]), c(a[3], b[3]))
  atan2(diff(p$py), diff(p$px)) * 180 / pi
}
axis_titles <- rbind(
  cbind(outward(project(mean(xr), yr[1], zr[1]), 0.095),
        label = EAST, angle = edge_angle(c(xr[1], yr[1], zr[1]), c(xr[2], yr[1], zr[1]))),
  cbind(outward(project(xr[2], mean(yr), zr[1]), 0.095),
        label = NORTH, angle = edge_angle(c(xr[2], yr[1], zr[1]), c(xr[2], yr[2], zr[1]))),
  cbind(shift_left(project(xr[1], yr[1], mean(zr)), 0.085), label = HEIGHT, angle = 90)
)

p <- ggplot() +
  geom_polygon(data = panels, aes(px, py, group = id), fill = INK, alpha = 0.05, color = NA) +
  geom_segment(data = grid_lines, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, alpha = 0.22, linewidth = 0.25) +
  geom_segment(data = axis_lines, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, linewidth = 0.5) +
  geom_text(data = tick_labels, aes(px, py, label = label), color = INK_SOFT, size = 3.6) +
  geom_text(data = axis_titles, aes(px, py, label = label, angle = angle),
            color = INK, size = 4.6, fontface = "bold") +
  geom_path(data = traj_df, aes(px, py, color = v), linewidth = 0.6, lineend = "round") +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours, values = SEQ_MARKS$values, name = SPEED,
    breaks = \(lim) in_range(pretty(lim, n = 4), lim)
  ) +
  labs(title = "Air Parcel in a Dust Devil · line-3d-trajectory · r · ggplot2 · anyplot.ai") +
  coord_fixed(ratio = 1, clip = "off") +
  theme_void(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    plot.title          = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 6)),
    plot.title.position = "plot",
    legend.position     = "right",
    legend.title        = element_text(color = INK, size = 10),
    legend.text         = element_text(color = INK_SOFT, size = 9),
    legend.key.height   = unit(0.6, "in"),
    legend.key          = element_rect(fill = PAGE_BG, color = NA),
    plot.margin         = margin(t = 12, r = 12, b = 4, l = 12)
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

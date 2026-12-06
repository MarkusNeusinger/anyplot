#' anyplot.ai
#' line-3d-trajectory: 3D Line Plot for Trajectory Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
X_COL <- "x"        # role: x
Y_COL <- "y"        # role: y
Z_COL <- "z"        # role: z
T_COL <- "Time (s)" # role: color

# Data: replace this block with your own table, for example df <- read.csv("trajectory.csv", check.names = FALSE)
set.seed(42)
lorenz_rhs <- function(s, sigma = 10, rho = 28, beta = 8 / 3) {
  c(sigma * (s[2] - s[1]), s[1] * (rho - s[3]) - s[2], s[1] * s[2] - beta * s[3])
}
rk4_step <- function(s, dt) {
  k1 <- lorenz_rhs(s)
  k2 <- lorenz_rhs(s + dt / 2 * k1)
  k3 <- lorenz_rhs(s + dt / 2 * k2)
  k4 <- lorenz_rhs(s + dt * k3)
  s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
}
dt      <- 0.008
n_steps <- 2000
state   <- c(0.1, 0, 0)
for (i in seq_len(1000)) state <- rk4_step(state, dt)  # discard the transient
traj <- matrix(NA_real_, nrow = n_steps, ncol = 3)
for (i in seq_len(n_steps)) {
  state <- rk4_step(state, dt)
  traj[i, ] <- state
}
df <- tibble::tibble(
  !!X_COL := traj[, 1],
  !!Y_COL := traj[, 2],
  !!Z_COL := traj[, 3],
  !!T_COL := (seq_len(n_steps) - 1) * dt
)

# Plot: reads only df and the constants above
view_dir   <- c(cos(ELEV) * cos(AZIM), cos(ELEV) * sin(AZIM), sin(ELEV))
right_axis <- c(view_dir[2], -view_dir[1], 0)
right_axis <- right_axis / sqrt(sum(right_axis^2))
up_axis    <- c(
  right_axis[2] * view_dir[3] - right_axis[3] * view_dir[2],
  right_axis[3] * view_dir[1] - right_axis[1] * view_dir[3],
  right_axis[1] * view_dir[2] - right_axis[2] * view_dir[1]
)
project_x <- function(x, y, z) x * right_axis[1] + y * right_axis[2] + z * right_axis[3]
project_y <- function(x, y, z) x * up_axis[1] + y * up_axis[2] + z * up_axis[3]

px <- project_x(df[[X_COL]], df[[Y_COL]], df[[Z_COL]])
py <- project_y(df[[X_COL]], df[[Y_COL]], df[[Z_COL]])
depth <- df[[X_COL]] * view_dir[1] + df[[Y_COL]] * view_dir[2] + df[[Z_COL]] * view_dir[3]
traj_df <- data.frame(
  px = px, py = py, t = df[[T_COL]],
  depth_norm = (depth - min(depth)) / diff(range(depth))
)

xr <- range(df[[X_COL]])
yr <- range(df[[Y_COL]])
zr <- range(df[[Z_COL]])
x_pad <- diff(xr) * 0.06
y_pad <- diff(yr) * 0.06
z_pad <- diff(zr) * 0.06
corner <- c(xr[1] - x_pad, yr[1] - y_pad, zr[1] - z_pad)

# Three axis edges meeting at the near-bottom corner
axis_lines <- data.frame(
  x    = rep(corner[1], 3), y = rep(corner[2], 3), z = rep(corner[3], 3),
  xend = c(xr[2] + x_pad, corner[1], corner[1]),
  yend = c(corner[2], yr[2] + y_pad, corner[2]),
  zend = c(corner[3], corner[3], zr[2] + z_pad)
)
axis_lines$px    <- project_x(axis_lines$x, axis_lines$y, axis_lines$z)
axis_lines$py    <- project_y(axis_lines$x, axis_lines$y, axis_lines$z)
axis_lines$pxend <- project_x(axis_lines$xend, axis_lines$yend, axis_lines$zend)
axis_lines$pyend <- project_y(axis_lines$xend, axis_lines$yend, axis_lines$zend)

in_range <- function(b, r) b[b >= r[1] & b <= r[2]]
x_breaks <- in_range(pretty(xr, n = 4), xr)
y_breaks <- in_range(pretty(yr, n = 4), yr)
z_breaks <- in_range(pretty(zr, n = 4), zr)

tick_labels <- rbind(
  data.frame(
    px = project_x(x_breaks, corner[2] - y_pad * 1.4, corner[3]),
    py = project_y(x_breaks, corner[2] - y_pad * 1.4, corner[3]), label = x_breaks
  ),
  data.frame(
    px = project_x(corner[1] - x_pad * 1.4, y_breaks, corner[3] - z_pad * 1.6),
    py = project_y(corner[1] - x_pad * 1.4, y_breaks, corner[3] - z_pad * 1.6), label = y_breaks
  ),
  data.frame(
    px = project_x(corner[1], corner[2], z_breaks) - diff(xr) * 0.05,
    py = project_y(corner[1], corner[2], z_breaks), label = z_breaks
  )
)

axis_titles <- data.frame(
  x = c(xr[2] + x_pad * 3, corner[1] - x_pad, corner[1]),
  y = c(corner[2], yr[2] + y_pad * 3, corner[2]),
  z = c(corner[3], corner[3], zr[2] + z_pad * 3),
  label = c("X", "Y", "Z")
)
axis_titles$px <- project_x(axis_titles$x, axis_titles$y, axis_titles$z)
axis_titles$py <- project_y(axis_titles$x, axis_titles$y, axis_titles$z)

p <- ggplot() +
  geom_segment(data = axis_lines, aes(x = px, y = py, xend = pxend, yend = pyend),
               color = INK_SOFT, linewidth = 0.6) +
  geom_text(data = tick_labels, aes(px, py, label = label), color = INK_SOFT, size = 3.6) +
  geom_path(data = traj_df, aes(px, py, color = t, alpha = depth_norm),
            linewidth = 0.7, lineend = "butt") +
  geom_text(data = axis_titles, aes(px, py, label = label),
            color = INK, size = 4.8, fontface = "bold") +
  scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values, name = T_COL) +
  scale_alpha_continuous(range = c(0.45, 1), guide = "none") +
  labs(title = "Lorenz Attractor · line-3d-trajectory · r · ggplot2 · anyplot.ai") +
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

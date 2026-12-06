#' anyplot.ai
#' bar-3d-categorical: 3D Bar Chart for Categorical Comparison
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-04

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — 8 hues, theme-independent
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Viewing angle: the spec's default elevation ~30 deg, azimuth ~45 deg
AZIMUTH   <- 45 * pi / 180
ELEVATION <- 30 * pi / 180

# Rotate the base plane by the azimuth, tilt it by the elevation, drop the depth
project_iso <- function(gx, gy, gz) {
  rx <- gx * cos(AZIMUTH) - gy * sin(AZIMUTH)
  ry <- gx * sin(AZIMUTH) + gy * cos(AZIMUTH)
  list(x = rx, y = ry * sin(ELEVATION) + gz * cos(ELEVATION))
}

# Lighten (amount > 0) or darken (amount < 0) a hex colour for the bar faces
shade <- function(hex, amount) {
  channel <- col2rgb(hex) / 255
  channel <- if (amount >= 0) channel + (1 - channel) * amount else channel * (1 + amount)
  rgb(channel[1], channel[2], channel[3])
}

# Columns: set these to your table's column names
FERTILIZER <- "Fertilizer"                  # role: x_category
SOIL       <- "Soil type"                   # role: y_category
YIELD      <- "Crop yield (tons/hectare)"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("trial.csv", check.names = FALSE)
# Factorial field trial, 4 fertilizers x 5 soil types = 20 bars. Categories run from
# the lowest to the highest expected yield, so the tall bars stand at the back and
# never hide a shorter one.
set.seed(42)
fertilizer_effect <- c(Organic = 4.2, Phosphate = 5.5, Nitrogen = 6.8, Compound = 7.4)
soil_effect <- c(Sandy = -0.8, Clay = -0.3, Peat = 0.1, Silt = 0.2, Loam = 0.6)
df <- tidyr::expand_grid(
  !!FERTILIZER := names(fertilizer_effect),
  !!SOIL := names(soil_effect)
) |>
  mutate(!!YIELD := fertilizer_effect[.data[[FERTILIZER]]] + soil_effect[.data[[SOIL]]] +
    rnorm(n(), mean = 0, sd = 0.25))

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(FERTILIZER, SOIL)), \(v) factor(v, levels = unique(v))))
fertilizers <- levels(df[[FERTILIZER]])
soils <- levels(df[[SOIL]])
n_fert <- length(fertilizers)
n_soil <- length(soils)
fert_colors <- setNames(IMPRINT_PALETTE[seq_len(n_fert)], fertilizers)

# Bar footprint with a gap on every side, height scaled to a fixed drawing height
BAR_W <- 0.62
MARGIN <- (1 - BAR_W) / 2
y_top <- ceiling(max(df[[YIELD]], na.rm = TRUE))
HEIGHT_SCALE <- 3.4 / y_top

# Painter's algorithm: far bars (large grid index) are drawn first
df <- df |>
  mutate(i = as.integer(.data[[FERTILIZER]]) - 1L, j = as.integer(.data[[SOIL]]) - 1L) |>
  arrange(desc(i + j))

faces <- vector("list", nrow(df) * 12)
labels_rows <- vector("list", nrow(df))
slot <- 0
for (row in seq_len(nrow(df))) {
  bar <- df[row, ]
  x0 <- bar$i + MARGIN
  x1 <- x0 + BAR_W
  y0 <- bar$j + MARGIN
  y1 <- y0 + BAR_W
  h <- bar[[YIELD]] * HEIGHT_SCALE
  base_hex <- fert_colors[[as.character(bar[[FERTILIZER]])]]

  face_specs <- list(
    list(corners = list(c(x0, y0, h), c(x1, y0, h), c(x1, y1, h), c(x0, y1, h)), fill_hex = shade(base_hex, 0.35)),
    list(corners = list(c(x0, y0, 0), c(x0, y1, 0), c(x0, y1, h), c(x0, y0, h)), fill_hex = shade(base_hex, -0.10)),
    list(corners = list(c(x0, y0, 0), c(x1, y0, 0), c(x1, y0, h), c(x0, y0, h)), fill_hex = shade(base_hex, -0.35))
  )
  for (f in seq_along(face_specs)) {
    for (order in seq_along(face_specs[[f]]$corners)) {
      corner <- face_specs[[f]]$corners[[order]]
      screen <- project_iso(corner[1], corner[2], corner[3])
      slot <- slot + 1
      faces[[slot]] <- data.frame(
        poly_id = row * 3 + f, order = order,
        px = screen$x, py = screen$y, fill_hex = face_specs[[f]]$fill_hex
      )
    }
  }

  top_center <- project_iso(x0 + BAR_W / 2, y0 + BAR_W / 2, h)
  labels_rows[[row]] <- data.frame(px = top_center$x, py = top_center$y + 0.2, label = sprintf("%.1f", bar[[YIELD]]))
}
faces_df <- bind_rows(faces)
labels_df <- bind_rows(labels_rows)

# Base-plane grid lines relate each bar to its categorical position
grid_lines <- c(
  lapply(0:n_fert, function(i) rbind(unlist(project_iso(i, 0, 0)), unlist(project_iso(i, n_soil, 0)))),
  lapply(0:n_soil, function(j) rbind(unlist(project_iso(0, j, 0)), unlist(project_iso(n_fert, j, 0))))
)
grid_df <- bind_rows(lapply(seq_along(grid_lines), function(k) {
  data.frame(line_id = k, px = grid_lines[[k]][, 1], py = grid_lines[[k]][, 2])
}))

# Vertical value axis at the left corner of the base plane, starting at zero
AXIS_X <- -0.35
AXIS_Y <- n_soil + 0.35
tick_values <- pretty(c(0, y_top), n = 4)
tick_values <- tick_values[tick_values <= y_top]
axis_base <- project_iso(AXIS_X, AXIS_Y, 0)
axis_top <- project_iso(AXIS_X, AXIS_Y, y_top * HEIGHT_SCALE)
tick_pos <- project_iso(AXIS_X, AXIS_Y, tick_values * HEIGHT_SCALE)
axis_df <- data.frame(px = c(axis_base$x, axis_top$x), py = c(axis_base$y, axis_top$y))
ticks_df <- data.frame(
  x0 = tick_pos$x, x1 = tick_pos$x + 0.12, y0 = tick_pos$y, y1 = tick_pos$y,
  px = tick_pos$x - 0.1, label = as.character(tick_values)
)
value_axis_title <- project_iso(AXIS_X, AXIS_Y, y_top * HEIGHT_SCALE)

# Category tick labels along the two front edges
fert_ticks <- bind_rows(lapply(seq_len(n_fert), function(i) {
  p <- project_iso(i - 0.5, -0.5, 0)
  data.frame(px = p$x, py = p$y, label = fertilizers[i])
}))
soil_ticks <- bind_rows(lapply(seq_len(n_soil), function(j) {
  p <- project_iso(-0.4, j - 0.5, 0)
  data.frame(px = p$x, py = p$y, label = soils[j])
}))
fert_axis_label <- project_iso(n_fert / 2, -1.15, 0)
soil_axis_label <- project_iso(-1.15, n_soil / 2, 0)

# Theme-adaptive chrome: bespoke isometric canvas without cartesian axes
anyplot_theme <- theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.margin     = margin(t = 6, r = 12, b = 6, l = 8),
    legend.text       = element_text(color = INK_SOFT, size = 9, margin = margin(r = 6)),
    legend.title      = element_text(color = INK, size = 10),
    plot.title        = element_text(color = INK, size = 12, face = "bold", hjust = 0.5),
    plot.caption      = element_text(color = INK_SOFT, size = 8, hjust = 0.5),
    legend.position   = "right",
    legend.justification = "top",
    legend.box.margin = margin(t = 60, l = -20)
  )

p <- ggplot() +
  geom_path(data = grid_df, aes(x = px, y = py, group = line_id), color = INK_SOFT, alpha = 0.25, linewidth = 0.4) +
  geom_polygon(
    data = faces_df, aes(x = px, y = py, group = poly_id, fill = fill_hex),
    color = PAGE_BG, linewidth = 0.3, show.legend = FALSE
  ) +
  geom_path(data = axis_df, aes(x = px, y = py), color = INK_SOFT, linewidth = 0.4) +
  geom_segment(data = ticks_df, aes(x = x0, xend = x1, y = y0, yend = y1), color = INK_SOFT, linewidth = 0.4) +
  geom_text(data = ticks_df, aes(x = px, y = y0, label = label), color = INK_SOFT, size = 3.2, hjust = 1) +
  annotate("text", x = value_axis_title$x - 0.15, y = value_axis_title$y + 0.4, label = YIELD,
           color = INK, size = 3.2, fontface = "italic", hjust = 0) +
  geom_point(
    data = data.frame(group = factor(fertilizers, levels = fertilizers)),
    aes(x = 0, y = 0, color = group), alpha = 0
  ) +
  geom_text(data = labels_df, aes(x = px, y = py, label = label), color = INK, size = 3.0, fontface = "bold") +
  geom_text(data = fert_ticks, aes(x = px, y = py, label = label), color = INK_SOFT, size = 2.5, angle = 26.6) +
  geom_text(data = soil_ticks, aes(x = px, y = py, label = label), color = INK_SOFT, size = 3.0, angle = -26.6) +
  annotate("text", x = fert_axis_label$x, y = fert_axis_label$y, label = FERTILIZER, color = INK, size = 3.6, angle = 30, fontface = "italic") +
  annotate("text", x = soil_axis_label$x, y = soil_axis_label$y, label = SOIL, color = INK, size = 3.6, angle = -30, fontface = "italic") +
  scale_fill_identity() +
  scale_color_manual(values = fert_colors, name = FERTILIZER, guide = guide_legend(override.aes = list(alpha = 1, size = 5, shape = 15))) +
  scale_x_continuous(expand = expansion(add = 0.6)) +
  coord_fixed(ratio = 1) +
  labs(
    title = "bar-3d-categorical · r · ggplot2 · anyplot.ai",
    caption = paste0("Bar height = ", YIELD)
  ) +
  anyplot_theme

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' radar-basic: Basic Radar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06
library(ggplot2)
library(dplyr)
library(ragg)

# coord_polar() curves straight edges into arcs; radar polygons need straight
# lines between vertices, so force linear interpolation via a custom coord.
# clip = "off" keeps the outer category labels from being shaved at the panel edge.
coord_radar <- function(theta = "x", start = 0, direction = 1) {
  theta <- match.arg(theta, c("x", "y"))
  r <- if (theta == "x") "y" else "x"
  ggproto("CoordRadar", CoordPolar,
    theta = theta, r = r, start = start,
    direction = sign(direction),
    is_linear = function(coord) TRUE,
    clip = "off"
  )
}

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- scales::alpha(INK, 0.15)

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Columns: set these to your table's column names --------------------
COMPETENCY <- "Competency"  # role: category
EMPLOYEE   <- "Employee"    # role: series
SCORE      <- c("Score")      # role: value

# Data: replace this block with your own long-format table
set.seed(42)
competencies <- c("Communication", "Technical Skills", "Teamwork",
                  "Leadership", "Problem Solving", "Adaptability")
df <- tibble::tibble(
  !!COMPETENCY := rep(competencies, times = 2),
  !!EMPLOYEE   := rep(c("Alice Chen", "Marcus Webb"), each = length(competencies)),
  !!SCORE      := c(85, 70, 90, 60, 80, 75,
                    60, 88, 68, 92, 74, 82)
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(COMPETENCY, EMPLOYEE)), \(v) factor(v, levels = unique(v))))
n_axes <- nlevels(df[[COMPETENCY]])
score_max <- max(df[[SCORE]], na.rm = TRUE)
ring_step <- 20
ring_max <- ceiling(score_max / ring_step) * ring_step
label_radius <- ring_max * 1.18

# Duplicate each series' first point at position n_axes + 1 to close the polygon
radar_df <- df |>
  mutate(axis_pos = as.integer(.data[[COMPETENCY]]))
radar_df <- bind_rows(radar_df, radar_df |> group_by(.data[[EMPLOYEE]]) |>
                        slice_min(axis_pos, n = 1) |> ungroup() |>
                        mutate(axis_pos = n_axes + 1L))

# Spokes stop at the outer ring and labels sit beyond it, so no gridline crosses a label
label_df <- tibble::tibble(axis_pos = seq_len(n_axes), label = levels(df[[COMPETENCY]]),
                           radius = label_radius)
spoke_df <- tibble::tibble(axis_pos = rep(seq_len(n_axes), each = 2),
                           radius = rep(c(0, ring_max), times = n_axes))

ring_levels <- seq(ring_step, ring_max, ring_step)
ring_df <- tibble::tibble(axis_pos = rep(seq_len(n_axes + 1), times = length(ring_levels)),
                          radius = rep(ring_levels, each = n_axes + 1))

p <- ggplot(radar_df, aes(x = axis_pos, y = .data[[SCORE]], group = .data[[EMPLOYEE]])) +
  geom_path(data = ring_df, aes(x = axis_pos, y = radius, group = radius),
            inherit.aes = FALSE, color = GRID_COLOR, linewidth = 0.4) +
  geom_path(data = spoke_df, aes(x = axis_pos, y = radius, group = axis_pos),
            inherit.aes = FALSE, color = GRID_COLOR, linewidth = 0.4) +
  geom_polygon(aes(fill = .data[[EMPLOYEE]]), color = NA, alpha = 0.25) +
  geom_line(aes(color = .data[[EMPLOYEE]]), linewidth = 1.1) +
  geom_point(aes(color = .data[[EMPLOYEE]]), size = 2.8) +
  geom_text(data = label_df, aes(x = axis_pos, y = radius, label = label),
            inherit.aes = FALSE, color = INK, size = 4.2,
            hjust = 0.5, vjust = 0.5) +
  coord_radar(theta = "x", start = 0) +
  scale_x_continuous(limits = c(1, n_axes + 1), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, label_radius * 1.01), breaks = seq(0, ring_max, ring_step),
                     expand = c(0, 0)) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  labs(title = "radar-basic · r · ggplot2 · anyplot.ai",
       y = "Score (0-100 scale)", fill = NULL, color = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title.x      = element_blank(),
    axis.title.y      = element_text(color = INK, size = 10),
    axis.text.x       = element_blank(),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    plot.margin       = margin(10, 20, 10, 10),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_blank()
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' radar-basic: Basic Radar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26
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
ATTRIBUTE <- "Attribute"  # role: category
PLACE     <- "Place"      # role: series
SCORE     <- c("Score")   # role: value

# Data: replace this block with your own long-format table
# Invented soundscape survey: mean agreement per perceived-sound attribute,
# from 1 (low) to 5 (high), listed clockwise from the top.
attributes <- c("Pleasant", "Vibrant", "Eventful", "Chaotic",
                "Annoying", "Monotonous", "Uneventful", "Calm")
df <- tibble::tibble(
  !!ATTRIBUTE := rep(attributes, times = 2),
  !!PLACE     := rep(c("Park", "Station square"), each = length(attributes)),
  !!SCORE     := c(4.4, 3.1, 2.2, 1.3, 1.4, 1.9, 3.6, 4.5,
                   1.9, 3.3, 4.5, 4.1, 3.7, 2.4, 1.4, 1.3)
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(ATTRIBUTE, PLACE)), \(v) factor(v, levels = unique(v))))
n_axes <- nlevels(df[[ATTRIBUTE]])

# Rings come from the data's own range: the centre is the lowest ring value
ring_levels_all <- pretty(range(df[[SCORE]], na.rm = TRUE), n = 4)
ring_min <- min(ring_levels_all)
ring_max <- max(ring_levels_all)
ring_levels <- ring_levels_all[ring_levels_all > ring_min]
ring_span <- ring_max - ring_min
label_radius <- ring_max + ring_span * 0.17

# Duplicate each series' first point at position n_axes + 1 to close the polygon
radar_df <- df |>
  mutate(axis_pos = as.integer(.data[[ATTRIBUTE]]))
radar_df <- bind_rows(radar_df, radar_df |> group_by(.data[[PLACE]]) |>
                        slice_min(axis_pos, n = 1) |> ungroup() |>
                        mutate(axis_pos = n_axes + 1L))

# Spokes stop at the outer ring and names sit beyond it, so no gridline crosses a name
label_df <- tibble::tibble(axis_pos = seq_len(n_axes), label = levels(df[[ATTRIBUTE]]),
                           radius = label_radius)
spoke_df <- tibble::tibble(axis_pos = rep(seq_len(n_axes), each = 2),
                           radius = rep(c(ring_min, ring_max), times = n_axes))

ring_df <- tibble::tibble(axis_pos = rep(seq_len(n_axes + 1), times = length(ring_levels)),
                          radius = rep(ring_levels, each = n_axes + 1))

# Ring values sit beside their ring, halfway between the spokes of Chaotic and Annoying;
# there the straight ring edge lies at cos(pi / n_axes) of the corner radius
value_df <- tibble::tibble(axis_pos = 4.5,
                           radius = ring_min + (ring_levels - ring_min) * cos(pi / n_axes) + ring_span * 0.04,
                           label = format(ring_levels))

p <- ggplot(radar_df, aes(x = axis_pos, y = .data[[SCORE]], group = .data[[PLACE]])) +
  geom_path(data = ring_df, aes(x = axis_pos, y = radius, group = radius),
            inherit.aes = FALSE, color = GRID_COLOR, linewidth = 0.4) +
  geom_path(data = spoke_df, aes(x = axis_pos, y = radius, group = axis_pos),
            inherit.aes = FALSE, color = GRID_COLOR, linewidth = 0.4) +
  geom_polygon(aes(fill = .data[[PLACE]]), color = NA, alpha = 0.25) +
  geom_line(aes(color = .data[[PLACE]]), linewidth = 1.1) +
  geom_point(aes(color = .data[[PLACE]]), size = 2.8) +
  geom_text(data = value_df, aes(x = axis_pos, y = radius, label = label),
            inherit.aes = FALSE, color = INK_SOFT, size = 3.2,
            hjust = 0.5, vjust = 0.5) +
  geom_text(data = label_df, aes(x = axis_pos, y = radius, label = label),
            inherit.aes = FALSE, color = INK, size = 4.2,
            hjust = 0.5, vjust = 0.5) +
  coord_radar(theta = "x", start = 0) +
  scale_x_continuous(limits = c(1, n_axes + 1), expand = c(0, 0)) +
  scale_y_continuous(limits = c(ring_min, ring_max + ring_span * 0.2),
                     expand = c(0, 0)) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  labs(title = "radar-basic · r · ggplot2 · anyplot.ai",
       subtitle = "Soundscape of two places, mean agreement from 1 (low) to 5 (high)",
       fill = NULL, color = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9, hjust = 0.5),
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

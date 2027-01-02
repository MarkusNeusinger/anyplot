#' anyplot.ai
#' polar-bar: Polar Bar Chart (Wind Rose)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2027-01-02

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Columns: set these to your table's column names
DIRECTION <- "Wind direction"    # role: direction
SPEED     <- "Wind speed"        # role: extra
FREQUENCY <- "Frequency (%)"     # role: frequency

# Data: replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
set.seed(42)
directions <- c(
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
)
speed_bins <- c("0-5 kt", "5-10 kt", "10-15 kt", "15-20 kt", "20+ kt")
# Prevailing westerlies: weight toward SW/W, light toward N/NE
direction_weights <- c(2, 3, 4, 5, 6, 5, 7, 9, 8, 10, 14, 12, 10, 7, 5, 3)
obs_direction <- sample(directions, size = 3000, replace = TRUE,
                        prob = direction_weights / sum(direction_weights))
obs_speed <- sample(speed_bins, size = 3000, replace = TRUE,
                    prob = c(0.30, 0.27, 0.20, 0.14, 0.09))
counts <- table(factor(obs_direction, levels = directions), factor(obs_speed, levels = speed_bins))
df <- tibble::tibble(
  !!DIRECTION := rep(directions, times = length(speed_bins)),
  !!SPEED     := rep(speed_bins, each = length(directions)),
  !!FREQUENCY := as.vector(counts) / sum(counts) * 100
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(DIRECTION, SPEED)), \(v) factor(v, levels = unique(v))))
n_directions <- nlevels(df[[DIRECTION]])

# Plot — bars radiate from center, angle = direction, stacked by speed bin.
# position_stack(reverse = TRUE) puts the largest bin (0-5 kt) innermost and
# the thin high-speed bins outermost, where the bigger radius gives them more
# circumference to render against.
GRID    <- alpha(INK, 0.15)  # the style guide's grid tone
R_RING  <- 15                # outermost ring (%), nothing is drawn beyond it
R_LIMIT <- R_RING
RINGS   <- seq(5, R_RING, by = 5)  # drawn as layers: the theme's own radial grid adds a circle past the last ring
R_LABEL <- R_RING + 0.45

# Speed classes are ordered: five steps of the marks ramp of imprint_seq
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}
speed_colours <- pal_gradient_n(SEQ_MARKS$colours, SEQ_MARKS$values)(
  seq(0, 1, length.out = nlevels(df[[SPEED]]))
)

# Direction names sit outside the ring, pushed away from the centre by their angle
angle <- 2 * pi * (seq_len(n_directions) - 1) / n_directions
names_df <- tibble::tibble(
  !!DIRECTION := factor(levels(df[[DIRECTION]]), levels = levels(df[[DIRECTION]])),
  hj = 0.5 - sin(angle) / 2,
  vj = 0.5 - cos(angle) / 2
)

p <- ggplot(df, aes(x = .data[[DIRECTION]], y = .data[[FREQUENCY]], fill = .data[[SPEED]])) +
  geom_hline(yintercept = RINGS, color = GRID, linewidth = 0.2) +
  geom_segment(data = names_df, aes(x = .data[[DIRECTION]], xend = .data[[DIRECTION]], y = 0, yend = R_RING),
               inherit.aes = FALSE, color = GRID, linewidth = 0.2) +
  geom_col(width = 1, color = PAGE_BG, linewidth = 0.3, position = position_stack(reverse = TRUE)) +
  geom_text(data = names_df, aes(x = .data[[DIRECTION]], y = R_LABEL, label = .data[[DIRECTION]],
                                 hjust = hj, vjust = vj),
            inherit.aes = FALSE, color = INK_SOFT, size = 9 / .pt) +
  coord_polar(theta = "x", start = -pi / n_directions, clip = "off") +
  scale_fill_manual(values = speed_colours, name = SPEED) +
  scale_y_continuous(breaks = seq(0, R_RING, by = 5), labels = label_percent(scale = 1),
                     limits = c(0, R_LIMIT), oob = oob_keep, expand = expansion(0)) +
  labs(title = "polar-bar · r · ggplot2 · anyplot.ai", x = NULL, y = FREQUENCY) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_blank(),
    axis.ticks        = element_blank(),
    axis.text.x       = element_blank(),
    axis.text.y       = element_text(color = INK_SOFT, size = 9),
    axis.title.y      = element_text(color = INK, size = 10),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    plot.margin       = margin(t = 10, r = 10, b = 6, l = 10),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.key.size   = unit(0.4, "cm"),
    legend.margin     = margin(t = 0, b = 0),
    legend.box.spacing = unit(2, "pt"),
    legend.position   = "bottom"
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

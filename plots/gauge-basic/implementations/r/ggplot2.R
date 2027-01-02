#' anyplot.ai
#' gauge-basic: Basic Gauge Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
ANYPLOT_AMBER   <- "#DDCC77"  # warning / caution (outside the categorical pool)

# Constants
# Semantic exception: the middle zone is green (the range where the reading should be),
# its neighbors amber (caution), the next ones red (bad), alternating outward
ZONE_GREEN  <- IMPRINT_PALETTE[1]
ZONE_AMBER  <- ANYPLOT_AMBER
ZONE_RED    <- IMPRINT_PALETTE[5]
# Neutral track when no thresholds are given
TRACK_COLOR <- if (THEME == "light") "#6B6A63" else "#686762"
# Names for exactly three zones; other counts name the zones by their range
THREE_ZONE_NAMES <- c("Low", "Normal", "High")
MEASURE_NAME     <- "Resting pulse"
UNIT             <- "bpm"

# Columns: set these to your table's column names
VALUE       <- "Resting pulse (bpm)"  # role: value
MIN_VALUE   <- "Minimum (bpm)"        # role: min_value
MAX_VALUE   <- "Maximum (bpm)"        # role: max_value
THRESHOLDS  <- c("Lower limit (bpm)", "Upper limit (bpm)")  # role: threshold_

# Data: replace this block with your own table, for example df <- read.csv("gauge.csv", check.names = FALSE)
# Invented reading; the 60 and 100 bpm limits are the adult resting range of the American Heart Association
df <- tibble::tibble(
  value   = 68,
  minimum = 40,
  maximum = 140,
  lower   = 60,
  upper   = 100
)
names(df) <- c(VALUE, MIN_VALUE, MAX_VALUE, THRESHOLDS)

# Plot: reads only df and the constants above
current_value <- df[[VALUE]][1]
min_value     <- df[[MIN_VALUE]][1]
max_value     <- df[[MAX_VALUE]][1]
thresholds    <- unlist(df[1, THRESHOLDS], use.names = FALSE)
thresholds    <- thresholds[is.finite(thresholds)]
# A missing bound falls back to the data's own extent
if (!is.finite(min_value)) min_value <- min(0, thresholds, current_value, na.rm = TRUE)
if (!is.finite(max_value)) max_value <- max(thresholds, current_value, min_value + 1, na.rm = TRUE)
thresholds    <- sort(unique(thresholds[thresholds > min_value & thresholds < max_value]))
boundaries    <- c(min_value, thresholds, max_value)

# Map a value to an angle on the semi-circle (pi = left/min, 0 = right/max)
val_to_angle <- function(v) {
  pi * (1 - (v - min_value) / (max_value - min_value))
}

# Build a filled annular sector polygon (for zone arcs)
annular_sector <- function(a_start, a_end, r_inner, r_outer, n = 200) {
  angles_out <- seq(a_start, a_end, length.out = n)
  angles_in  <- rev(angles_out)
  data.frame(
    x = c(r_outer * cos(angles_out), r_inner * cos(angles_in)),
    y = c(r_outer * sin(angles_out), r_inner * sin(angles_in))
  )
}

# Gauge radii
r_outer <- 1.00
r_inner <- 0.58

# One filled sector per zone, mapped to colors through the fill scale
zone_angles <- val_to_angle(boundaries)
n_zones     <- length(boundaries) - 1
zone_levels <- paste0("zone", seq_len(n_zones))
zones_df <- do.call(rbind, lapply(seq_along(zone_levels), function(i) {
  cbind(annular_sector(zone_angles[i], zone_angles[i + 1], r_inner, r_outer),
        zone = zone_levels[i])
}))
zones_df$zone <- factor(zones_df$zone, levels = zone_levels)

# Zone colors: one zone is a neutral track; otherwise green in the middle, with amber and
# red alternating outward so neighboring zones always differ
zone_distance <- abs(seq_len(n_zones) - ceiling(n_zones / 2))
zone_fills <- if (n_zones == 1) TRACK_COLOR else
  ifelse(zone_distance == 0, ZONE_GREEN, ifelse(zone_distance %% 2 == 1, ZONE_AMBER, ZONE_RED))
# Dark text on green and amber, light text on red (same in both themes, like the fills)
zone_text_colors <- ifelse(zone_fills == ZONE_RED, "#FAF8F1", "#1A1A17")

# Zone names on the band: three zones get their names, other counts their range; no names on a lone track
zone_mid_angles <- (zone_angles[-1] + zone_angles[-length(zone_angles)]) / 2
zone_labels <- if (n_zones == length(THREE_ZONE_NAMES)) THREE_ZONE_NAMES else
  paste0(format(boundaries[-length(boundaries)], trim = TRUE), "–", format(boundaries[-1], trim = TRUE))
zone_names_df <- data.frame(
  x     = (r_inner + r_outer) / 2 * cos(zone_mid_angles),
  y     = (r_inner + r_outer) / 2 * sin(zone_mid_angles),
  label = zone_labels,
  color = zone_text_colors
)[n_zones > 1, ]

# Thin separator lines at the interior zone boundaries
sep_angles <- zone_angles[-c(1, length(zone_angles))]
sep_df <- data.frame(
  x    = r_inner * cos(sep_angles),
  y    = r_inner * sin(sep_angles),
  xend = r_outer * cos(sep_angles),
  yend = r_outer * sin(sep_angles)
)

# Inner and outer boundary arcs, one geom_path call
arc_angles <- seq(zone_angles[1], zone_angles[length(zone_angles)], length.out = 300)
arcs_df <- data.frame(
  x    = c(r_outer * cos(arc_angles), r_inner * cos(arc_angles)),
  y    = c(r_outer * sin(arc_angles), r_inner * sin(arc_angles)),
  ring = factor(rep(c("outer", "inner"), each = 300))
)

# Needle
needle_angle <- val_to_angle(min(max(current_value, min_value), max_value))  # stops at an end
r_tip        <- 0.50  # ends short of the band, clear of the zone names
r_tail       <- 0
needle_df <- data.frame(
  x    = -r_tail * cos(needle_angle),
  y    = -r_tail * sin(needle_angle),
  xend =  r_tip  * cos(needle_angle),
  yend =  r_tip  * sin(needle_angle)
)

# Ticks and numbers at the zone boundaries and both ends
tick_values <- boundaries
tick_angles <- val_to_angle(tick_values)
tick_lines_df <- data.frame(
  x    = 1.04 * cos(tick_angles),
  y    = 1.04 * sin(tick_angles),
  xend = 1.12 * cos(tick_angles),
  yend = 1.12 * sin(tick_angles)
)
tick_labels_df <- data.frame(
  x     = 1.26 * cos(tick_angles),
  y     = 1.26 * sin(tick_angles),
  label = format(tick_values, trim = TRUE)
)

plot_title <- "gauge-basic · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Colored zone arcs, fill mapped to the zone factor
  geom_polygon(
    data = zones_df,
    aes(x = x, y = y, fill = zone, group = zone)
  ) +
  scale_fill_manual(values = setNames(zone_fills, zone_levels), guide = "none") +
  # Zone boundary separators in the page color
  geom_segment(
    data = sep_df, aes(x = x, y = y, xend = xend, yend = yend),
    color = PAGE_BG, linewidth = 1.8
  ) +
  geom_path(
    data = arcs_df, aes(x = x, y = y, group = ring),
    color = INK_SOFT, linewidth = 0.35, alpha = 0.4
  ) +
  geom_segment(
    data = tick_lines_df, aes(x = x, y = y, xend = xend, yend = yend),
    color = INK_SOFT, linewidth = 0.5
  ) +
  geom_text(
    data = tick_labels_df, aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 4.4
  ) +
  geom_text(
    data = zone_names_df, aes(x = x, y = y, label = label, color = color),
    size = 4.6, fontface = "bold"
  ) +
  scale_color_identity() +
  # Needle and center pivot
  geom_segment(
    data = needle_df, aes(x = x, y = y, xend = xend, yend = yend),
    color = INK, linewidth = 1.4, lineend = "round"
  ) +
  annotate("point", x = 0, y = 0, size = 5, color = INK) +
  # Current value, large and centered below the dial
  annotate(
    "text", x = 0, y = -0.31,
    label = paste(current_value, UNIT),
    color = INK, size = 15, fontface = "bold"
  ) +
  annotate(
    "text", x = 0, y = -0.63,
    label = MEASURE_NAME,
    color = INK_SOFT, size = 4.4
  ) +
  labs(title = plot_title) +
  coord_fixed(xlim = c(-1.7, 1.7), ylim = c(-0.82, 1.35)) +
  theme_void() +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(
      color  = INK, size = 12, hjust = 0.5,
      margin = margin(t = 12, b = 4)
    ),
    plot.margin = margin(8, 16, 8, 16)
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

#' anyplot.ai
#' gauge-basic: Basic Gauge Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-30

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
# Semantic exception: red = bad, amber = caution, green = good (low to high zone)
ZONE_COLORS <- c(IMPRINT_PALETTE[5], ANYPLOT_AMBER, IMPRINT_PALETTE[1])

# Columns: set these to your table's column names
VALUE       <- "Sales attainment (%)"  # role: value
MIN_VALUE   <- "Minimum (%)"           # role: min_value
MAX_VALUE   <- "Maximum (%)"           # role: max_value
THRESHOLDS  <- c("Lower threshold (%)", "Upper threshold (%)")  # role: threshold_

# Data: replace this block with your own table, for example df <- read.csv("gauge.csv", check.names = FALSE)
df <- tibble::tibble(
  !!VALUE       := 72,
  !!MIN_VALUE   := 0,
  !!MAX_VALUE   := 100,
  !!THRESHOLDS[1] := 30,
  !!THRESHOLDS[2] := 70
)

# Plot: reads only df and the constants above
current_value <- df[[VALUE]][1]
min_value     <- df[[MIN_VALUE]][1]
max_value     <- df[[MAX_VALUE]][1]
thresholds    <- unlist(df[1, THRESHOLDS], use.names = FALSE)
thresholds    <- thresholds[is.finite(thresholds)]
# A missing bound falls back to the data's own extent
if (!is.finite(min_value)) min_value <- min(0, thresholds, current_value, na.rm = TRUE)
if (!is.finite(max_value)) max_value <- max(thresholds, current_value, min_value + 1, na.rm = TRUE)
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
needle_angle <- val_to_angle(current_value)
r_tip        <- 0.90
r_tail       <- 0
needle_df <- data.frame(
  x    = -r_tail * cos(needle_angle),
  y    = -r_tail * sin(needle_angle),
  xend =  r_tip  * cos(needle_angle),
  yend =  r_tip  * sin(needle_angle)
)

# Six evenly spaced ticks from min to max
tick_values <- seq(min_value, max_value, length.out = 6)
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
    aes(x = x, y = y, fill = zone, group = zone),
    alpha = 0.88
  ) +
  scale_fill_manual(values = setNames(ZONE_COLORS[seq_len(n_zones)], zone_levels), guide = "none") +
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
  # Needle and center pivot
  geom_segment(
    data = needle_df, aes(x = x, y = y, xend = xend, yend = yend),
    color = INK, linewidth = 1.4, lineend = "round"
  ) +
  annotate("point", x = 0, y = 0, size = 5, color = INK) +
  # Current value, large and centered below the dial
  annotate(
    "text", x = 0, y = -0.22,
    label = paste0(current_value, "%"),
    color = INK, size = 17, fontface = "bold"
  ) +
  annotate(
    "text", x = 0, y = -0.44,
    label = "Quarterly Sales Attainment",
    color = INK_SOFT, size = 4.4
  ) +
  labs(title = plot_title) +
  coord_fixed(xlim = c(-1.7, 1.7), ylim = c(-0.65, 1.35)) +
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

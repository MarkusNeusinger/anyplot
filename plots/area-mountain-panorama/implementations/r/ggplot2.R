#' anyplot.ai
#' area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Panorama-specific colors (atmospheric tones, not the Imprint categorical palette)
SKY_BOTTOM    <- if (THEME == "light") "#C8DCEC" else "#3A5A86"
SKY_TOP       <- if (THEME == "light") "#DDEEF8" else "#1B2E4A"
MOUNTAIN_FILL <- if (THEME == "light") "#2C2A28" else "#0F0E0D"
MOUNTAIN_FG   <- if (THEME == "light") "#1E1C1A" else "#070706"
RIDGE_COLOR   <- if (THEME == "light") "#4A4540" else "#6A645C"

# Constants
ANCHOR <- "Matterhorn"  # the focal summit of the Zermatt view

# Columns: set these to your table's column names
ANGLE     <- "Bearing (degrees)"  # role: angle_deg
ELEVATION <- "Elevation (m)"      # role: elevation_m
PEAK      <- "Summit"             # role: peak

# Data: replace this block with your own table, for example df <- read.csv("panorama.csv", check.names = FALSE)
set.seed(42)
summits <- data.frame(
  name  = c("Weisshorn", "Dent Blanche", "Matterhorn", "Breithorn",
            "Liskamm", "Dufourspitze", "Strahlhorn", "Allalinhorn",
            "Alphubel", "Dom"),
  angle = c(  8,  28,  47,  63,  76,  90,  98, 105, 112, 118),
  elev  = c(4506, 4358, 4478, 4164, 4527, 4634, 4190, 4027, 4206, 4545),
  slp_left  = c(135, 105, 190, 120, 150, 170, 150, 150, 135, 160),
  slp_right = c(110, 150, 130, 140, 125, 140, 140, 130, 125, 150),
  stringsAsFactors = FALSE
)
# Unnamed sub-peaks and shoulders that make the ridge between summits rugged
sub_peaks <- data.frame(
  angle = c(17, 37, 55, 70, 83, 94, 101, 108.5, 122),
  elev  = c(3950, 3800, 3900, 3750, 4150, 4300, 3950, 3800, 3900),
  slp   = c(190, 170, 180, 160, 200, 220, 190, 170, 180)
)
base_elev <- 2750
angles    <- seq(0, 124, by = 0.08)
n_pts     <- length(angles)

# Sum of tent functions with asymmetric flanks
skyline <- rep(base_elev, n_pts)
for (i in seq_len(nrow(summits))) {
  tent <- ifelse(angles <= summits$angle[i],
                 summits$elev[i] - summits$slp_left[i]  * (summits$angle[i] - angles),
                 summits$elev[i] - summits$slp_right[i] * (angles - summits$angle[i]))
  skyline <- pmax(skyline, tent, base_elev)
}
for (i in seq_len(nrow(sub_peaks))) {
  tent <- sub_peaks$elev[i] - sub_peaks$slp[i] * abs(angles - sub_peaks$angle[i])
  skyline <- pmax(skyline, tent)
}

# Ridge jaggedness: smoothed noise + micro-roughness
noise_sm <- as.numeric(stats::filter(rnorm(n_pts, 0, 28), rep(1 / 7, 7), sides = 2))
noise_sm[is.na(noise_sm)] <- 0
skyline <- skyline + noise_sm + rnorm(n_pts, 0, 9)

# Re-anchor named summits to their exact elevations and mark them in the peak column
peak_name <- rep("", n_pts)
for (i in seq_len(nrow(summits))) {
  k <- which.min(abs(angles - summits$angle[i]))
  skyline[k]   <- summits$elev[i]
  peak_name[k] <- summits$name[i]
}

df <- tibble::tibble(
  !!ANGLE     := angles,
  !!ELEVATION := skyline,
  !!PEAK      := peak_name
)

# Plot: reads only df and the constants above
peaks <- df[df[[PEAK]] != "", ]
peaks <- peaks[order(peaks[[ANGLE]]), ]
n_peaks <- nrow(peaks)

# Stagger label heights in four tiers; the anchor summit gets its own, highest tier
y_floor <- floor((min(df[[ELEVATION]]) - 500) / 50) * 50
tiers   <- y_floor + c(2000, 2330, 2660, 2990)
# Tier per summit, west to east, chosen so that a taller neighbour's leader never
# runs through a label: in the dense right cluster the widest name sits on the top tier
tier_pattern  <- c(1, 3, 4, 1, 3, 4, 1, 3, 1, 4)
peaks$label_y <- tiers[tier_pattern[(seq_len(n_peaks) - 1) %% length(tier_pattern) + 1]]
is_anchor     <- peaks[[PEAK]] == ANCHOR
peaks$label_y[is_anchor] <- max(tiers) + 330
peaks$name_size <- ifelse(is_anchor, 4.0, 3.0)
peaks$elev_size <- ifelse(is_anchor, 3.4, 2.8)
peaks$elev_y    <- peaks$label_y + 40
peaks$name_y    <- peaks$label_y + 40 + 95 + 30
y_ceiling <- max(peaks$name_y) + 230

# Foreground ridge: closer terrain adding visual depth
fg_df <- data.frame(
  angle = df[[ANGLE]],
  ridge = y_floor + 80 +
    35 * sin(df[[ANGLE]] * 0.14 + 0.4) +
    18 * cos(df[[ANGLE]] * 0.07) +
    rnorm(nrow(df), 0, 10)
)

# Sky gradient raster: top row = SKY_TOP, bottom row = SKY_BOTTOM
n_sky   <- 80
sky_mat <- matrix(colorRampPalette(c(SKY_TOP, SKY_BOTTOM))(n_sky), nrow = n_sky, ncol = 1)

# Title: long mandated string, size shrinks past 67 characters
title_str  <- "Wallis Panorama · area-mountain-panorama · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / nchar(title_str)))

p <- ggplot() +
  annotation_raster(
    raster      = sky_mat,
    xmin        = min(df[[ANGLE]]),
    xmax        = max(df[[ANGLE]]),
    ymin        = y_floor,
    ymax        = y_ceiling,
    interpolate = TRUE
  ) +
  geom_ribbon(
    data  = df,
    aes(x = .data[[ANGLE]], ymin = y_floor, ymax = .data[[ELEVATION]]),
    fill  = MOUNTAIN_FILL,
    color = NA
  ) +
  geom_ribbon(
    data  = fg_df,
    aes(x = angle, ymin = y_floor, ymax = ridge),
    fill  = MOUNTAIN_FG,
    color = NA
  ) +
  geom_line(
    data      = df,
    aes(x = .data[[ANGLE]], y = .data[[ELEVATION]]),
    color     = RIDGE_COLOR,
    linewidth = 0.35
  ) +
  # Leader lines: summit tip to label base
  geom_segment(
    data = peaks,
    aes(x = .data[[ANGLE]], xend = .data[[ANGLE]],
        y = .data[[ELEVATION]] + 20, yend = label_y),
    color     = INK_MUTED,
    linewidth = 0.4
  ) +
  geom_text(
    data  = peaks,
    aes(x = .data[[ANGLE]], y = elev_y,
        label = paste0(format(round(.data[[ELEVATION]]), big.mark = ""), " m"),
        size = elev_size),
    color = INK_SOFT,
    hjust = 0.5,
    vjust = 0
  ) +
  geom_text(
    data  = peaks,
    aes(x = .data[[ANGLE]], y = name_y, label = .data[[PEAK]], size = name_size),
    color = INK,
    hjust = 0.5,
    vjust = 0,
    fontface = "bold"
  ) +
  scale_size_identity(guide = "none") +
  scale_x_continuous(limits = range(df[[ANGLE]]), expand = expansion(0)) +
  scale_y_continuous(
    limits = c(y_floor, y_ceiling),
    breaks = scales::breaks_width(500),
    expand = expansion(0)
  ) +
  labs(title = title_str, x = NULL, y = ELEVATION) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = NA,      color = NA),
    panel.grid.major.y = element_line(color = INK_MUTED, linewidth = 0.15,
                                      linetype = "dashed"),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title.x       = element_blank(),
    axis.text.x        = element_blank(),
    axis.ticks.x       = element_blank(),
    axis.title.y       = element_text(color = INK_SOFT, size = 10),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK, size = title_size,
                                      face = "bold",
                                      margin = margin(b = 8)),
    plot.margin        = margin(16, 16, 12, 16, unit = "pt")
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' line-stress-strain: Engineering Stress-Strain Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-24

library(ggplot2)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]
BAD   <- IMPRINT_PALETTE[5]  # matte red: semantic anchor for fracture/failure
# ggplot2's element_line() has no alpha argument, so soften gridlines by
# baking a low-alpha channel into the color itself.
GRID_COLOR <- grDevices::adjustcolor(INK, alpha.f = 0.2)

# Constants
OFFSET_STRAIN <- 0.002  # the 0.2% offset of the yield construction

# Columns: set these to your table's column names
STRAIN <- "Engineering Strain"        # role: strain
STRESS <- "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df <- read.csv("tensile_test.csv", check.names = FALSE)
set.seed(42)
elastic_modulus_mpa <- 70000  # ~70 GPa, aluminum alloy
e_proportional      <- 0.004  # strain at the proportional limit
stress_proportional <- elastic_modulus_mpa * e_proportional
asymptote_mpa       <- 310    # hardening ceiling approached near UTS
e_uts               <- 0.09   # strain at ultimate tensile strength
hardening_decay     <- 0.02
fracture_stress_mpa <- 250
e_fracture          <- 0.16
stress_uts_mpa <- asymptote_mpa -
  (asymptote_mpa - stress_proportional) * exp(-(e_uts - e_proportional) / hardening_decay)
material_curve <- function(strain) {
  ifelse(
    strain <= e_proportional,
    elastic_modulus_mpa * strain,
    ifelse(
      strain <= e_uts,
      asymptote_mpa - (asymptote_mpa - stress_proportional) *
        exp(-(strain - e_proportional) / hardening_decay),
      stress_uts_mpa - (stress_uts_mpa - fracture_stress_mpa) *
        ((strain - e_uts) / (e_fracture - e_uts))^1.5
    )
  )
}
n_points     <- 300
strain       <- seq(0, e_fracture, length.out = n_points)
smooth_noise <- as.numeric(stats::filter(rnorm(n_points, sd = 1.5), rep(1 / 4, 4), sides = 2))
smooth_noise[is.na(smooth_noise)] <- 0
df <- tibble::tibble(
  !!STRAIN := strain,
  !!STRESS := material_curve(strain) + smooth_noise
)

# Plot: reads only df and the constants above
strain_v <- df[[STRAIN]]
stress_v <- df[[STRESS]]
n_rows   <- nrow(df)

# Elastic modulus: least-squares slope through the origin of the first rows
elastic_rows    <- seq_len(max(3, ceiling(0.02 * n_rows)))
elastic_modulus <- sum(strain_v[elastic_rows] * stress_v[elastic_rows]) /
  sum(strain_v[elastic_rows]^2)

# Proportional limit: first row that falls clearly below the elastic line
below_line  <- elastic_modulus * strain_v - stress_v > 0.05 * max(stress_v, na.rm = TRUE)
prop_idx    <- which(below_line)[1]
prop_strain <- strain_v[prop_idx]
prop_stress <- stress_v[prop_idx]

# Yield: where the offset line (parallel to the elastic slope) meets the curve
gap       <- stress_v - elastic_modulus * (strain_v - OFFSET_STRAIN)
cross_idx <- which(gap < 0 & seq_len(n_rows) > prop_idx)[1]
frac      <- gap[cross_idx - 1] / (gap[cross_idx - 1] - gap[cross_idx])
yield_strain <- strain_v[cross_idx - 1] + frac * (strain_v[cross_idx] - strain_v[cross_idx - 1])
yield_stress <- stress_v[cross_idx - 1] + frac * (stress_v[cross_idx] - stress_v[cross_idx - 1])

# UTS: highest stress; fracture: last sample
uts_idx    <- which.max(stress_v)
uts_strain <- strain_v[uts_idx]
uts_stress <- stress_v[uts_idx]
frac_strain <- strain_v[n_rows]
frac_stress <- stress_v[n_rows]

critical_points <- tibble::tibble(
  strain     = c(yield_strain, uts_strain, frac_strain),
  stress_mpa = c(yield_stress, uts_stress, frac_stress),
  fill_color = c(INK, INK, BAD),
  point_size = c(3.0, 3.6, 4.2)  # size hierarchy: yield -> UTS -> fracture
)

# Drop lines from the axis up to the curve mark the region boundaries
boundaries <- tibble::tibble(
  strain = c(prop_strain, uts_strain),
  top    = c(prop_stress, uts_stress)
)

offset_y_end <- yield_stress + 25
offset_line <- tibble::tibble(
  strain     = c(OFFSET_STRAIN, OFFSET_STRAIN + offset_y_end / elastic_modulus),
  stress_mpa = c(0, offset_y_end)
)

stress_floor <- min(stress_v, na.rm = TRUE)
stress_top   <- max(stress_v, na.rm = TRUE) * 1.11
label_y      <- stress_top - 10

# --- Title (fontsize scales with title length, see plot-generator.md) --------
plot_title  <- "Aluminum Alloy Tensile Test · line-stress-strain · r · ggplot2 · anyplot.ai"
title_ratio <- if (nchar(plot_title) > 67) 67 / nchar(plot_title) else 1.0
title_size  <- max(8, round(12 * title_ratio))

p <- ggplot(df, aes(.data[[STRAIN]], .data[[STRESS]])) +
  geom_ribbon(aes(ymin = stress_floor, ymax = .data[[STRESS]]), fill = BRAND, alpha = 0.08) +
  geom_segment(data = boundaries, aes(x = strain, xend = strain, y = stress_floor, yend = top),
               inherit.aes = FALSE, linetype = "dotted",
               color = INK_MUTED, linewidth = 0.4, alpha = 0.6) +
  geom_line(data = offset_line, aes(strain, stress_mpa), inherit.aes = FALSE,
            linetype = "dashed", color = INK_MUTED, linewidth = 0.7, alpha = 0.65) +
  geom_line(color = BRAND, linewidth = 1.3) +
  geom_point(data = critical_points, aes(strain, stress_mpa), inherit.aes = FALSE,
             shape = 21, size = critical_points$point_size, fill = critical_points$fill_color,
             color = PAGE_BG, stroke = 0.9) +
  annotate("text", x = prop_strain / 2, y = label_y, label = "Elastic",
           hjust = 0, vjust = 1, size = 3.0, color = INK_SOFT) +
  annotate("text", x = (prop_strain + uts_strain) / 2, y = label_y,
           label = "Plastic (strain hardening)",
           hjust = 0.5, vjust = 1, size = 3.0, color = INK_SOFT) +
  annotate("text", x = (uts_strain + frac_strain) / 2, y = label_y, label = "Necking",
           hjust = 0.5, vjust = 1, size = 3.0, color = INK_SOFT) +
  annotate("text", x = frac_strain * 0.16, y = stress_top * 0.16,
           label = paste0("E ≈ ", round(elastic_modulus / 1000), " GPa"),
           hjust = 0, size = 3.0, color = INK_SOFT) +
  annotate("text", x = yield_strain + 0.006, y = yield_stress * 0.8,
           label = "Yield (0.2% offset)", hjust = 0, size = 3.0, color = INK) +
  annotate("text", x = uts_strain, y = uts_stress * 1.06,
           label = "UTS", hjust = 0.5, size = 3.0, color = INK) +
  annotate("text", x = frac_strain, y = frac_stress - 18,
           label = "Fracture", hjust = 1, vjust = 1, size = 3.0, color = INK) +
  labs(x = STRAIN, y = STRESS, title = plot_title) +
  coord_cartesian(ylim = c(stress_floor, stress_top)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.4),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = title_size),
    plot.margin        = margin(12, 20, 8, 8)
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

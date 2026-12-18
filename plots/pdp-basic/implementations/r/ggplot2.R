#' anyplot.ai
#' pdp-basic: Partial Dependence Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-18

library(ggplot2)
library(tibble)
library(scales)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID      <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
LIVING_AREA <- "Living Area (sq ft)"                       # role: feature_values
PD          <- "Partial Dependence on Sale Price (centered)" # role: partial_dependence
CI_LOWER    <- "CI lower"                                  # role: ci_lower
CI_UPPER    <- "CI upper"                                  # role: ci_upper

# Data: replace this block with your own table, for example df <- read.csv("pdp.csv", check.names = FALSE)
set.seed(42)
grid_area <- seq(500, 4000, length.out = 80)

# Diminishing marginal effect of extra square footage, centered at zero so
# the curve reads as a relative price effect rather than an absolute level.
raw_effect <- 285000 * (1 - exp(-grid_area / 1150))
effect <- raw_effect - mean(raw_effect)

# Model uncertainty widens where training data thins out at the tails.
density_weight <- dnorm(grid_area, mean = 2100, sd = 700)
band_halfwidth <- 9000 + 26000 * (1 - density_weight / max(density_weight))

df <- tibble::tibble(
  !!LIVING_AREA := grid_area,
  !!PD          := effect,
  !!CI_LOWER    := effect - band_halfwidth,
  !!CI_UPPER    := effect + band_halfwidth
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[LIVING_AREA]], y = .data[[PD]])) +
  geom_hline(yintercept = 0, color = INK_MUTED, linewidth = 0.4, linetype = "dashed") +
  geom_ribbon(aes(ymin = .data[[CI_LOWER]], ymax = .data[[CI_UPPER]]), fill = IMPRINT_PALETTE[1], alpha = 0.15) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.1) +
  scale_x_continuous(labels = scales::comma) +
  scale_y_continuous(breaks = scales::breaks_width(50000), labels =scales::dollar_format(scale = 1e-3, suffix = "k")) +
  labs(
    title = "pdp-basic · r · ggplot2 · anyplot.ai",
    x     = LIVING_AREA,
    y     = PD
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_line(color = GRID, linewidth = 0.5),
    panel.grid.minor    = element_blank(),
    panel.grid.major.x  = element_blank(),
    axis.line           = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks          = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    plot.title          = element_text(color = INK, size = 12),
    plot.margin         = margin(12, 16, 8, 8)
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

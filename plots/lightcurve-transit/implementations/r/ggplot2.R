#' anyplot.ai
#' lightcurve-transit: Astronomical Light Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-20

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (observed data — always first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue (transit model)
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Transit shape: flat bottom with smooth quadratic ingress/egress
transit_flux <- function(ph, center, half_flat, half_total, depth) {
  t <- abs(ph - center)
  ifelse(
    t <= half_flat,
    1.0 - depth,
    ifelse(
      t <= half_total,
      1.0 - depth * (1 - ((t - half_flat) / (half_total - half_flat))^2),
      1.0
    )
  )
}

# Columns: set these to your table's column names
PHASE       <- "Orbital Phase"     # role: time
FLUX        <- "Relative Flux"     # role: flux
FLUX_ERR    <- "Flux uncertainty"  # role: flux_err
MODEL_FLUX  <- "Model flux"        # role: model_flux
PERIOD      <- "Period (days)"     # role: period

# Data: replace this block with your own table, for example df <- read.csv("lightcurve.csv", check.names = FALSE)
# Scenario: hot Jupiter analog, ~1% transit depth, period ~3.5 days, 600 phase-folded observations
set.seed(42)
n_obs     <- 600
phase_obs <- runif(n_obs, 0, 1)
model_obs <- transit_flux(phase_obs, center = 0.5, half_flat = 0.035, half_total = 0.050, depth = 0.01)
err_obs   <- abs(rnorm(n_obs, mean = 0.00035, sd = 0.00004))
flux_obs  <- model_obs + rnorm(n_obs, 0, 0.00035)
df <- tibble::tibble(
  !!PHASE      := phase_obs,
  !!FLUX       := flux_obs,
  !!FLUX_ERR   := err_obs,
  !!MODEL_FLUX := model_obs,
  !!PERIOD     := 3.5
) |> dplyr::arrange(.data[[PHASE]])

# Plot: reads only df and the constants above
baseline   <- max(df[[MODEL_FLUX]], na.rm = TRUE)
in_transit <- df[[PHASE]][df[[MODEL_FLUX]] < baseline]
flat_phase <- df[[PHASE]][df[[MODEL_FLUX]] <= min(df[[MODEL_FLUX]], na.rm = TRUE)]
ingress_x  <- c(min(in_transit), min(flat_phase))   # first contact to second contact
egress_x   <- c(max(flat_phase), max(in_transit))   # third contact to fourth contact

plot_title <- "lightcurve-transit · r · ggplot2 · anyplot.ai"

p <- ggplot(df) +
  # Ingress and egress shading, between the transit's contact points
  annotate(
    "rect",
    xmin  = c(ingress_x[1], egress_x[1]),
    xmax  = c(ingress_x[2], egress_x[2]),
    ymin  = -Inf, ymax = Inf,
    fill  = INK_SOFT, alpha = 0.08
  ) +
  # Out-of-transit baseline reference
  geom_hline(
    yintercept = baseline,
    color      = INK_SOFT,
    linetype   = "dashed",
    linewidth  = 0.35,
    alpha      = 0.7
  ) +
  geom_errorbar(
    aes(
      x = .data[[PHASE]],
      ymin = .data[[FLUX]] - .data[[FLUX_ERR]],
      ymax = .data[[FLUX]] + .data[[FLUX_ERR]]
    ),
    color     = IMPRINT_PALETTE[1],
    width     = 0,
    alpha     = 0.45,
    linewidth = 0.3
  ) +
  geom_point(
    aes(x = .data[[PHASE]], y = .data[[FLUX]], color = "Observed"),
    size  = 1.4,
    alpha = 0.55
  ) +
  geom_line(
    aes(x = .data[[PHASE]], y = .data[[MODEL_FLUX]], color = "Transit model"),
    linewidth = 1.0
  ) +
  scale_color_manual(
    name   = NULL,
    values = c("Observed" = IMPRINT_PALETTE[1], "Transit model" = IMPRINT_PALETTE[3])
  ) +
  guides(
    color = guide_legend(
      override.aes = list(
        shape    = c(16, NA),
        linetype = c("blank", "solid")
      )
    )
  ) +
  scale_x_continuous(
    breaks = seq(0, 1, by = 0.1),
    expand = c(0.01, 0.01)
  ) +
  scale_y_continuous(labels = function(x) sprintf("%.3f", x)) +
  labs(x = PHASE, y = FLUX, title = plot_title) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background        = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background       = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major       = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor       = element_blank(),
    panel.border           = element_blank(),
    axis.line              = element_line(color = INK_SOFT,   linewidth = 0.4),
    axis.ticks             = element_line(color = INK_SOFT,   linewidth = 0.3),
    axis.title             = element_text(color = INK,        size = 10),
    axis.text              = element_text(color = INK_SOFT,   size = 8),
    plot.title             = element_text(color = INK,        size = 12, hjust = 0),
    legend.background      = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text            = element_text(color = INK_SOFT,   size = 8),
    legend.position        = "inside",
    legend.position.inside = c(0.99, 0.04),
    legend.justification   = c("right", "bottom"),
    plot.margin            = margin(12, 16, 10, 12)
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

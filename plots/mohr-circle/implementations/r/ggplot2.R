#' anyplot.ai
#' mohr-circle: Mohr's Circle for Stress Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-28

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green — circle + principal stress markers
  "#C475FD",  # 2 lavender
  "#4467A3",  # 3 blue — point A
  "#BD8233",  # 4 ochre — max shear stress points
  "#AE3030",  # 5 matte red — point B
  "#2ABCCD",  # 6 cyan
  "#954477",  # 7 rose
  "#99B314"   # 8 lime
)

# Columns: set these to your table's column names
SIGMA_X <- "σx (MPa)"   # role: sigma_x
SIGMA_Y <- "σy (MPa)"   # role: sigma_y
TAU_XY  <- "τxy (MPa)"  # role: tau_xy

# Data: stress state of a structural member under combined axial and shear loading;
# replace with your own row, for example df <- read.csv("stress.csv", check.names = FALSE)
df <- tibble::tibble(
  !!SIGMA_X := 80,
  !!SIGMA_Y := -20,
  !!TAU_XY  := 40
)

# Plot: reads only df and the constants above
sigma_x <- df[[SIGMA_X]][1]
sigma_y <- df[[SIGMA_Y]][1]
tau_xy  <- df[[TAU_XY]][1]

# Mohr's circle parameters
center_x    <- (sigma_x + sigma_y) / 2
radius      <- sqrt(((sigma_x - sigma_y) / 2)^2 + tau_xy^2)
sigma_1     <- center_x + radius
sigma_2     <- center_x - radius
tau_max     <- radius
two_theta_p <- atan2(tau_xy, (sigma_x - sigma_y) / 2) * 180 / pi

# Circle path (360 points)
theta_seq <- seq(0, 2 * pi, length.out = 360)
circle_df <- data.frame(
  x = center_x + radius * cos(theta_seq),
  y = radius * sin(theta_seq)
)

# Arc showing 2θp angle (measured from horizontal to line C to A at center)
arc_r   <- radius * 0.28
arc_seq <- seq(0, two_theta_p * pi / 180, length.out = 80)
arc_df  <- data.frame(
  x = center_x + arc_r * cos(arc_seq),
  y = arc_r * sin(arc_seq)
)
mid_angle   <- two_theta_p * pi / 360
arc_label_x <- center_x + arc_r * 1.5 * cos(mid_angle)
arc_label_y <- arc_r * 1.5 * sin(mid_angle)

# Build labels with paste0 from the symbol strings
sigma_sym  <- "σ"
tau_sym    <- "τ"
theta_sym  <- "θ"
deg_sym    <- "°"

label_A     <- paste0("A  (", sigma_sym, "x=", sigma_x, ")")
label_B     <- paste0("B  (", sigma_sym, "y=", sigma_y, ")")
label_s1    <- paste0(sigma_sym, "1=", round(sigma_1, 1))
label_s2    <- paste0(sigma_sym, "2=", round(sigma_2, 1))
label_tmax  <- paste0(tau_sym, "max=", round(tau_max, 1))
label_2tp   <- paste0("2", theta_sym, "p=", round(two_theta_p, 1), deg_sym)

# Grid lines with alpha (major and minor differentiated)
grid_color       <- adjustcolor(INK, alpha.f = 0.08)
grid_color_minor <- adjustcolor(INK, alpha.f = 0.05)

p <- ggplot() +
  # Reference lines through center
  geom_hline(yintercept = 0,
             color = adjustcolor(INK_SOFT, alpha.f = 0.55),
             linewidth = 0.5, linetype = "dashed") +
  geom_vline(xintercept = center_x,
             color = adjustcolor(INK_SOFT, alpha.f = 0.55),
             linewidth = 0.5, linetype = "dashed") +
  # Diameter line connecting A and B (passes through center C)
  annotate("segment",
           x = sigma_x, y = tau_xy, xend = sigma_y, yend = -tau_xy,
           color = INK_MUTED, linewidth = 0.8, linetype = "dotted") +
  # Mohr's circle (primary element — Imprint brand green)
  geom_path(data = circle_df, aes(x = x, y = y),
            color = IMPRINT_PALETTE[1], linewidth = 1.5) +
  # Arc showing angle 2θp
  geom_path(data = arc_df, aes(x = x, y = y),
            color = INK_SOFT, linewidth = 0.7) +
  # Center point (filled circle marker)
  annotate("point", x = center_x, y = 0,
           color = INK, fill = PAGE_BG, size = 3.5, shape = 21, stroke = 0.8) +
  # Principal stress points sigma1, sigma2 (where circle meets sigma-axis)
  annotate("point", x = sigma_1, y = 0,
           color = "white", fill = IMPRINT_PALETTE[1], size = 5.5, shape = 23,
           stroke = 0.5) +
  annotate("point", x = sigma_2, y = 0,
           color = "white", fill = IMPRINT_PALETTE[1], size = 5.5, shape = 23,
           stroke = 0.5) +
  # Maximum shear stress points (top and bottom of circle)
  annotate("point", x = center_x, y = tau_max,
           color = "white", fill = IMPRINT_PALETTE[4], size = 4.5, shape = 24,
           stroke = 0.5) +
  annotate("point", x = center_x, y = -tau_max,
           color = "white", fill = IMPRINT_PALETTE[4], size = 4.5, shape = 25,
           stroke = 0.5) +
  # Stress point A (sigma_x, tau_xy) — upper right
  annotate("point", x = sigma_x, y = tau_xy,
           color = "white", fill = IMPRINT_PALETTE[3], size = 5.0, shape = 21,
           stroke = 0.5) +
  # Stress point B (sigma_y, -tau_xy) — lower left
  annotate("point", x = sigma_y, y = -tau_xy,
           color = "white", fill = IMPRINT_PALETTE[5], size = 5.0, shape = 21,
           stroke = 0.5) +
  # Label A: right of the marker, outside the circle
  annotate("text", x = sigma_x + 6, y = tau_xy + 5,
           label = label_A,
           color = IMPRINT_PALETTE[3], hjust = 0, vjust = 0, size = 3.8) +
  # Label B: below and left of the marker, outside the circle stroke
  annotate("text", x = sigma_y - 3, y = -tau_xy - 5,
           label = label_B,
           color = IMPRINT_PALETTE[5], hjust = 1, vjust = 1, size = 3.8) +
  # Label sigma1: centered below intersection (outside lower arc)
  annotate("text", x = sigma_1 + 5, y = 3,
           label = label_s1,
           color = INK, hjust = 0, vjust = 0, size = 3.8) +
  # Label sigma2: centered below intersection (outside lower arc)
  annotate("text", x = sigma_2 - 5, y = 3,
           label = label_s2,
           color = INK, hjust = 1, vjust = 0, size = 3.8) +
  # Label tmax: to the left of top point (toward center)
  annotate("text", x = center_x - 3, y = tau_max + 4,
           label = label_tmax,
           color = IMPRINT_PALETTE[4], hjust = 1, vjust = 0, size = 3.8) +
  # Label 2thetap angle: near midpoint of arc
  annotate("text", x = arc_label_x, y = arc_label_y,
           label = label_2tp,
           color = INK_SOFT, hjust = 0, vjust = 0.5, size = 3.8) +
  # Label tmin: to the left of bottom point
  annotate("text", x = center_x - 3, y = -tau_max - 4,
           label = paste0(tau_sym, "min=\u2212", round(tau_max, 1)),
           color = IMPRINT_PALETTE[4], hjust = 1, vjust = 1, size = 3.8) +
  coord_fixed(ratio = 1, clip = "off", xlim = c(center_x - radius * 1.437, center_x + radius * 1.656),
           ylim = c(-radius * 1.187, radius * 1.187), expand = FALSE) +
  labs(
    x     = paste0("Normal Stress ", sigma_sym, " (MPa)"),
    y     = paste0("Shear Stress ", tau_sym, " (MPa)"),
    title = "mohr-circle · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = grid_color,       linewidth = 0.3),
    panel.grid.minor = element_line(color = grid_color_minor, linewidth = 0.15),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = 12, face = "plain"),
    plot.margin      = margin(20, 15, 15, 15, "pt")
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-08

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens (Imprint palette, theme-adaptive chrome) ------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %
GRID_MINOR  <- alpha(INK, 0.05)  # INK at 5 %

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first categorical)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
TEMPERATURE <- "Temperature (K)"  # role: temperature
PRESSURE    <- "Pressure (atm)"   # role: pressure
BOUNDARY    <- "Phase boundary"   # role: phase_boundary

# Data: CO2 phase boundaries (physically realistic approximations); replace this block
# with your own table, for example df <- read.csv("boundaries.csv", check.names = FALSE)
T_tp <- 216.55  # triple point temperature (K)
P_tp <- 5.18    # triple point pressure (atm)
T_c  <- 304.13  # critical point temperature (K)

# Liquid-gas: Clausius-Clapeyron fit anchored at both triple and critical points
T_lg <- seq(T_tp, T_c, length.out = 100)
P_lg <- exp(10.825 - 1988 / T_lg)

# Solid-gas: sublimation curve, L_sub/R = 25200/8.314 ~ 3030 K
T_sg <- seq(140, T_tp, length.out = 100)
P_sg <- P_tp * exp(-3030.3 * (1 / T_sg - 1 / T_tp))

# Solid-liquid: near-vertical melting curve, dT/dP ~ 0.015 K/atm for CO2
P_sl <- seq(P_tp, 2000, length.out = 100)
T_sl <- T_tp + 0.015 * (P_sl - P_tp)

df <- tibble(
  !!TEMPERATURE := c(T_sl, T_lg, T_sg),
  !!PRESSURE    := c(P_sl, P_lg, P_sg),
  !!BOUNDARY    := factor(rep(c("Solid-Liquid", "Liquid-Gas", "Solid-Gas"), each = 100),
                          levels = c("Solid-Liquid", "Liquid-Gas", "Solid-Gas"))
)

# Plot: reads only df and the constants above
temp <- df[[TEMPERATURE]]
pres <- df[[PRESSURE]]
groups <- unique(as.character(df[[BOUNDARY]]))
lg   <- df[[BOUNDARY]] == groups[2]  # the curve between triple and critical point

# Special points taken from the boundary data: the liquid-gas curve runs from the
# triple point (lowest T) to the critical point (highest T)
tp_T <- min(temp[lg]); tp_P <- pres[lg][which.min(temp[lg])]
cp_T <- max(temp[lg]); cp_P <- pres[lg][which.max(temp[lg])]
df_special <- tibble(x = c(tp_T, cp_T), y = c(tp_P, cp_P))

# Axis extent from the data, with room on the right for the supercritical region
x_lo <- min(temp) - 10
x_hi <- cp_T * 1.36
y_lo <- min(pres) / 10
y_hi <- max(pres)

title_str <- "CO2 Phase Diagram · phase-diagram-pt · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Phase region fills (semi-transparent, drawn first so lines appear on top)
  annotate("rect", xmin = x_lo, xmax = tp_T + 2.5, ymin = tp_P, ymax = y_hi,
           fill = IMPRINT_PALETTE[3], alpha = 0.08) +
  annotate("rect", xmin = tp_T - 1.5, xmax = cp_T + 1, ymin = tp_P, ymax = cp_P * 1.03,
           fill = IMPRINT_PALETTE[2], alpha = 0.08) +
  annotate("rect", xmin = min(temp), xmax = x_hi, ymin = y_lo, ymax = cp_P * 1.01,
           fill = IMPRINT_PALETTE[1], alpha = 0.08) +
  annotate("rect", xmin = cp_T - 1, xmax = x_hi, ymin = cp_P * 0.99, ymax = y_hi,
           fill = IMPRINT_PALETTE[4], alpha = 0.08) +
  geom_line(
    data = df,
    aes(x = .data[[TEMPERATURE]], y = .data[[PRESSURE]],
        color = .data[[BOUNDARY]], linetype = .data[[BOUNDARY]]),
    linewidth = 1.2
  ) +
  geom_point(
    data = df_special,
    aes(x = x, y = y),
    shape = 21, size = 4.5,
    fill = ELEVATED_BG, color = INK, stroke = 1.5
  ) +
  # Phase region labels
  annotate("text", x = mean(c(x_lo, tp_T)), y = sqrt(tp_P * y_hi), label = "SOLID",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = mean(c(tp_T, cp_T)) + 12, y = cp_P * 5, label = "LIQUID",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = cp_T, y = sqrt(y_lo * tp_P), label = "GAS",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = mean(c(cp_T, x_hi)) + 11, y = cp_P * 8, label = "SUPERCRITICAL\nFLUID",
           color = INK_MUTED, size = 3.8, fontface = "bold", lineheight = 0.9) +
  # Special point annotations
  annotate("text", x = tp_T + 8, y = tp_P * 0.3,
           label = sprintf("Triple Point\n(%.1f K, %.1f atm)", tp_T, tp_P),
           color = INK_SOFT, size = 3.8, hjust = 0, lineheight = 0.9) +
  annotate("text", x = cp_T + 8, y = cp_P * 0.4,
           label = sprintf("Critical Point\n(%.1f K, %.1f atm)", cp_T, cp_P),
           color = INK_SOFT, size = 3.8, hjust = 0, lineheight = 0.9) +
  scale_y_log10(
    limits = c(y_lo, y_hi),
    breaks = 10^seq(-3, 3),
    labels = c("0.001", "0.01", "0.1", "1", "10", "100", "1000")
  ) +
  scale_x_continuous(
    limits = c(x_lo, x_hi),
    breaks = \(lim) seq(ceiling(lim[1] / 50) * 50, lim[2], by = 50)
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, length(groups))) +
  scale_linetype_manual(values = rep_len(c("solid", "solid", "dashed"), length(groups))) +
  labs(title = title_str, x = TEMPERATURE, y = PRESSURE,
       color = BOUNDARY, linetype = BOUNDARY) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,    color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,    color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,  linewidth = 0.5),
    axis.title        = element_text(color = INK,       size = 10),
    axis.text         = element_text(color = INK_SOFT,  size = 8),
    plot.title        = element_text(color = INK,       size = 12, face = "bold",
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,  size = 8),
    legend.title      = element_text(color = INK,       size = 10),
    legend.position   = "right",
    legend.margin     = margin(6, 8, 6, 8),
    plot.margin       = margin(12, 15, 12, 10)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

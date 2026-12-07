#' anyplot.ai
#' phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-08

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens (Imprint palette, theme-adaptive chrome) ------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.12)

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

# Data: CO2 phase diagram; replace this block with your own table, for example df <- read.csv("boundaries.csv", check.names = FALSE)
T_tp <- 216.55  # triple point temperature (K)
P_tp <- 5.18    # triple point pressure (atm)
T_c  <- 304.13  # critical point temperature (K)

# Liquid-gas: Clausius-Clapeyron fit anchored at the triple and critical points
T_lg <- seq(T_tp, T_c, length.out = 100)
P_lg <- exp(10.825 - 1988 / T_lg)

# Solid-gas: sublimation curve, L_sub/R = 25200/8.314 = 3030 K
T_sg <- seq(140, T_tp, length.out = 100)
P_sg <- P_tp * exp(-3030.3 * (1 / T_sg - 1 / T_tp))

# Solid-liquid: near-vertical melting curve, dT/dP = 0.015 K/atm for CO2
P_sl <- seq(P_tp, 2000, length.out = 100)
T_sl <- T_tp + 0.015 * (P_sl - P_tp)

df <- bind_rows(
  tibble(!!TEMPERATURE := T_sl, !!PRESSURE := P_sl, !!BOUNDARY := "Solid-Liquid"),
  tibble(!!TEMPERATURE := T_lg, !!PRESSURE := P_lg, !!BOUNDARY := "Liquid-Gas"),
  tibble(!!TEMPERATURE := T_sg, !!PRESSURE := P_sg, !!BOUNDARY := "Solid-Gas")
)

# Plot: reads only df and the constants above
title_str <- "CO2 Phase Diagram · phase-diagram-pt · r · ggplot2 · anyplot.ai"

df[[BOUNDARY]] <- factor(df[[BOUNDARY]], levels = unique(df[[BOUNDARY]]))
# Triple point: where the first boundary starts (its lowest pressure);
# critical point: the hottest end of any boundary
df_special <- bind_rows(
  df |> filter(.data[[BOUNDARY]] == levels(.data[[BOUNDARY]])[1]) |> slice_min(.data[[PRESSURE]], n = 1),
  df |> slice_max(.data[[TEMPERATURE]], n = 1)
)

p <- ggplot() +
  geom_line(
    data = df,
    aes(x = .data[[TEMPERATURE]], y = .data[[PRESSURE]],
        color = .data[[BOUNDARY]], linetype = .data[[BOUNDARY]]),
    linewidth = 1.2
  ) +
  geom_point(
    data = df_special,
    aes(x = .data[[TEMPERATURE]], y = .data[[PRESSURE]]),
    shape = 21, size = 4.5,
    fill = ELEVATED_BG, color = INK, stroke = 1.5
  ) +
  # Phase region labels, each inside its own area
  annotate("text", x = 170, y = 80,  label = "SOLID",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = 262, y = 300, label = "LIQUID",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = 300, y = 0.45, label = "GAS",
           color = INK_MUTED, size = 4.0, fontface = "bold") +
  annotate("text", x = 370, y = 600, label = "SUPERCRITICAL\nFLUID",
           color = INK_MUTED, size = 3.5, fontface = "bold", lineheight = 0.9) +
  # Special point annotations, placed in open space beside their markers
  annotate("text", x = df_special[[TEMPERATURE]][1] + 8, y = df_special[[PRESSURE]][1] * 0.3,
           label = "Triple Point\n(216.6 K, 5.2 atm)",
           color = INK_SOFT, size = 3.2, hjust = 0, lineheight = 0.9) +
  annotate("text", x = df_special[[TEMPERATURE]][2] + 8, y = df_special[[PRESSURE]][2],
           label = "Critical Point\n(304.1 K, 72.8 atm)",
           color = INK_SOFT, size = 3.2, hjust = 0, lineheight = 0.9) +
  scale_y_log10(
    name   = PRESSURE,
    limits = c(0.001, 2000),
    breaks = c(0.001, 0.01, 0.1, 1, 10, 100, 1000),
    labels = c("0.001", "0.01", "0.1", "1", "10", "100", "1000")
  ) +
  scale_x_continuous(
    name   = TEMPERATURE,
    limits = c(130, 415),
    breaks = seq(150, 400, by = 50)
  ) +
  scale_color_manual(
    values = c(
      "Solid-Liquid" = IMPRINT_PALETTE[1],
      "Liquid-Gas"   = IMPRINT_PALETTE[2],
      "Solid-Gas"    = IMPRINT_PALETTE[3]
    ),
    name = BOUNDARY
  ) +
  scale_linetype_manual(
    values = c(
      "Solid-Liquid" = "solid",
      "Liquid-Gas"   = "solid",
      "Solid-Gas"    = "dashed"
    ),
    name = BOUNDARY
  ) +
  labs(title = title_str) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,    color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,    color = NA),
    panel.grid.major  = element_line(color = GRID_COLOR, linewidth = 0.4),
    panel.grid.minor  = element_line(color = GRID_COLOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,  linewidth = 0.5),
    axis.title        = element_text(color = INK,       size = 10),
    axis.text         = element_text(color = INK_SOFT,  size = 8),
    plot.title        = element_text(color = INK,       size = 12, face = "bold",
                                     margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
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

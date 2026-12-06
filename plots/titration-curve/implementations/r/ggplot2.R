#' anyplot.ai
#' titration-curve: Acid-Base Titration Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-24

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green — titration curve (first series, always)
  "#C475FD",  # 2 lavender    — derivative overlay
  "#4467A3",  # 3 blue
  "#BD8233",  # 4 ochre
  "#AE3030",  # 5 matte red
  "#2ABCCD",  # 6 cyan
  "#954477",  # 7 rose
  "#99B314"   # 8 lime
)

# Constants
PH_LIMITS  <- c(0, 14)  # the full pH scale
ZONE_PH    <- c(4, 10)  # steep-slope transition zone around the equivalence point
DERIV_TOP  <- 12        # the derivative peak is drawn at this pH height, leaving headroom below 14

# Columns: set these to your table's column names
VOLUME <- "Volume of NaOH added (mL)"  # role: volume_ml
PH     <- "pH"                         # role: ph

# Data: replace this block with your own table, for example df <- read.csv("titration.csv", check.names = FALSE)
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
volume_ml <- seq(0, 50, by = 0.25)
mmol_acid <- 0.1 * 25.0
excess    <- mmol_acid - 0.1 * volume_ml
total_vol <- 25.0 + volume_ml
df <- tibble::tibble(
  !!VOLUME := volume_ml,
  !!PH     := ifelse(
    abs(excess) < 1e-9,
    7.0,
    ifelse(excess > 0, -log10(abs(excess) / total_vol), 14 + log10(abs(excess) / total_vol))
  )
)

# Plot: reads only df and the constants above
vol <- df[[VOLUME]]
ph  <- df[[PH]]

# Derivative dpH/dV (forward finite difference; last point NA), scaled onto the pH axis
dphdv     <- c(diff(ph) / diff(vol), NA_real_)
max_dphdv <- max(dphdv, na.rm = TRUE)
df$dphdv_scaled <- dphdv / max_dphdv * DERIV_TOP

# Equivalence point: the steepest point of the curve (central difference)
slope     <- (c(ph[-1], NA) - c(NA, ph[-length(ph)])) / (c(vol[-1], NA) - c(NA, vol[-length(vol)]))
ep_idx    <- which.max(slope)
equiv_vol <- vol[ep_idx]
equiv_ph  <- round(ph[ep_idx], 1)

# Secondary axis breaks in dpH/dV units
sec_breaks <- pretty(c(0, max_dphdv), n = 5)

ph_span   <- diff(PH_LIMITS)
title_str <- "titration-curve · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[VOLUME]])) +
  # Steep-slope transition zone: key region around equivalence
  annotate("rect",
    xmin = -Inf, xmax = Inf,
    ymin = ZONE_PH[1], ymax = ZONE_PH[2],
    fill = IMPRINT_PALETTE[3], alpha = 0.07
  ) +
  # Derivative overlay (scaled to primary axis, dotted)
  geom_line(
    aes(y = dphdv_scaled, color = "dpH/dV", linetype = "dpH/dV"),
    linewidth = 1.0, na.rm = TRUE
  ) +
  # Main titration curve
  geom_line(
    aes(y = .data[[PH]], color = "Titration curve", linetype = "Titration curve"),
    linewidth = 1.5
  ) +
  # Equivalence point: vertical dashed line (stops short of the top so the derivative spike has room)
  annotate("segment",
    x = equiv_vol, xend = equiv_vol,
    y = PH_LIMITS[1], yend = ZONE_PH[2] + 1,
    linetype  = "dashed",
    color     = INK_SOFT,
    linewidth = 0.7
  ) +
  # Equivalence point dot on the curve
  annotate("point",
    x     = equiv_vol,
    y     = equiv_ph,
    shape = 21,
    size  = 3.5,
    fill  = IMPRINT_PALETTE[1],
    color = PAGE_BG
  ) +
  # Equivalence point text annotation
  annotate("text",
    x     = equiv_vol + 0.026 * diff(range(vol)),
    y     = PH_LIMITS[1] + 0.13 * ph_span,
    label = paste0("EP: ", equiv_vol, " mL\npH = ", equiv_ph),
    hjust = 0,
    size  = 3.0,
    color = INK_SOFT
  ) +
  # Transition zone label (right side, in the empty area above the plateau)
  annotate("text",
    x     = min(vol) + 0.8 * diff(range(vol)),
    y     = mean(ZONE_PH),
    label = "Transition\nzone",
    hjust = 0.5,
    size  = 2.8,
    color = IMPRINT_PALETTE[3],
    alpha = 0.75
  ) +
  # Color + linetype scales (merged into single legend)
  scale_color_manual(
    name   = NULL,
    breaks = c("Titration curve", "dpH/dV"),
    values = c("Titration curve" = IMPRINT_PALETTE[1], "dpH/dV" = IMPRINT_PALETTE[2]),
    guide  = guide_legend(override.aes = list(linewidth = c(1.5, 1.0)))
  ) +
  scale_linetype_manual(
    name   = NULL,
    breaks = c("Titration curve", "dpH/dV"),
    values = c("Titration curve" = "solid", "dpH/dV" = "dotted")
  ) +
  # Dual y-axis: pH primary, dpH/dV secondary
  scale_y_continuous(
    name     = PH,
    limits   = PH_LIMITS,
    breaks   = seq(PH_LIMITS[1], PH_LIMITS[2], by = 2),
    expand   = expansion(0, 0),
    sec.axis = sec_axis(
      ~ . * max_dphdv / DERIV_TOP,
      name   = "dpH/dV (pH/mL)",
      breaks = sec_breaks
    )
  ) +
  scale_x_continuous(
    name   = VOLUME,
    limits = range(vol),
    expand = expansion(0.01, 0)
  ) +
  labs(title = title_str) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG,  color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG,  color = NA),
    panel.grid.major.x  = element_blank(),
    panel.grid.major.y  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor    = element_blank(),
    panel.border        = element_blank(),
    axis.title.x        = element_text(color = INK,                size = 10),
    axis.title.y.left   = element_text(color = INK,                size = 10),
    axis.title.y.right  = element_text(color = IMPRINT_PALETTE[2], size = 9),
    axis.text.x         = element_text(color = INK_SOFT,           size = 8),
    axis.text.y.left    = element_text(color = INK_SOFT,           size = 8),
    axis.text.y.right   = element_text(color = IMPRINT_PALETTE[2], size = 7.5),
    axis.line.x         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y         = element_line(color = INK_SOFT, linewidth = 0.4),
    plot.title          = element_text(color = INK, size = 12, face = "bold"),
    legend.background   = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.key.width    = unit(1.5, "cm"),
    legend.position        = "inside",
    legend.position.inside = c(0.08, 0.88),
    legend.justification   = c(0, 1),
    plot.margin         = margin(15, 20, 12, 12)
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

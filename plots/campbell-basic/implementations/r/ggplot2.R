#' anyplot.ai
#' campbell-basic: Campbell Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-27

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- adjustcolor(INK, alpha.f = 0.15)

IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
CRITICAL_COLOR  <- "#AE3030"

# Constants
ENGINE_ORDERS <- c(1, 2, 3)  # excitation lines: frequency = order * speed / 60

# Columns: set these to your table's column names
SPEED          <- "Rotational Speed (RPM)"  # role: speed
MODES          <- c("1st Bending", "1st Torsional", "2nd Bending", "Axial")  # role: frequency_mode_
FREQUENCY      <- "Frequency (Hz)"          # role: extra
ENGINE_ORDER   <- "Engine order"            # role: engine_order
CRITICAL_SPEED <- "Critical speed (RPM)"    # role: critical_speeds

# Data: replace this block with your own table, for example df <- read.csv("modes.csv", check.names = FALSE)
# Natural frequencies (Hz) of four modes with slight gyroscopic speed dependence
speed <- seq(0, 6000, length.out = 100)
df <- tibble::tibble(
  !!SPEED   := speed,
  !!MODES[1] := 30 + 0.001 * speed,
  !!MODES[2] := 52 + 0.0005 * speed,
  !!MODES[3] := 78 - 0.001 * speed,
  !!MODES[4] := 108 - 0.0008 * speed
)

# Plot: reads only df and the constants above
speed_max <- max(df[[SPEED]], na.rm = TRUE)
y_max     <- ceiling(max(unlist(df[MODES]), na.rm = TRUE) * 1.2 / 10) * 10

mode_data <- do.call(rbind, lapply(MODES, function(m) {
  tibble::tibble(
    !!SPEED     := df[[SPEED]],
    !!FREQUENCY := df[[m]],
    mode        = factor(m, levels = MODES)
  )
}))

order_data <- do.call(rbind, lapply(ENGINE_ORDERS, function(n) {
  tibble::tibble(
    !!SPEED        := df[[SPEED]],
    !!FREQUENCY    := n * df[[SPEED]] / 60,
    !!ENGINE_ORDER := paste0(n, "x")
  )
}))

# Critical speeds: each mode is linear in speed (f = a + b*s), so the crossing
# with an engine order line (f = n*s/60) is s = a / (n/60 - b)
critical_rows <- list(tibble::tibble(!!CRITICAL_SPEED := numeric(0), !!FREQUENCY := numeric(0)))
for (n in ENGINE_ORDERS) {
  for (m in MODES) {
    fit    <- coef(lm(df[[m]] ~ df[[SPEED]]))
    s_crit <- unname(fit[1]) / (n / 60 - unname(fit[2]))
    f_crit <- n * s_crit / 60
    if (s_crit > 0 & s_crit <= speed_max & f_crit <= y_max) {
      critical_rows[[length(critical_rows) + 1]] <- tibble::tibble(
        !!CRITICAL_SPEED := s_crit,
        !!FREQUENCY      := f_crit
      )
    }
  }
}
critical_pts <- do.call(rbind, critical_rows)

# Semi-transparent shading bands centered on each critical speed
zone_half <- speed_max * 0.025
zone_data <- tibble::tibble(
  xmin = critical_pts[[CRITICAL_SPEED]] - zone_half,
  xmax = critical_pts[[CRITICAL_SPEED]] + zone_half,
  ymin = 0,
  ymax = y_max
)

# Engine order labels sit above their lines; the 3x label is lifted clear of the Axial mode
label_x <- speed_max * c(0.95, 0.5917, 0.3417)
order_labels <- tibble::tibble(
  !!SPEED        := label_x,
  !!FREQUENCY    := ENGINE_ORDERS * label_x / 60 + y_max * c(0.0308, 0.0769, 0.0769),
  !!ENGINE_ORDER := paste0(ENGINE_ORDERS, "x")
)

# Build plot
p <- ggplot() +
  geom_rect(
    data = zone_data,
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
    fill = CRITICAL_COLOR, alpha = 0.09, inherit.aes = FALSE
  ) +
  geom_line(
    data = order_data,
    aes(x = .data[[SPEED]], y = .data[[FREQUENCY]], group = .data[[ENGINE_ORDER]],
        linetype = "Engine order (1x, 2x, 3x)"),
    color = INK_MUTED, linewidth = 0.7
  ) +
  geom_line(
    data = mode_data,
    aes(x = .data[[SPEED]], y = .data[[FREQUENCY]], color = mode),
    linewidth = 1.2
  ) +
  geom_point(
    data = critical_pts,
    aes(x = .data[[CRITICAL_SPEED]], y = .data[[FREQUENCY]], shape = "Critical Speed"),
    size = 3.5, color = CRITICAL_COLOR
  ) +
  geom_text(
    data = order_labels,
    aes(x = .data[[SPEED]], y = .data[[FREQUENCY]], label = .data[[ENGINE_ORDER]]),
    color = INK_MUTED, size = 3.5, hjust = 0.5, fontface = "italic"
  ) +
  scale_color_manual(
    name   = "Natural Frequency Mode",
    values = setNames(IMPRINT_PALETTE[seq_along(MODES)], MODES)
  ) +
  scale_shape_manual(
    name   = "Resonance",
    values = c("Critical Speed" = 18)
  ) +
  scale_linetype_manual(
    name   = "Excitation",
    values = c("Engine order (1x, 2x, 3x)" = "dashed")
  ) +
  guides(
    colour   = guide_legend(order = 1),
    linetype = guide_legend(order = 2),
    shape    = guide_legend(order = 3)
  ) +
  scale_x_continuous(
    name   = SPEED,
    breaks = scales::breaks_extended(n = 7)
  ) +
  scale_y_continuous(
    name   = FREQUENCY,
    breaks = scales::breaks_extended(n = 7)
  ) +
  coord_cartesian(xlim = c(0, speed_max * 1.0667), ylim = c(0, y_max)) +
  labs(title = "campbell-basic · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.4),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.position   = "right",
    plot.margin       = margin(15, 15, 15, 15)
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

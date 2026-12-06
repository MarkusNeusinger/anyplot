#' anyplot.ai
#' calibration-beer-lambert: Beer-Lambert Calibration Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-03

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID_COLOR  <- adjustcolor(INK, alpha.f = 0.15)

# Imprint categorical palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first series, calibration standards)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red (semantic: unknown sample highlight)
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
CONCENTRATION <- "Concentration (mg/L)"  # role: concentration
ABSORBANCE    <- "Absorbance"            # role: absorbance

# Data: replace this block with your own table, for example df <- read.csv("calibration.csv", check.names = FALSE)
# Iron (II) calibration by the ferrozine colorimetric method (562 nm); Beer-Lambert: A = epsilon * l * C
# The last row is the unknown sample: its concentration is missing, only its absorbance was measured.
set.seed(42)
conc_standards <- c(0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
df <- tibble::tibble(
  !!CONCENTRATION := c(conc_standards, NA),
  !!ABSORBANCE    := c(pmax(0.245 * conc_standards + rnorm(length(conc_standards), sd = 0.006), 0), 0.648)
)

# Plot: reads only df and the constants above
standards <- df[!is.na(df[[CONCENTRATION]]), ]
unknown   <- df[is.na(df[[CONCENTRATION]]), ]

# Linear regression of absorbance on concentration, standards only
fit_data  <- data.frame(x = standards[[CONCENTRATION]], y = standards[[ABSORBANCE]])
lm_fit    <- lm(y ~ x, data = fit_data)
intercept <- coef(lm_fit)[[1]]
slope     <- coef(lm_fit)[[2]]
r_sq      <- summary(lm_fit)$r.squared

# Prediction interval across the fit range, slightly past the last standard
conc_max <- max(standards[[CONCENTRATION]], na.rm = TRUE)
x_grid   <- seq(0, conc_max * 1.1, length.out = 200)
pred_ci  <- predict(lm_fit, newdata = data.frame(x = x_grid), interval = "prediction", level = 0.95)
pred_df <- tibble::tibble(
  !!CONCENTRATION := x_grid,
  fit = pred_ci[, "fit"],
  lwr = pred_ci[, "lwr"],
  upr = pred_ci[, "upr"]
)

# Unknown sample: measured absorbance → concentration read from the fit
unknown_abs  <- unknown[[ABSORBANCE]]
unknown_conc <- (unknown_abs - intercept) / slope
unknown_df   <- tibble::tibble(!!CONCENTRATION := unknown_conc, !!ABSORBANCE := unknown_abs)

y_top <- max(pred_df$upr) * 1.05

eq_text <- sprintf("A = %.4f × C + %.4f\nR² = %.5f", slope, intercept, r_sq)

# Title — font size scaled linearly if longer than the 67-char baseline
plot_title <- "calibration-beer-lambert · r · ggplot2 · anyplot.ai"
title_n    <- nchar(plot_title)
title_size <- if (title_n > 67) round(12 * 67 / title_n) else 12

p <- ggplot(standards, aes(x = .data[[CONCENTRATION]], y = .data[[ABSORBANCE]])) +
  # 95% prediction interval band
  geom_ribbon(
    data        = pred_df,
    aes(x = .data[[CONCENTRATION]], ymin = lwr, ymax = upr),
    inherit.aes = FALSE,
    fill        = IMPRINT_PALETTE[1],
    alpha       = 0.35
  ) +
  # Regression fit line
  geom_line(
    data        = pred_df,
    aes(x = .data[[CONCENTRATION]], y = fit),
    inherit.aes = FALSE,
    color       = IMPRINT_PALETTE[1],
    linewidth   = 1.2
  ) +
  # Unknown sample dashed guide: horizontal (absorbance → y-axis)
  annotate(
    "segment",
    x = 0, xend = unknown_conc,
    y = unknown_abs, yend = unknown_abs,
    linetype  = "dashed",
    color     = IMPRINT_PALETTE[5],
    linewidth = 0.7
  ) +
  # Unknown sample dashed guide: vertical (concentration → x-axis)
  annotate(
    "segment",
    x = unknown_conc, xend = unknown_conc,
    y = 0, yend = unknown_abs,
    linetype  = "dashed",
    color     = IMPRINT_PALETTE[5],
    linewidth = 0.7
  ) +
  # Calibration standard points
  geom_point(
    color = IMPRINT_PALETTE[1],
    size  = 3.5,
    shape = 19
  ) +
  # Unknown sample point (diamond)
  geom_point(
    data  = unknown_df,
    color = IMPRINT_PALETTE[5],
    size  = 4.5,
    shape = 18
  ) +
  # Regression equation + R² annotation box
  annotate(
    "label",
    x             = conc_max * 0.02,
    y             = y_top * 0.82,
    label         = eq_text,
    hjust         = 0,
    vjust         = 1,
    color         = INK,
    fill          = ELEVATED_BG,
    size          = 3.4,
    linewidth     = 0.25,
    label.padding = unit(0.35, "lines"),
    label.r       = unit(0.1, "lines")
  ) +
  # Unknown sample label
  annotate(
    "text",
    x          = unknown_conc + conc_max * 0.05,
    y          = unknown_abs - y_top * 0.06,
    label      = sprintf("Unknown\nC = %.2f mg/L", unknown_conc),
    hjust      = 0,
    vjust      = 1,
    color      = IMPRINT_PALETTE[5],
    size       = 3.0,
    lineheight = 1.1
  ) +
  labs(
    title = plot_title,
    x     = CONCENTRATION,
    y     = ABSORBANCE
  ) +
  scale_x_continuous(
    breaks = scales::breaks_pretty(n = 8),
    expand = expansion(mult = c(0.02, 0.04))
  ) +
  scale_y_continuous(
    breaks = scales::breaks_pretty(n = 6),
    expand = expansion(mult = c(0.01, 0.03))
  ) +
  coord_cartesian(ylim = c(0, y_top)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID_COLOR, linewidth = 0.4),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK,      size = title_size,
                                    hjust = 0, face = "plain"),
    plot.margin      = margin(20, 30, 20, 20, "pt")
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

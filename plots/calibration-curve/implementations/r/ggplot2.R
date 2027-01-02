#' anyplot.ai
#' calibration-curve: Calibration Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
GRID_COLOR  <- scales::alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND       <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
Y_PROB <- c("y_prob")  # role: y_prob
Y_TRUE <- "y_true"  # role: y_true

# Data: replace this block with your own table, for example df <- read.csv("predictions.csv", check.names = FALSE)
# A diagnostic screening model that is systematically underconfident: bagged
# ensembles (e.g. random forests) average many trees, which pulls predicted
# probabilities toward the middle relative to the true underlying risk, so
# observed outcomes end up more extreme than predicted at both ends.
set.seed(42)
n_samples <- 4000
pred_raw <- rbeta(n_samples, 2, 2)
true_risk <- plogis(1.8 * qlogis(pred_raw))
df <- tibble::tibble(
  !!Y_PROB := pred_raw,
  !!Y_TRUE := rbinom(n_samples, 1, true_risk)
)

# Plot: reads only df and the constants above
BINS <- 10
calib <- df |>
  mutate(bin = cut(.data[[Y_PROB]], breaks = seq(0, 1, length.out = BINS + 1), include.lowest = TRUE)) |>
  group_by(bin) |>
  summarise(mean_pred = mean(.data[[Y_PROB]]), frac_pos = mean(.data[[Y_TRUE]]),
            n = n(), .groups = "drop")

brier_score <- mean((df[[Y_PROB]] - df[[Y_TRUE]])^2)
ece <- sum(calib$n / nrow(df) * abs(calib$frac_pos - calib$mean_pred))

plot_title <- "calibration-curve · r · ggplot2 · anyplot.ai"
plot_subtitle <- sprintf("Brier score %.3f · ECE %.3f", brier_score, ece)
# 67-char baseline of the 8in landscape canvas, scaled to the 6in square canvas
title_fontsize <- max(round(12 * min(1, 67 * 6 / 8 / nchar(plot_title))), 8)

p <- ggplot(calib, aes(x = mean_pred, y = frac_pos)) +
  geom_abline(intercept = 0, slope = 1, linetype = "dashed",
              linewidth = 0.7, color = INK, alpha = 0.5) +
  annotate("text", x = 0.82, y = 0.78, label = "Perfect\ncalibration",
           hjust = 0, vjust = 1, size = 9 / ggplot2::.pt, color = INK_SOFT,
           lineheight = 0.95) +
  geom_line(color = BRAND, linewidth = 1.0) +
  geom_point(aes(size = n), color = BRAND, alpha = 0.9) +
  scale_x_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.2), labels = scales::percent) +
  scale_y_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.2), labels = scales::percent) +
  scale_size_continuous(range = c(3, 11), name = "Samples per bin") +
  labs(
    title = plot_title,
    subtitle = plot_subtitle,
    x = "Mean predicted probability",
    y = "Observed fraction of positives"
  ) +
  coord_fixed() +
  theme_minimal(base_size = 8) +
  theme(
    plot.background         = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background        = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major        = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.minor        = element_blank(),
    panel.border            = element_blank(),
    axis.line               = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title              = element_text(color = INK, size = 10),
    axis.text               = element_text(color = INK_SOFT, size = 8),
    axis.ticks              = element_blank(),
    plot.title              = element_text(color = INK, size = title_fontsize, face = "bold"),
    plot.subtitle           = element_text(color = INK_SOFT, size = 9, margin = margin(b = 8)),
    legend.background       = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text             = element_text(color = INK_SOFT, size = 8),
    legend.title            = element_text(color = INK, size = 9),
    legend.key.size         = unit(0.8, "lines"),
    legend.spacing.y        = unit(2, "pt"),
    legend.position         = "inside",
    legend.position.inside  = c(0.98, 0.02),
    legend.justification    = c(1, 0),
    plot.margin             = margin(t = 12, r = 16, b = 8, l = 8)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

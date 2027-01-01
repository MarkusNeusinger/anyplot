#' anyplot.ai
#' learning-curve-basic: Model Learning Curve
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-18

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
METRIC <- "Accuracy"  # the score both curves report

# Columns: set these to your table's column names
TRAIN_SIZE       <- "Training set size"  # role: train_sizes
FOLD             <- "Fold"               # role: fold
TRAIN_SCORE      <- "Training score"    # role: train_scores
VALIDATION_SCORE <- "Validation score"  # role: validation_scores

# Data: replace this block with your own table, for example df <- read.csv("learning_curve.csv", check.names = FALSE)
# Simulated sklearn-style learning_curve() output for a random-forest digit
# classifier: 10 training-set sizes, 8 cross-validation folds each, one row
# per size and fold.
set.seed(42)
train_sizes <- c(80, 160, 240, 360, 480, 600, 760, 900, 1080, 1300)
n_folds <- 8

# Fold noise with an exact mean of 0 and a set spread, so each size has the
# intended mean and band width and no fold can pass 100 %.
fold_noise <- function(n, spread) {
  z <- rnorm(n)
  (z - mean(z)) / sd(z) * spread
}

df <- lapply(train_sizes, function(size) {
  decay <- exp(-(size - 80) / 350)
  train_mean <- 0.970 + 0.015 * exp(-(size - 80) / 400)
  val_mean <- 0.925 - 0.145 * decay

  tibble::tibble(
    !!TRAIN_SIZE       := size,
    !!FOLD             := seq_len(n_folds),
    !!TRAIN_SCORE      := train_mean + fold_noise(n_folds, 0.0025 + 0.0025 * decay),
    !!VALIDATION_SCORE := val_mean + fold_noise(n_folds, 0.015 + 0.025 * decay)
  )
}) |>
  bind_rows()

# Plot: reads only df and the constants above
curve_df <- df |>
  pivot_longer(
    cols = all_of(c(TRAIN_SCORE, VALIDATION_SCORE)),
    names_to = "series",
    values_to = "score"
  ) |>
  group_by(.data[[TRAIN_SIZE]], series) |>
  summarise(mean = mean(score, na.rm = TRUE), sd = sd(score, na.rm = TRUE), .groups = "drop") |>
  mutate(series = factor(series, levels = c(TRAIN_SCORE, VALIDATION_SCORE)))

# Bands exist only where several folds share a size; scores above 1 are not fractions
has_bands <- any(!is.na(curve_df$sd))
is_fraction <- max(curve_df$mean + coalesce(curve_df$sd, 0), na.rm = TRUE) <= 1
y_title <- if (has_bands) paste0(METRIC, " (mean ± 1 SD across folds)") else METRIC

p <- ggplot(curve_df, aes(x = .data[[TRAIN_SIZE]], y = mean, color = series, fill = series)) +
  geom_ribbon(aes(ymin = mean - sd, ymax = mean + sd), alpha = 0.15, color = NA) +
  geom_line(linewidth = 1.0) +
  geom_point(size = 2.5) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(breaks = sort(unique(df[[TRAIN_SIZE]])), labels = scales::comma) +
  scale_y_continuous(labels = if (is_fraction) scales::percent else scales::comma) +
  labs(
    title = "learning-curve-basic · r · ggplot2 · anyplot.ai",
    x = TRAIN_SIZE,
    y = y_title,
    color = NULL,
    fill = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title = element_text(color = INK, size = 10),
    axis.text = element_text(color = INK_SOFT, size = 8),
    axis.ticks = element_blank(),
    plot.title = element_text(color = INK, size = 12),
    legend.position = "top",
    legend.justification = "left",
    legend.text = element_text(color = INK_SOFT, size = 8),
    legend.key = element_blank()
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 8,
  height = 4.5,
  units = "in",
  dpi = 400
)

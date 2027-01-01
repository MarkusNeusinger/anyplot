#' anyplot.ai
#' bar-permutation-importance: Permutation Feature Importance Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: continuous marks ramp (bars on the page), per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
FEATURE    <- "Feature"                  # role: feature
IMPORTANCE <- "Mean importance"          # role: importance_mean
STD        <- "Std across shuffles"      # role: importance_std

# Data: replace this block with your own table, for example df <- read.csv("importance.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!FEATURE := c(
    "Glucose", "Blood Pressure", "Skin Thickness", "Insulin", "BMI",
    "Diabetes Pedigree", "Age", "Pregnancies", "HbA1c", "Waist Circumference",
    "Triglycerides", "HDL Cholesterol", "Physical Activity", "Smoking Status", "Sleep Hours"
  ),
  !!IMPORTANCE := c(
    0.085, 0.062, 0.041, 0.038, 0.127,
    0.045, 0.093, 0.023, 0.018, 0.012,
    0.009, 0.007, 0.005, 0.003, 0.001
  ),
  !!STD := c(
    0.012, 0.008, 0.006, 0.007, 0.015,
    0.006, 0.011, 0.004, 0.003, 0.002,
    0.002, 0.001, 0.001, 0.001, 0.0005
  )
)

# Plot: reads only df and the constants above
anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.line.y        = element_blank(),
    axis.ticks.y       = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "plain"),
    plot.margin        = margin(t = 20, r = 20, b = 20, l = 20),
    legend.position    = "right",
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.margin      = margin(t = 10, r = 10, b = 10, l = 10)
  )

p <- ggplot(df, aes(x = .data[[IMPORTANCE]], y = reorder(.data[[FEATURE]], .data[[IMPORTANCE]]))) +
  geom_col(aes(fill = .data[[IMPORTANCE]]), width = 0.7, color = NA) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.5) +
  # Page-colored halo under the error bar keeps it legible on every fill
  geom_errorbar(
    aes(xmin = .data[[IMPORTANCE]] - .data[[STD]],
        xmax = .data[[IMPORTANCE]] + .data[[STD]]),
    orientation = "y",
    width = 0.36,
    color = PAGE_BG,
    linewidth = 1.1
  ) +
  geom_errorbar(
    aes(xmin = .data[[IMPORTANCE]] - .data[[STD]],
        xmax = .data[[IMPORTANCE]] + .data[[STD]]),
    orientation = "y",
    width = 0.3,
    color = INK,
    linewidth = 0.5
  ) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    labels  = label_number(accuracy = 0.001),
    guide   = guide_colourbar(theme = theme(legend.key.height = unit(1.6, "in")))
  ) +
  labs(
    x = "Permutation Importance (decrease in model score)",
    y = FEATURE,
    fill = "Mean Importance",
    title = "bar-permutation-importance · r · ggplot2 · anyplot.ai"
  ) +
  anyplot_theme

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

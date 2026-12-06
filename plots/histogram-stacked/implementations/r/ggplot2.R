#' anyplot.ai
#' histogram-stacked: Stacked Histogram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# ggplot2 exposes no per-element grid alpha, so blend INK to 15% opacity instead
GRID_COLOR  <- scales::alpha(INK, 0.15)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SCORE  <- "Exam Score"  # role: values
COHORT <- "Cohort"      # role: group

# Data: replace this block with your own table, for example df <- read.csv("scores.csv", check.names = FALSE)
# Exam scores for three cohorts sitting the same test, stacked into shared bins
set.seed(42)
df <- bind_rows(
  tibble::tibble(!!SCORE := rnorm(600, mean = 68, sd = 9), !!COHORT := "Freshman"),
  tibble::tibble(!!SCORE := rnorm(500, mean = 76, sd = 8), !!COHORT := "Sophomore"),
  tibble::tibble(!!SCORE := rnorm(400, mean = 83, sd = 7), !!COHORT := "Senior")
) %>%
  mutate(!!SCORE := pmin(pmax(.data[[SCORE]], 0), 100))

# Plot: reads only df and the constants above
df <- df %>% mutate(!!COHORT := factor(.data[[COHORT]], levels = unique(.data[[COHORT]])))
cohort_levels <- levels(df[[COHORT]])
cohort_means  <- tapply(df[[SCORE]], df[[COHORT]], mean)

p <- ggplot(df, aes(x = .data[[SCORE]], fill = .data[[COHORT]])) +
  geom_histogram(binwidth = 4, boundary = 0, color = PAGE_BG, linewidth = 0.3) +
  # Trace the combined total (stat recomputed across all cohorts, ignoring the
  # fill grouping) so "total = combined frequency" shows as a shape.
  stat_bin(
    data        = df,
    mapping     = aes(x = .data[[SCORE]], y = after_stat(count)),
    inherit.aes = FALSE,
    binwidth    = 4,
    boundary    = 0,
    geom        = "step",
    direction   = "mid",
    color       = INK,
    linewidth   = 0.5
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(expand = expansion(mult = c(0.01, 0.03))) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.1))) +
  labs(
    title = "Exam Scores by Cohort · histogram-stacked · r · ggplot2 · anyplot.ai",
    x = SCORE,
    y = "Number of Students",
    fill = COHORT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x  = element_blank(),
    panel.grid.minor    = element_blank(),
    panel.grid.major.y  = element_line(color = GRID_COLOR, linewidth = 0.3),
    axis.line           = element_line(color = INK_SOFT),
    axis.ticks          = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    plot.title          = element_text(color = INK, size = 12, face = "plain"),
    legend.position      = "top",
    legend.justification = "right",
    legend.background   = element_rect(fill = PAGE_BG, color = NA),
    legend.key           = element_rect(fill = PAGE_BG, color = NA),
    legend.text          = element_text(color = INK_SOFT, size = 8),
    legend.title         = element_text(color = INK, size = 10),
    plot.margin          = margin(t = 10, r = 22, b = 8, l = 8)
  )

# Callout only when the means rise from the first cohort to the last
if (cohort_means[[length(cohort_levels)]] > cohort_means[[1]]) {
  p <- p + annotate(
    "text",
    x        = -Inf,
    y        = Inf,
    label    = sprintf("Scores skew higher across cohorts (%s \u2192 %s)",
                       cohort_levels[1], cohort_levels[length(cohort_levels)]),
    hjust    = -0.02,
    vjust    = 1.6,
    size     = 3.4,
    fontface = "italic",
    color    = INK_SOFT
  )
}

# --- Save ---------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

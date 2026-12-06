#' anyplot.ai
#' boxen-basic: Basic Boxen Plot (Letter-Value Plot)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(dplyr)
library(ragg)
library(tibble)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: quantile levels step from position 1 (green) to position 3 (blue)
IMPRINT_SEQ <- colorRampPalette(c("#009E73", "#4467A3"))

# --- Columns ----------------------------------------------------------------
ENDPOINT <- "Server endpoint"   # role: category
RESPONSE <- "Response time (ms)" # role: value

# Data
# Simulated response times for three server endpoints
set.seed(42)

df <- tibble(
  !!ENDPOINT := rep(c("API Search", "API Users", "API Reports"), each = 3000),
  !!RESPONSE := c(
    c(rnorm(2700, mean = 50, sd = 15), rnorm(300, mean = 200, sd = 50)),
    rnorm(3000, mean = 80, sd = 12),
    c(rnorm(2500, mean = 120, sd = 25), rnorm(500, mean = 400, sd = 80))
  )
) %>%
  mutate(!!RESPONSE := pmax(.data[[RESPONSE]], 10))

# Plot
# Letter values: depth follows the smallest group size (about log2(n) - 3 levels, as in the
# letter-value plot of Hofmann et al.); each level spans a pair of tail
# probabilities, and deeper levels are drawn narrower
LEVEL_NAMES <- c("Quartiles", "Eighths", "Sixteenths", "Thirty-seconds",
                 "Sixty-fourths", "1/128ths", "1/256ths", "1/512ths")
n_levels <- min(floor(log2(min(table(df[[ENDPOINT]]))) - 3), length(LEVEL_NAMES))

LEVELS <- tibble(
  name  = LEVEL_NAMES[seq_len(n_levels)],
  p_low = 0.5^(seq_len(n_levels) + 1),
  width = seq(0.7, 0.14, length.out = n_levels)
) %>%
  mutate(
    p_high = 1 - p_low,
    level  = sprintf("%s (%s-%s%%)", name, signif(100 * p_low, 3), signif(100 * p_high, 4))
  ) %>%
  mutate(level = factor(level, levels = level))

endpoints <- unique(df[[ENDPOINT]])

summaries <- df %>%
  group_by(.data[[ENDPOINT]]) %>%
  summarize(
    median = median(.data[[RESPONSE]], na.rm = TRUE),
    lo_min = quantile(.data[[RESPONSE]], min(LEVELS$p_low), na.rm = TRUE),
    hi_max = quantile(.data[[RESPONSE]], max(LEVELS$p_high), na.rm = TRUE),
    .groups = "drop"
  ) %>%
  mutate(x = match(.data[[ENDPOINT]], endpoints))

boxes <- df %>%
  group_by(.data[[ENDPOINT]]) %>%
  reframe(
    level  = rev(LEVELS$level),
    x_half = rev(LEVELS$width) / 2,
    y_low  = quantile(.data[[RESPONSE]], rev(LEVELS$p_low), na.rm = TRUE),
    y_high = quantile(.data[[RESPONSE]], rev(LEVELS$p_high), na.rm = TRUE)
  ) %>%
  mutate(x = match(.data[[ENDPOINT]], endpoints))

# Observations beyond the deepest letter value
outliers <- df %>%
  left_join(summaries, by = ENDPOINT) %>%
  filter(.data[[RESPONSE]] < lo_min | .data[[RESPONSE]] > hi_max) %>%
  mutate(x = match(.data[[ENDPOINT]], endpoints))

# --- Plot -------------------------------------------------------------------
p <- ggplot() +
  geom_point(
    data = outliers,
    aes(x = x, y = .data[[RESPONSE]]),
    shape = 21, size = 1.3, stroke = 0.4,
    color = INK_SOFT, fill = NA, alpha = 0.6
  ) +
  geom_rect(
    data = boxes,
    aes(xmin = x - x_half, xmax = x + x_half, ymin = y_low, ymax = y_high, fill = level),
    color = PAGE_BG, linewidth = 0.4
  ) +
  geom_segment(
    data = summaries,
    aes(x = x - 0.35, xend = x + 0.35, y = median, yend = median),
    color = INK, linewidth = 0.9
  ) +
  scale_fill_manual(
    name   = "Quantile level",
    values = setNames(IMPRINT_SEQ(nrow(LEVELS)), levels(LEVELS$level)),
    breaks = levels(LEVELS$level)
  ) +
  scale_x_continuous(
    breaks = seq_along(endpoints),
    labels = endpoints,
    limits = c(0.4, length(endpoints) + 0.6)
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.03, 0.05))) +
  labs(
    title = "boxen-basic · r · ggplot2 · anyplot.ai",
    x = ENDPOINT,
    y = RESPONSE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = INK_SOFT, linewidth = 0.15),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    legend.position    = "right",
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.key         = element_blank(),
    plot.margin        = margin(10, 10, 10, 10, "pt")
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

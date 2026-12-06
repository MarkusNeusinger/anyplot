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

# Imprint palette: ordered quantile levels take steps of the sequential marks ramp
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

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
# --- Letter values ----------------------------------------------------------
# Depth k spans tail probabilities 2^-k and 1 - 2^-k; stop near log2(n) - 3 so each
# deepest tail still holds about a dozen observations. Deeper levels are drawn narrower.
DEPTH_NAMES <- c("Quartiles", "Eighths", "Sixteenths", "Thirty-seconds",
                 "Sixty-fourths", "128ths", "256ths")
max_depth <- floor(log2(nrow(df) / length(unique(df[[ENDPOINT]])))) - 3

LEVELS <- tibble(depth = 2:max_depth) %>%
  mutate(
    p_low  = 2^-depth,
    p_high = 1 - p_low,
    label  = sprintf("%s (%s-%s%%)", DEPTH_NAMES[depth - 1],
                     formatC(100 * p_low, format = "g", digits = 3, width = 1),
                     formatC(100 * p_high, format = "g", digits = 4, width = 1)),
    level  = factor(label, levels = rev(label)),
    width  = seq(0.7, 0.1, length.out = n())
  )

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
    level  = LEVELS$level,
    x_half = LEVELS$width / 2,
    y_low  = quantile(.data[[RESPONSE]], LEVELS$p_low, na.rm = TRUE),
    y_high = quantile(.data[[RESPONSE]], LEVELS$p_high, na.rm = TRUE)
  ) %>%
  mutate(x = match(.data[[ENDPOINT]], endpoints))

# Observations beyond the deepest letter value
outliers <- df %>%
  left_join(summaries, by = ENDPOINT) %>%
  filter(.data[[RESPONSE]] < lo_min | .data[[RESPONSE]] > hi_max) %>%
  mutate(x = match(.data[[ENDPOINT]], endpoints))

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
    values = setNames(
      scales::gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(seq(0, 1, length.out = nrow(LEVELS))),
      rev(levels(LEVELS$level))
    ),
    breaks = rev(levels(LEVELS$level))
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

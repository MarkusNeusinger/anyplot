#' anyplot.ai
#' forest-basic: Meta-Analysis Forest Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette — position 1 is ALWAYS the brand green
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
STUDY       <- "Study"                          # role: study
EFFECT_SIZE <- "Odds ratio (stroke, log scale)" # role: effect_size
CI_LOWER    <- "CI lower"                       # role: ci_lower
CI_UPPER    <- "CI upper"                       # role: ci_upper
WEIGHT      <- "Weight (%)"                     # role: weight

# Constants
NULL_EFFECT <- 1   # no effect for a ratio measure
CI_Z        <- 1.96

# Data: RCTs of a novel antihypertensive vs. placebo on stroke risk, odds ratios
# with 95% CIs and inverse-variance weights. Replace with your own table.
set.seed(42)
surname <- c("Bergstrom", "Chen", "Diaz", "Okafor", "Kowalski",
             "Nguyen", "Patel", "Silva", "Haddad", "Kim")
year <- sort(sample(2010:2023, length(surname)))
sample_size <- round(runif(length(surname), 90, 640))
study_se <- 1.6 / sqrt(sample_size)
log_or <- rnorm(length(surname), mean = log(0.72), sd = 0.18)
df <- tibble::tibble(
  !!STUDY       := paste0(surname, " (", year, ")"),
  !!EFFECT_SIZE := exp(log_or),
  !!CI_LOWER    := exp(log_or - CI_Z * study_se),
  !!CI_UPPER    := exp(log_or + CI_Z * study_se),
  !!WEIGHT      := 100 * (1 / study_se^2) / sum(1 / study_se^2)
)

# Plot: reads only df and the constants above
# Pooled estimate — inverse-variance fixed-effect model, from the CIs and weights
log_effect    <- log(df[[EFFECT_SIZE]])
study_se_df   <- (log(df[[CI_UPPER]]) - log(df[[CI_LOWER]])) / (2 * CI_Z)
inv_var       <- 1 / study_se_df^2
pooled_log_or <- sum(log_effect * inv_var, na.rm = TRUE) / sum(inv_var, na.rm = TRUE)
pooled_se     <- sqrt(1 / sum(inv_var, na.rm = TRUE))
pooled_effect <- exp(pooled_log_or)
pooled_lower  <- exp(pooled_log_or - CI_Z * pooled_se)
pooled_upper  <- exp(pooled_log_or + CI_Z * pooled_se)

# Row positions: studies stacked top-down in data order, pooled estimate isolated
# below them with a gap for the diamond + rule.
n_studies <- nrow(df)
df$y_pos <- rev(seq_len(n_studies))
pooled_y <- 0
rule_y   <- (pooled_y + min(df$y_pos)) / 2

whisker_cap    <- 0.15
diamond_half_h <- 0.32

diamond_df <- tibble::tibble(
  x = c(pooled_lower, pooled_effect, pooled_upper, pooled_effect),
  y = c(pooled_y, pooled_y + diamond_half_h, pooled_y, pooled_y - diamond_half_h)
)

# Log-scale ticks at powers of two spanning the data
x_breaks <- 2^seq(floor(log2(min(df[[CI_LOWER]], pooled_lower, na.rm = TRUE))),
                  ceiling(log2(max(df[[CI_UPPER]], pooled_upper, na.rm = TRUE))))

p <- ggplot(df, aes(x = .data[[EFFECT_SIZE]], y = y_pos)) +
  geom_vline(xintercept = NULL_EFFECT, linetype = "dashed", linewidth = 0.5, color = INK_SOFT) +
  geom_hline(yintercept = rule_y, linewidth = 0.3, color = INK_SOFT) +
  geom_segment(aes(x = .data[[CI_LOWER]], xend = .data[[CI_UPPER]], yend = y_pos),
               color = BRAND, linewidth = 0.9) +
  geom_segment(aes(x = .data[[CI_LOWER]], xend = .data[[CI_LOWER]],
                   y = y_pos - whisker_cap, yend = y_pos + whisker_cap),
               color = BRAND, linewidth = 0.9) +
  geom_segment(aes(x = .data[[CI_UPPER]], xend = .data[[CI_UPPER]],
                   y = y_pos - whisker_cap, yend = y_pos + whisker_cap),
               color = BRAND, linewidth = 0.9) +
  geom_point(aes(size = .data[[WEIGHT]]), shape = 15, color = BRAND) +
  geom_segment(data = tibble::tibble(x = pooled_lower, xend = pooled_upper),
               aes(x = x, xend = xend, y = pooled_y, yend = pooled_y),
               inherit.aes = FALSE, color = BRAND, linewidth = 0.9, alpha = 0.35) +
  geom_polygon(data = diamond_df, aes(x = x, y = y),
               inherit.aes = FALSE, fill = BRAND, color = INK) +
  scale_x_log10(breaks = x_breaks,
                labels = scales::label_number(accuracy = 0.01)) +
  scale_y_continuous(
    breaks = c(pooled_y, df$y_pos),
    labels = c("Pooled estimate", df[[STUDY]]),
    expand = expansion(add = c(0.9, 0.9))
  ) +
  scale_size_continuous(range = c(3, 9)) +
  labs(
    title = "forest-basic · r · ggplot2 · anyplot.ai",
    x = EFFECT_SIZE,
    y = NULL,
    size = WEIGHT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_blank(),
    panel.grid.minor.y  = element_blank(),
    panel.grid.minor.x  = element_blank(),
    panel.grid.major.x  = element_line(color = GRID, linewidth = 0.3),
    axis.line.x         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks          = element_blank(),
    axis.title.x        = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    plot.title          = element_text(color = INK, size = 12),
    legend.position     = "right",
    legend.background   = element_blank(),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 10)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

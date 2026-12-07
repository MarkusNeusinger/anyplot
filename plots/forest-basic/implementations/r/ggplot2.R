#' anyplot.ai
#' forest-basic: Meta-Analysis Forest Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Updated: 2026-12-07

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME      <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG    <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK        <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT   <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID       <- alpha(INK, 0.15)

# Imprint palette: position 1 is always the brand green
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Constants
NULL_EFFECT    <- 1     # odds ratio of no effect
WHISKER_CAP    <- 0.15  # half height of the interval end caps, in rows
DIAMOND_HALF_H <- 0.32  # half height of the pooled diamond, in rows
POOLED_LABEL   <- "Pooled estimate"
SEPARATOR_Y    <- 0.55  # rule between the study rows and the pooled row

# Columns: set these to your table's column names
STUDY  <- "Study"                       # role: study
EFFECT <- "Odds ratio"                  # role: effect_size
LOWER  <- "CI lower"                    # role: ci_lower
UPPER  <- "CI upper"                    # role: ci_upper
WEIGHT <- "Weight (%)"                  # role: weight

# Data: RCTs of a novel antihypertensive vs. placebo on stroke risk, odds ratio per study.
# Replace this block with your own table, for example df <- read.csv("studies.csv", check.names = FALSE)
set.seed(42)
surname     <- c("Bergstrom", "Chen", "Diaz", "Okafor", "Kowalski",
                 "Nguyen", "Patel", "Silva", "Haddad", "Kim")
year        <- sort(sample(2010:2023, length(surname)))
sample_size <- round(runif(length(surname), 90, 640))
study_se    <- 1.6 / sqrt(sample_size)
log_or      <- rnorm(length(surname), mean = log(0.72), sd = 0.18)
inv_var     <- 1 / study_se^2
df <- tibble::tibble(
  !!STUDY  := paste0(surname, " (", year, ")"),
  !!EFFECT := exp(log_or),
  !!LOWER  := exp(log_or - 1.96 * study_se),
  !!UPPER  := exp(log_or + 1.96 * study_se),
  !!WEIGHT := 100 * inv_var / sum(inv_var)
)

# Plot: reads only df and the constants above
# Pooled estimate: inverse-variance fixed-effect model (the weights are proportional to 1 / se^2)
w             <- df[[WEIGHT]]
pooled_log_or <- sum(log(df[[EFFECT]]) * w) / sum(w)
pooled_se     <- sqrt(1 / sum(1 / ((log(df[[UPPER]]) - log(df[[LOWER]])) / (2 * 1.96))^2))
pooled_effect <- exp(pooled_log_or)
pooled_lower  <- exp(pooled_log_or - 1.96 * pooled_se)
pooled_upper  <- exp(pooled_log_or + 1.96 * pooled_se)

# Rows: studies top-down in the data's order, the pooled estimate in its own row at 0
df$y_pos <- rev(seq_len(nrow(df)))
diamond_df <- tibble::tibble(
  x = c(pooled_lower, pooled_effect, pooled_upper, pooled_effect),
  y = c(0, DIAMOND_HALF_H, 0, -DIAMOND_HALF_H)
)
x_range <- range(c(df[[LOWER]], df[[UPPER]], pooled_lower, pooled_upper, NULL_EFFECT), na.rm = TRUE)

p <- ggplot(df, aes(x = .data[[EFFECT]], y = y_pos)) +
  geom_vline(xintercept = NULL_EFFECT, linetype = "dashed", linewidth = 0.5, color = INK_SOFT) +
  geom_hline(yintercept = SEPARATOR_Y, linewidth = 0.3, color = INK_SOFT) +
  geom_segment(aes(x = .data[[LOWER]], xend = .data[[UPPER]], yend = y_pos),
               color = BRAND, linewidth = 0.9) +
  geom_segment(aes(x = .data[[LOWER]], xend = .data[[LOWER]],
                   y = y_pos - WHISKER_CAP, yend = y_pos + WHISKER_CAP),
               color = BRAND, linewidth = 0.9) +
  geom_segment(aes(x = .data[[UPPER]], xend = .data[[UPPER]],
                   y = y_pos - WHISKER_CAP, yend = y_pos + WHISKER_CAP),
               color = BRAND, linewidth = 0.9) +
  geom_point(aes(size = .data[[WEIGHT]]), shape = 15, color = BRAND) +
  geom_polygon(data = diamond_df, aes(x = x, y = y),
               inherit.aes = FALSE, fill = BRAND, color = INK) +
  scale_x_log10(breaks = scales::breaks_extended(n = 6),
                labels = scales::label_number(accuracy = 0.01),
                limits = x_range * c(0.97, 1.03)) +
  scale_y_continuous(
    breaks = c(0, df$y_pos),
    labels = c(POOLED_LABEL, df[[STUDY]]),
    expand = expansion(add = c(0.9, 0.9))
  ) +
  scale_size_continuous(range = c(3, 9)) +
  labs(
    title = "forest-basic · r · ggplot2 · anyplot.ai",
    x = "Odds ratio (stroke, log scale)",
    y = NULL,
    size = WEIGHT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_blank(),
    panel.grid.minor    = element_blank(),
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

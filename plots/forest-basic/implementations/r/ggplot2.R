#' anyplot.ai
#' forest-basic: Meta-Analysis Forest Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-07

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
NULL_EFFECT    <- 1     # rate ratio of no effect
Z_CRIT         <- 1.96  # two-sided 95 % interval
WHISKER_CAP    <- 0.15  # half height of the interval end caps, in rows
DIAMOND_HALF_H <- 0.32  # half height of the pooled diamond, in rows
MAX_MARKER     <- 7     # side of the heaviest square in mm, below one row's height
POOLED_LABEL   <- "Pooled (random effects)"
SEPARATOR_Y    <- 0.5   # rule between the study rows and the pooled row
AXIS_BREAKS    <- c(0.25, 0.5, 1, 2)

# Columns: set these to your table's column names
STUDY  <- "Study"                       # role: study
EFFECT <- "Rate ratio"                  # role: effect_size
LOWER  <- "CI lower"                    # role: ci_lower
UPPER  <- "CI upper"                    # role: ci_upper
WEIGHT <- "Weight (%)"                  # role: weight

# Data: invented trials of handwashing promotion vs. no promotion, rate ratio of childhood diarrhea.
# Replace this block with your own table, for example df <- read.csv("studies.csv", check.names = FALSE)
df <- tibble::tibble(
  !!STUDY  := c("Okello 2016", "Mwangi 2017", "Rahman 2017", "Haque 2018", "Castillo 2018",
                "Ndlovu 2019", "Sharma 2019", "Tran 2020", "Abara 2021", "Lindqvist 2022",
                "Banda 2023"),
  !!EFFECT := c(0.42, 0.71, 0.63, 0.85, 0.55, 1.24, 0.78, 0.66, 0.92, 0.74, 0.60),
  !!LOWER  := c(0.24, 0.50, 0.42, 0.58, 0.36, 0.61, 0.60, 0.49, 0.52, 0.55, 0.38),
  !!UPPER  := c(0.73, 1.01, 0.95, 1.25, 0.84, 2.54, 1.01, 0.89, 1.63, 1.00, 0.95)
)

# Plot: reads only df and the constants above
# Random-effects pooling (DerSimonian-Laird) on the log scale; a single study is its own estimate
log_effect <- log(df[[EFFECT]])
study_se   <- (log(df[[UPPER]]) - log(df[[LOWER]])) / (2 * Z_CRIT)
fixed_w    <- 1 / study_se^2
fixed_mean <- sum(fixed_w * log_effect) / sum(fixed_w)
q_stat     <- sum(fixed_w * (log_effect - fixed_mean)^2)
c_scale    <- sum(fixed_w) - sum(fixed_w^2) / sum(fixed_w)
tau2       <- if (nrow(df) > 1) max(0, (q_stat - (nrow(df) - 1)) / c_scale) else 0
re_w       <- 1 / (study_se^2 + tau2)
df[[WEIGHT]]  <- 100 * re_w / sum(re_w)
pooled_log    <- sum(re_w * log_effect) / sum(re_w)
pooled_se     <- sqrt(1 / sum(re_w))
pooled_effect <- exp(pooled_log)
pooled_lower  <- exp(pooled_log - Z_CRIT * pooled_se)
pooled_upper  <- exp(pooled_log + Z_CRIT * pooled_se)

# Rows: studies top-down in the data's order, the pooled estimate in its own row at 0
df$y_pos <- rev(seq_len(nrow(df)))
diamond_df <- tibble::tibble(
  x = c(pooled_lower, pooled_effect, pooled_upper, pooled_effect),
  y = c(0, DIAMOND_HALF_H, 0, -DIAMOND_HALF_H)
)
x_range <- range(c(df[[LOWER]], df[[UPPER]], pooled_lower, pooled_upper, NULL_EFFECT, AXIS_BREAKS),
                 na.rm = TRUE)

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
  scale_x_log10(breaks = AXIS_BREAKS,
                labels = scales::label_number(accuracy = 0.01, drop0trailing = TRUE),
                limits = x_range * c(0.97, 1.03)) +
  scale_y_continuous(
    breaks = c(0, df$y_pos),
    labels = c(POOLED_LABEL, df[[STUDY]]),
    expand = expansion(add = c(0.6, 0.6))
  ) +
  # scale_size_area: marker area, in the plot and in the legend, is proportional to the weight
  scale_size_area(max_size = MAX_MARKER, breaks = scales::breaks_extended(n = 4)) +
  labs(
    title = "Handwashing and Childhood Diarrhea · forest-basic · r · ggplot2 · anyplot.ai",
    x = "Rate ratio of childhood diarrhea (95% CI, log scale)",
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

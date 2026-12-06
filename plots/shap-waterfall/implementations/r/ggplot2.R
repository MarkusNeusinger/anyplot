#' anyplot.ai
#' shap-waterfall: SHAP Waterfall Plot for Feature Attribution
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Semantic exception (Imprint palette): SHAP explainability plots follow the
# domain convention of red = pushes prediction up, blue = pushes it down.
POSITIVE_COLOR <- IMPRINT_PALETTE[5]  # matte red
NEGATIVE_COLOR <- IMPRINT_PALETTE[3]  # blue

# Columns: set these to your table's column names
FEATURE     <- "Feature"                       # role: feature
SHAP_VALUE  <- "SHAP value"                    # role: shap_value
BASE_VALUE  <- "Base value E[f(x)]"            # role: base_value
FINAL_VALUE <- "Prediction f(x)"               # role: final_value

# Data: replace this block with your own table, for example df <- read.csv("shap.csv", check.names = FALSE)
# Credit-scoring model: one applicant's predicted default probability.
# The base value is the mean prediction across the training set; the final
# value is this applicant's prediction (base value + sum of SHAP values).
set.seed(42)
df <- tibble::tibble(
  !!FEATURE := c(
    "Credit Score", "Debt-to-Income Ratio", "Late Payments (12mo)",
    "Employment Length", "Annual Income", "Loan Amount",
    "Credit Utilization", "Age", "Open Credit Accounts", "Home Ownership"
  ),
  !!SHAP_VALUE := c(
    -0.220, 0.150, 0.110, -0.090, -0.070,
    0.060, 0.050, -0.030, -0.020, -0.015
  ),
  !!BASE_VALUE  := 0.35,
  !!FINAL_VALUE := 0.275
)

# Plot: reads only df and the constants above
base_value  <- df[[BASE_VALUE]][1]
final_value <- df[[FINAL_VALUE]][1]

waterfall_df <- df %>%
  arrange(desc(abs(.data[[SHAP_VALUE]]))) %>%
  mutate(
    rank      = row_number(),
    y_pos     = n() - rank + 1,
    cum_end   = base_value + cumsum(.data[[SHAP_VALUE]]),
    cum_start = cum_end - .data[[SHAP_VALUE]],
    xmin_bar  = pmin(cum_start, cum_end),
    xmax_bar  = pmax(cum_start, cum_end),
    sign      = factor(if_else(.data[[SHAP_VALUE]] > 0, "positive", "negative"),
                        levels = c("positive", "negative")),
    label     = sprintf("%+.2f", .data[[SHAP_VALUE]]),
    label_x   = if_else(.data[[SHAP_VALUE]] > 0, xmax_bar + 0.006, xmin_bar - 0.006),
    label_hjust = if_else(.data[[SHAP_VALUE]] > 0, 0, 1)
  )

# A label that would straddle a reference line starts on the far side of it instead
LABEL_SPAN <- 0.026   # approximate width of a value label in axis units
GAP        <- 0.006
for (ref in c(base_value, final_value)) {
  waterfall_df <- waterfall_df %>%
    mutate(label_x = case_when(
      label_hjust == 0 & ref >= label_x - GAP & ref <= label_x + LABEL_SPAN ~ ref + GAP,
      label_hjust == 1 & ref <= label_x + GAP & ref >= label_x - LABEL_SPAN ~ ref - GAP,
      TRUE ~ label_x
    ))
}

n_features <- nrow(waterfall_df)

connector_df <- waterfall_df %>%
  arrange(rank) %>%
  transmute(
    x        = cum_end,
    y_top    = y_pos - 0.35,
    y_bottom = lead(y_pos) + 0.35
  ) %>%
  filter(!is.na(y_bottom))

p <- ggplot() +
  geom_rect(
    data = waterfall_df,
    aes(xmin = xmin_bar, xmax = xmax_bar,
        ymin = y_pos - 0.35, ymax = y_pos + 0.35, fill = sign),
    color = PAGE_BG, linewidth = 0.4
  ) +
  geom_segment(
    data = connector_df,
    aes(x = x, xend = x, y = y_top, yend = y_bottom),
    color = INK_SOFT, linetype = "dotted", linewidth = 0.5
  ) +
  geom_vline(xintercept = base_value, color = INK_SOFT, linetype = "dashed", linewidth = 0.6) +
  geom_vline(xintercept = final_value, color = INK, linetype = "solid", linewidth = 0.8) +
  geom_label(
    data = waterfall_df,
    aes(x = label_x, y = y_pos, label = label, hjust = label_hjust),
    size = 3.2, color = INK, fill = PAGE_BG, linewidth = 0,
    label.padding = unit(0.12, "lines")
  ) +
  annotate(
    "text", x = base_value + 0.004, y = n_features + 0.75,
    label = paste0("Base value  E[f(x)] = ", percent(base_value, accuracy = 0.1)),
    hjust = 0, vjust = 0, color = INK_SOFT, size = 3.0
  ) +
  annotate(
    "text", x = final_value - 0.004, y = min(waterfall_df$y_pos) - 0.7,
    label = paste0("Prediction  f(x) = ", percent(final_value, accuracy = 0.1)),
    hjust = 1, vjust = 1, color = INK, size = 3.2, fontface = "bold"
  ) +
  scale_y_continuous(
    breaks = waterfall_df$y_pos,
    labels = waterfall_df[[FEATURE]],
    expand = expansion(add = c(0.8, 1.3))
  ) +
  scale_x_continuous(
    labels = percent_format(accuracy = 1),
    expand = expansion(mult = c(0.08, 0.24))
  ) +
  scale_fill_manual(
    values = c(positive = POSITIVE_COLOR, negative = NEGATIVE_COLOR),
    labels = c(positive = "Increases risk", negative = "Decreases risk"),
    name   = NULL
  ) +
  labs(
    title = "shap-waterfall · r · ggplot2 · anyplot.ai",
    x     = "Predicted Default Probability",
    y     = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_blank(),
    panel.grid.minor    = element_blank(),
    panel.grid.major.x  = element_line(color = GRID, linewidth = 0.3),
    axis.title.x        = element_text(color = INK, size = 10),
    axis.text.x         = element_text(color = INK_SOFT, size = 8),
    axis.text.y         = element_text(color = INK, size = 9),
    axis.ticks          = element_blank(),
    plot.title          = element_text(color = INK, size = 12),
    legend.position     = "bottom",
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.key          = element_rect(fill = PAGE_BG, color = NA)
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

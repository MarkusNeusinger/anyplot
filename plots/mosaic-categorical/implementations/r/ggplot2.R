#' anyplot.ai
#' mosaic-categorical: Mosaic Plot for Categorical Association Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME          <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG        <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG    <- if (THEME == "light") "#FFFDF6" else "#242420"
INK            <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT       <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
DIV_MID_MARKS  <- if (THEME == "light") "#6B6A63" else "#686762"

# Imprint palette: satisfaction is an ordered scale, so its levels take the
# diverging ramp (good pole green, grey midpoint, bad pole matte red)
IMPRINT_GOOD <- "#009E73"
IMPRINT_BAD  <- "#AE3030"

# Columns: set these to your table's column names
CATEGORY     <- "Product category"       # role: category_1
SATISFACTION <- "Customer satisfaction"  # role: category_2
FREQ         <- "Respondents"            # role: frequency

# Data: product category vs customer satisfaction (retail survey, n = 500);
# replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!CATEGORY     := rep(c("Electronics", "Clothing", "Food", "Books"), each = 3),
  !!SATISFACTION := rep(c("Satisfied", "Neutral", "Unsatisfied"), times = 4),
  !!FREQ         := c(
    80, 50, 20,  # Electronics: n = 150
    60, 55, 25,  # Clothing:    n = 140
    65, 35, 20,  # Food:        n = 120
    70, 15,  5   # Books:       n = 90
  )
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(across(all_of(c(CATEGORY, SATISFACTION)), \(v) factor(v, levels = unique(v))))

# Marginal totals per category determine the column widths
category_totals <- df |>
  group_by(.data[[CATEGORY]]) |>
  summarize(total = sum(.data[[FREQ]], na.rm = TRUE), .groups = "drop") |>
  mutate(
    xmax      = cumsum(total / sum(total)),
    xmin      = lag(xmax, default = 0),
    xmin_plot = xmin + 0.005,
    xmax_plot = xmax - 0.005,
    x_center  = (xmin_plot + xmax_plot) / 2
  )

# Conditional heights within each column
plot_data <- df |>
  left_join(category_totals, by = CATEGORY) |>
  arrange(.data[[CATEGORY]], .data[[SATISFACTION]]) |>
  group_by(.data[[CATEGORY]]) |>
  mutate(
    ymax = cumsum(.data[[FREQ]] / total),
    ymin = lag(ymax, default = 0)
  ) |>
  ungroup()

satisfaction_fill <- setNames(
  colorRampPalette(c(IMPRINT_GOOD, DIV_MID_MARKS, IMPRINT_BAD))(nlevels(df[[SATISFACTION]])),
  levels(df[[SATISFACTION]])
)

p <- ggplot(plot_data) +
  geom_rect(
    aes(
      xmin = xmin_plot, xmax = xmax_plot,
      ymin = ymin + 0.003, ymax = ymax - 0.003,
      fill = .data[[SATISFACTION]]
    ),
    color = PAGE_BG, linewidth = 0.3
  ) +
  scale_fill_manual(values = satisfaction_fill) +
  scale_x_continuous(
    breaks = category_totals$x_center,
    labels = paste0(category_totals[[CATEGORY]], "\n(n = ", category_totals$total, ")"),
    expand = c(0.01, 0.01)
  ) +
  scale_y_continuous(
    labels = percent_format(accuracy = 1),
    expand = c(0.01, 0.01)
  ) +
  labs(
    title = "Customer Satisfaction by Product Category · mosaic-categorical · r · ggplot2 · anyplot.ai",
    x     = paste0(CATEGORY, "  (column width proportional to group size)"),
    y     = "Proportion of Respondents",
    fill  = SATISFACTION
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK,      size = 10, hjust = 0.5),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    plot.margin       = margin(20, 30, 20, 20)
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

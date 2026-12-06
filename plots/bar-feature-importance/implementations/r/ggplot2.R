#' anyplot.ai
#' bar-feature-importance: Feature Importance Bar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID      <- alpha(INK, 0.15)

# Imprint continuous ramp for marks (bars on the page), stops per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
FEATURE    <- "Feature"             # role: feature
IMPORTANCE <- "Feature importance"  # role: importance
STD        <- "Importance std"      # role: std

# Data: replace this block with your own table, for example df <- read.csv("importances.csv", check.names = FALSE)
# Feature importances from a gradient-boosting model predicting loan default
set.seed(42)
features <- c(
  "Credit Score", "Debt-to-Income Ratio", "Annual Income",
  "Loan Amount", "Employment Length", "Payment History",
  "Credit Utilization", "Number of Open Accounts", "Loan Purpose",
  "Home Ownership", "Interest Rate", "Delinquencies (2yr)",
  "Account Age", "Revolving Balance", "Inquiries (6mo)"
)
importance_raw <- sort(rexp(length(features), rate = 3), decreasing = TRUE)
importance <- round(importance_raw / sum(importance_raw), 4)
df <- tibble::tibble(
  !!FEATURE    := features,
  !!IMPORTANCE := importance,
  !!STD        := round(importance * runif(length(features), 0.10, 0.30), 4)
)

# Plot: reads only df and the constants above
df <- df |>
  arrange(.data[[IMPORTANCE]]) |>
  mutate(!!FEATURE := factor(.data[[FEATURE]], levels = .data[[FEATURE]]))

p <- ggplot(df, aes(x = .data[[IMPORTANCE]], y = .data[[FEATURE]], fill = .data[[IMPORTANCE]])) +
  geom_col(width = 0.68) +
  geom_errorbar(
    aes(xmin = .data[[IMPORTANCE]] - .data[[STD]], xmax = .data[[IMPORTANCE]] + .data[[STD]]),
    orientation = "y", width = 0.28, color = PAGE_BG, linewidth = 1.3
  ) +
  geom_errorbar(
    aes(xmin = .data[[IMPORTANCE]] - .data[[STD]], xmax = .data[[IMPORTANCE]] + .data[[STD]]),
    orientation = "y", width = 0.28, color = INK, linewidth = 0.5
  ) +
  geom_text(
    aes(x = .data[[IMPORTANCE]] + .data[[STD]], label = sprintf("%.3f", .data[[IMPORTANCE]])),
    hjust = -0.25, size = 3.0, color = INK, family = "sans"
  ) +
  scale_fill_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values, guide = "none") +
  scale_x_continuous(
    labels = scales::number_format(accuracy = 0.01),
    expand = expansion(mult = c(0, 0.18))
  ) +
  labs(
    title = "bar-feature-importance · r · ggplot2 · anyplot.ai",
    x = IMPORTANCE,
    y = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 8)),
    axis.title.y       = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK_SOFT, size = 9),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, margin = margin(b = 12)),
    plot.margin        = margin(t = 14, r = 20, b = 10, l = 10)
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

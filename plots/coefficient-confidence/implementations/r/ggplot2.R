#' anyplot.ai
#' coefficient-confidence: Coefficient Plot with Confidence Intervals
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT   <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                 "#AE3030", "#2ABCCD", "#954477")

# Columns: set these to your table's column names
VARIABLE    <- "Predictor Variable"      # role: variable
COEFFICIENT <- "Coefficient Estimate"    # role: coefficient
CI_LOWER    <- "CI lower"                # role: ci_lower
CI_UPPER    <- "CI upper"                # role: ci_upper
SIGNIFICANT <- "Statistically Significant"  # role: significant

# Data: replace this block with your own table, for example df <- read.csv("coefficients.csv", check.names = FALSE)
# Simulated housing price regression coefficients with confidence intervals
df <- tibble::tibble(
  !!VARIABLE    := c("Square Footage", "Bedrooms", "Bathrooms", "Neighborhood Crime Rate",
                     "Lot Size", "Garage Spaces", "Distance to School",
                     "Property Tax Rate", "Basement Area", "Year Built"),
  !!COEFFICIENT := c(0.85, 0.42, -0.18, -0.15, 0.28, 0.35, -0.52, -0.08, 0.22, 0.12),
  !!CI_LOWER    := c(0.72, 0.28, -0.35, -0.29, 0.15, 0.21, -0.68, -0.22, 0.08, -0.05),
  !!CI_UPPER    := c(0.98, 0.56, -0.01, -0.01, 0.41, 0.49, -0.36, 0.06, 0.36, 0.29),
  !!SIGNIFICANT := c(TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, TRUE, FALSE, TRUE, FALSE)
)

# Plot: reads only df and the constants above
# Order by coefficient magnitude (largest effect at the bottom)
df <- df |>
  arrange(desc(abs(.data[[COEFFICIENT]]))) |>
  mutate(!!VARIABLE := factor(.data[[VARIABLE]], levels = .data[[VARIABLE]]))

p <- ggplot(df, aes(x = .data[[COEFFICIENT]], y = .data[[VARIABLE]],
                    color = .data[[SIGNIFICANT]], fill = .data[[SIGNIFICANT]])) +
  # Reference line at zero
  geom_vline(xintercept = 0, linetype = "solid", color = INK_SOFT,
             linewidth = 0.4, alpha = 0.7) +
  # Confidence interval error bars
  geom_errorbar(aes(xmin = .data[[CI_LOWER]], xmax = .data[[CI_UPPER]]), orientation = "y",
                width = 0.3, linewidth = 0.7, alpha = 0.8) +
  # Coefficient points
  geom_point(size = 3, alpha = 0.9) +
  # Color scale: significant vs non-significant
  scale_color_manual(
    values = c("TRUE" = IMPRINT[1], "FALSE" = INK_SOFT),
    labels = c("TRUE" = "Yes", "FALSE" = "No")
  ) +
  scale_fill_manual(
    values = c("TRUE" = IMPRINT[1], "FALSE" = INK_SOFT),
    labels = c("TRUE" = "Yes", "FALSE" = "No")
  ) +
  labs(
    title = "coefficient-confidence · r · ggplot2 · anyplot.ai",
    x = COEFFICIENT,
    y = VARIABLE,
    color = SIGNIFICANT,
    fill = SIGNIFICANT
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = INK, linewidth = 0.1),
    panel.grid.minor = element_blank(),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.text.y      = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = 12, face = "plain"),
    legend.position  = "bottom",
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text      = element_text(color = INK_SOFT, size = 8),
    legend.title     = element_text(color = INK, size = 10)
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

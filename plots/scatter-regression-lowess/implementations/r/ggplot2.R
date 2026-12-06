#' anyplot.ai
#' scatter-regression-lowess: Scatter Plot with LOWESS Regression
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
GRID_MINOR  <- alpha(INK, 0.05)  # INK at 5 %
# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
TEMPERATURE <- "Incubation Temperature (°C)"    # role: x
ACTIVITY    <- "Enzyme Activity (% of maximum)"  # role: y

# Data: replace this block with your own table, for example df <- read.csv("enzyme.csv", check.names = FALSE)
# Enzyme activity rises as the enzyme warms toward its optimum, then collapses
# once heat denatures the protein: the non-monotonic shape LOWESS is built for.
set.seed(42)
n <- 220
temperature_c <- runif(n, 10, 70)
true_activity <- 100 * exp(-((temperature_c - 42)^2) / (2 * 11^2))
df <- tibble::tibble(
  !!TEMPERATURE := temperature_c,
  !!ACTIVITY    := pmax(0, true_activity + rnorm(n, mean = 0, sd = 9))
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[TEMPERATURE]], y = .data[[ACTIVITY]])) +
  geom_point(color = IMPRINT_PALETTE[1], size = 2.5, alpha = 0.55) +
  geom_smooth(
    method = "loess", span = 0.4, se = TRUE,
    color = IMPRINT_PALETTE[2], fill = IMPRINT_PALETTE[2],
    linewidth = 1.1, alpha = 0.18
  ) +
  labs(
    title = "scatter-regression-lowess · r · ggplot2 · anyplot.ai",
    x = TEMPERATURE,
    y = ACTIVITY
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line.x.bottom = element_line(color = INK_SOFT),
    axis.line.x.top    = element_blank(),
    axis.line.y.left   = element_line(color = INK_SOFT),
    axis.line.y.right  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12)
  )

# --- Save --------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

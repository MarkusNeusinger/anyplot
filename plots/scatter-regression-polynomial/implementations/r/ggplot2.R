#' anyplot.ai
#' scatter-regression-polynomial: Scatter Plot with Polynomial Regression
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette — 8 hues, theme-independent
IMPRINT_PALETTE <- c(
  "#009E73", # 1 — brand green (first series)
  "#C475FD", # 2 — lavender
  "#4467A3", # 3 — blue (fitted curve)
  "#BD8233", # 4 — ochre
  "#AE3030", # 5 — matte red
  "#2ABCCD", # 6 — cyan
  "#954477", # 7 — rose
  "#99B314"  # 8 — lime
)

# Columns: set these to your table's column names
FERTILIZER <- "Nitrogen Fertilizer (kg/ha)"  # role: x
YIELD      <- "Corn Yield (t/ha)"            # role: y

# Data: replace this block with your own table, for example df <- read.csv("yield.csv", check.names = FALSE)
# Nitrogen applied to a corn field vs. resulting yield: diminishing returns,
# yield climbs, plateaus and declines under over-fertilization.
set.seed(42)
n <- 120
fertilizer <- runif(n, min = 0, max = 300)
noise <- rnorm(n, mean = 0, sd = 0.8)
df <- tibble::tibble(
  !!FERTILIZER := fertilizer,
  !!YIELD      := -0.00018 * fertilizer^2 + 0.075 * fertilizer + 2.5 + noise
)

# Plot: reads only df and the constants above
# Degree-2 fit for the reported R² and equation
poly_fit <- lm(df[[YIELD]] ~ poly(df[[FERTILIZER]], 2, raw = TRUE))
coefs <- coef(poly_fit)
annotation_label <- paste0(
  sprintf("y = %.5fx² + %.3fx + %.2f", coefs[3], coefs[2], coefs[1]),
  "\n",
  sprintf("R² = %.3f", summary(poly_fit)$r.squared)
)
ann_x <- min(df[[FERTILIZER]]) + 0.03 * diff(range(df[[FERTILIZER]]))
ann_y <- max(df[[YIELD]]) - 0.02 * diff(range(df[[YIELD]]))

title_text <- "Corn Yield vs. Nitrogen Fertilizer · scatter-regression-polynomial · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[FERTILIZER]], y = .data[[YIELD]])) +
  geom_smooth(
    method = "lm",
    formula = y ~ poly(x, 2, raw = TRUE),
    se = TRUE,
    color = IMPRINT_PALETTE[3],
    fill = IMPRINT_PALETTE[3],
    alpha = 0.18,
    linewidth = 1.2
  ) +
  geom_point(color = IMPRINT_PALETTE[1], size = 2.5, alpha = 0.65) +
  annotate(
    "text",
    x = ann_x, y = ann_y,
    label = annotation_label,
    hjust = 0, vjust = 1,
    size = 3.2, lineheight = 1.15,
    color = INK
  ) +
  labs(title = title_text, x = FERTILIZER, y = YIELD) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 9, face = "bold"),
    plot.margin       = margin(t = 12, r = 20, b = 10, l = 10)
  )

# Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

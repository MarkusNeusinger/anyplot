#' anyplot.ai
#' residual-plot: Residual Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
RULE        <- scales::alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
OUTLIER_SD <- 2  # residuals beyond this many standard deviations count as outliers

# Columns: set these to your table's column names
Y_TRUE <- "Observed sale price ($)"  # role: y_true
Y_PRED <- "Fitted sale price ($)"    # role: y_pred

# Data: replace this block with your own table, for example df <- read.csv("predictions.csv", check.names = FALSE)
set.seed(42)
n <- 220
square_footage <- runif(n, 800, 4200)
noise_scale <- 6000 + square_footage * 12
sale_price <- 45000 + 95 * square_footage + 0.018 * square_footage^2 +
  rnorm(n, mean = 0, sd = noise_scale)
linear_fit <- lm(sale_price ~ square_footage)
df <- tibble::tibble(
  !!Y_TRUE := sale_price,
  !!Y_PRED := unname(fitted(linear_fit))
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(
    residual = .data[[Y_TRUE]] - .data[[Y_PRED]],
    status   = factor(if_else(abs(residual) > OUTLIER_SD * sd(residual), "Outlier (>2σ)", "Normal"),
                      levels = c("Normal", "Outlier (>2σ)"))
  )
band_width <- OUTLIER_SD * sd(df$residual)

p <- ggplot(df, aes(x = .data[[Y_PRED]], y = residual)) +
  geom_hline(yintercept = c(-band_width, band_width),
             linetype = "dashed", linewidth = 0.5, color = INK_SOFT) +
  geom_hline(yintercept = 0, linewidth = 0.8, color = INK) +
  geom_smooth(method = "loess", formula = y ~ x, se = FALSE,
              color = IMPRINT_PALETTE[3], linewidth = 1.0) +
  geom_point(aes(color = status, shape = status), size = 2.5, alpha = 0.75) +
  scale_color_manual(values = c("Normal" = IMPRINT_PALETTE[1],
                                "Outlier (>2σ)" = IMPRINT_PALETTE[5])) +
  scale_shape_manual(values = c("Normal" = 16, "Outlier (>2σ)" = 17)) +
  labs(
    title  = "residual-plot · r · ggplot2 · anyplot.ai",
    x      = Y_PRED,
    y      = "Residual ($)",
    color  = NULL,
    shape  = NULL
  ) +
  scale_x_continuous(labels = scales::dollar_format(scale = 1e-3, suffix = "k")) +
  scale_y_continuous(labels = scales::dollar_format(scale = 1e-3, suffix = "k")) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = RULE, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    legend.position   = "top",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key        = element_blank()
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

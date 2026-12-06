#' anyplot.ai
#' histogram-density: Density Histogram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
HEIGHT <- "Height (cm)"  # role: values

# Data: replace this block with your own table, for example df <- read.csv("heights.csv", check.names = FALSE)
# Simulated adult height sample (cm), a near-normal continuous measurement.
set.seed(42)
df <- tibble::tibble(
  !!HEIGHT := rnorm(800, mean = 175, sd = 7)
)

# Plot: reads only df and the constants above
fit_mean <- mean(df[[HEIGHT]], na.rm = TRUE)
fit_sd   <- sd(df[[HEIGHT]], na.rm = TRUE)
x_range  <- range(df[[HEIGHT]], na.rm = TRUE)
pdf_curve <- tibble::tibble(
  x = seq(x_range[1], x_range[2], length.out = 200),
  y = dnorm(x, mean = fit_mean, sd = fit_sd)
)

p <- ggplot(df, aes(x = .data[[HEIGHT]])) +
  geom_histogram(
    aes(y = after_stat(density)),
    bins = 30,
    fill = IMPRINT_PALETTE[1],
    color = PAGE_BG,
    linewidth = 0.3,
    alpha = 0.9
  ) +
  geom_line(
    data = pdf_curve,
    aes(x = x, y = y, color = "Normal density"),
    linewidth = 1.2
  ) +
  scale_color_manual(values = IMPRINT_PALETTE[2], name = NULL) +
  labs(
    title = "histogram-density · r · ggplot2 · anyplot.ai",
    x = HEIGHT,
    y = "Density"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    legend.position        = "inside",
    legend.position.inside = c(0.86, 0.88),
    legend.background  = element_blank(),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.key         = element_blank()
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

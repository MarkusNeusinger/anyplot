#' anyplot.ai
#' histogram-kde: Histogram with KDE Overlay
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-05

library(ggplot2)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DAILY_RETURN <- "Daily Return (%)"  # role: values

# Data: replace this block with your own table, for example df <- read.csv("returns.csv", check.names = FALSE)
# Daily returns of a hypothetical equity index (%) — a Student-t generator
# gives the fat tails and mild negative skew typical of real return series,
# which the histogram bins obscure but the KDE curve reveals cleanly.
set.seed(42)
n_days <- 700
df <- tibble::tibble(
  !!DAILY_RETURN := rt(n_days, df = 6) * 0.7 - 0.04 * rchisq(n_days, df = 2)
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[DAILY_RETURN]])) +
  geom_histogram(
    aes(y = after_stat(density), fill = "Observed frequency"),
    bins = 40, boundary = 0, color = PAGE_BG, linewidth = 0.2, alpha = 0.5, key_glyph = "rect", show.legend = c(fill = TRUE, colour = FALSE)
  ) +
  geom_density(
    aes(color = "KDE estimate"),
    linewidth = 1.3, adjust = 1.1, key_glyph = "path", show.legend = c(colour = TRUE, fill = FALSE)
  ) +
  scale_fill_manual(name = NULL, values = c("Observed frequency" = IMPRINT_PALETTE[1])) +
  scale_color_manual(name = NULL, values = c("KDE estimate" = IMPRINT_PALETTE[2])) +
  labs(
    title = "histogram-kde · r · ggplot2 · anyplot.ai",
    x = DAILY_RETURN,
    y = "Density"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor.x = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor.y = element_blank(),
    axis.title              = element_text(color = INK, size = 10),
    axis.text               = element_text(color = INK_SOFT, size = 8),
    axis.line               = element_line(color = INK_SOFT),
    plot.title               = element_text(color = INK, size = 12, face = "bold"),
    legend.position          = "inside",
    legend.position.inside   = c(0.86, 0.86),
    legend.background        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text              = element_text(color = INK_SOFT, size = 8),
    legend.title             = element_blank(),
    legend.key               = element_rect(fill = ELEVATED_BG, color = NA)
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

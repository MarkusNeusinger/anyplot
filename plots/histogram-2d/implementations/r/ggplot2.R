#' anyplot.ai
#' histogram-2d: 2D Histogram Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(tibble)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp (fields: coloured cells fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
EQUITY <- "Equity Daily Return (%)"  # role: x
BOND   <- "Bond Daily Return (%)"    # role: y

# Data: replace this block with your own table, for example df <- read.csv("returns.csv", check.names = FALSE)
set.seed(42)
n <- 20000
equity_returns <- rnorm(n, mean = 0.05, sd = 1.2)
bond_returns <- 0.35 * equity_returns + rnorm(n, mean = 0.02, sd = 0.5)
df <- tibble::tibble(
  !!EQUITY := equity_returns,
  !!BOND   := bond_returns
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[EQUITY]], y = .data[[BOND]])) +
  geom_bin2d(bins = 20) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values = SEQ_FIELDS$values,
    name = "Count (sqrt scale)",
    transform = "sqrt",
    breaks = c(25, 100, 200, 400, 600),
    labels = scales::label_comma()
  ) +
  labs(
    title = "histogram-2d · r · ggplot2 · anyplot.ai",
    x = EQUITY,
    y = BOND
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK, size = 12),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.height = unit(0.35, "in")
  )

# --- Save ----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

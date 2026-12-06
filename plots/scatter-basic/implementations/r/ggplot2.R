#' anyplot.ai
#' scatter-basic: Basic Scatter Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-06-25

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Approximate RULE (15% opacity INK blended over PAGE_BG) — ggplot2 lacks rgba
GRID_LINE   <- if (THEME == "light") "#D8D7D0" else "#3A3A36"

# Imprint palette — canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SPEND   <- "Marketing Spend ($K)"    # role: x
REVENUE <- "Quarterly Revenue ($K)"  # role: y

# Data: replace this block with your own table, for example df <- read.csv("campaigns.csv", check.names = FALSE)
set.seed(42)
n       <- 200
spend   <- runif(n, 5, 150)
revenue <- pmax(3.5 * spend + 80 + rnorm(n, 0, 150), 10)
df <- tibble::tibble(
  !!SPEND   := spend,
  !!REVENUE := revenue
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[SPEND]], y = .data[[REVENUE]])) +
  geom_point(
    color = IMPRINT_PALETTE[1],
    size  = 2.5,
    alpha = 0.7,
    shape = 16
  ) +
  labs(
    title = "scatter-basic · r · ggplot2 · anyplot.ai",
    x     = SPEND,
    y     = REVENUE
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.border     = element_blank(),
    panel.grid.major = element_line(color = GRID_LINE, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.ticks       = element_blank(),
    plot.title       = element_text(color = INK,      size = 12,
                                    face = "bold", margin = margin(b = 12)),
    plot.margin      = margin(20, 20, 20, 20)
  )

# Save — 3200×1800 px (landscape 16:9)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

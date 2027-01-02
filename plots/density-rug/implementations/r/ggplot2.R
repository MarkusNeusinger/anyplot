#' anyplot.ai
#' density-rug: Density Plot with Rug Marks
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME           <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG         <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK             <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT        <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID            <- alpha(INK, 0.15)
GRID_MINOR      <- alpha(INK, 0.05)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
RESPONSE_TIME <- "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df <- read.csv("times.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!RESPONSE_TIME := c(
    rnorm(45, mean = 150, sd = 30),
    rnorm(35, mean = 250, sd = 40)
  )
)

# Plot: reads only df and the constants above
# Smoothing width; the x range reaches three widths past the outermost
# observations so the density tails run out to zero instead of being cut off
BANDWIDTH <- 20
x_range <- range(df[[RESPONSE_TIME]], na.rm = TRUE) + c(-3, 3) * BANDWIDTH

p <-ggplot(df, aes(x = .data[[RESPONSE_TIME]])) +
  geom_density(
    fill = IMPRINT_PALETTE[1],
    color = IMPRINT_PALETTE[1],
    alpha = 0.35,
    linewidth = 1.1,
    bw = BANDWIDTH
  ) +
  geom_rug(
    color = IMPRINT_PALETTE[1],
    alpha = 0.7,
    linewidth = 0.5,
    length = unit(0.035, "npc")
  ) +
  labs(
    title = "density-rug · r · ggplot2 · anyplot.ai",
    x = RESPONSE_TIME,
    y = "Density"
  ) +
  scale_x_continuous(
    limits = x_range,
    breaks = scales::breaks_width(50),
    expand = expansion(mult = 0.01)
  ) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.08))) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT),
    axis.ticks       = element_line(color = INK_SOFT),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = 12)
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

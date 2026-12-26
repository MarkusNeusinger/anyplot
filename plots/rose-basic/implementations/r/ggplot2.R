#' anyplot.ai
#' rose-basic: Basic Rose Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
DIRECTION <- "Direction"        # role: category
SEGMENTS  <- "Street segments"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("streets.csv", check.names = FALSE)
# Street segments of an invented grid town, each segment counted in both directions,
# so opposite compass directions carry equal counts.
df <- tibble::tibble(
  !!DIRECTION := c("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                   "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"),
  !!SEGMENTS  := c(390, 60, 90, 30, 450, 50, 80, 50,
                   390, 60, 90, 30, 450, 50, 80, 50)
)

# Plot: reads only df and the constants above
n_dir <- nrow(df)
df$pos <- seq_len(n_dir)

# Half a wedge of rotation centers the first category at 12 o'clock instead of its edge.
start_offset <- -(2 * pi / n_dir) / 2

ring_breaks <- seq(100, 500, by = 100)
rings <- data.frame(y = ring_breaks, x = n_dir / 4 - 0.35)  # between NE and ENE (their shared edge)

title_text <- "Street Directions in a Grid Town · rose-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- if (nchar(title_text) > 67) round(12 * 67 / nchar(title_text)) else 12

p <- ggplot(df, aes(x = pos, y = .data[[SEGMENTS]])) +
  geom_col(fill = BRAND, color = PAGE_BG, linewidth = 0.4, width = 1) +
  geom_label(
    data = rings, aes(x = x, y = y, label = y), inherit.aes = FALSE,
    fill = PAGE_BG, color = INK_SOFT, size = 2.8, linewidth = 0,
    border.colour = NA, label.padding = unit(0.12, "lines")
  ) +
  coord_polar(theta = "x", start = start_offset) +
  scale_x_continuous(limits = c(0.5, n_dir + 0.5), breaks = df$pos, labels = df[[DIRECTION]], expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 500), breaks = ring_breaks, expand = c(0, 0)) +
  labs(title = title_text, subtitle = "Street segments per compass direction, each counted both ways",
       x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major   = element_line(color = scales::alpha(INK, 0.15), linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    axis.title         = element_blank(),
    axis.text.x        = element_text(color = INK, size = 10, face = "bold"),
    axis.text.y        = element_blank(),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = title_fontsize, hjust = 0.5, margin = margin(b = 4)),
    plot.subtitle      = element_text(color = INK_SOFT, size = 10, hjust = 0.5, margin = margin(b = -10)),
    plot.margin        = margin(t = 8, r = 38.5, b = 0, l = 38.5)
  )

# --- Save ---------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

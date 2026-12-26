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
# Street segments of an invented grid town, counted per compass direction.
# Every segment is counted both ways, so opposite directions carry equal counts.
half_counts <- c(392, 58, 34, 52, 446, 88, 56, 74)
df <- tibble::tibble(
  !!DIRECTION := c("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                   "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"),
  !!SEGMENTS  := rep(half_counts, times = 2)
)

# Plot: reads only df and the constants above
# A character column sorts alphabetically; keep the data's order around the circle.
df[[DIRECTION]] <- factor(df[[DIRECTION]], levels = unique(df[[DIRECTION]]))

# Half a wedge of rotation centers the first category at 12 o'clock instead of its edge.
n_cat <- nrow(df)
start_offset <- -pi / n_cat

# Five rings; the outermost one is the end of the scale, so no extra circle is drawn.
ring_step  <- 100
ring_max   <- ceiling(max(df[[SEGMENTS]], na.rm = TRUE) / ring_step) * ring_step
ring_vals  <- seq(ring_step, ring_max, by = ring_step)
# Ring labels sit halfway between the third and fourth category (NE and ENE for 16 directions)
label_pos  <- n_cat * 3.5 / 16
rings <- tibble::tibble(x = label_pos, y = ring_vals, label = ring_vals)

title_text <- "Street Directions in a Grid Town · rose-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- if (nchar(title_text) > 67) round(12 * 67 / nchar(title_text)) else 12

p <- ggplot(df, aes(x = .data[[DIRECTION]], y = .data[[SEGMENTS]])) +
  geom_col(fill = BRAND, color = PAGE_BG, linewidth = 0.4, width = 1) +
  geom_label(
    data = rings, aes(x = x, y = y, label = label), inherit.aes = FALSE,
    fill = PAGE_BG, colour = INK_SOFT, size = 3.2, linewidth = 0,
    label.padding = unit(0.12, "lines")
  ) +
  coord_radial(start = start_offset, end = start_offset + 2 * pi, expand = FALSE, clip = "off") +
  scale_y_continuous(limits = c(0, ring_max), breaks = ring_vals, expand = c(0, 0)) +
  labs(title = title_text,
       subtitle = "Street segments per compass direction, each counted both ways",
       x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = scales::alpha(INK, 0.18), linewidth = 0.4),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.text.x        = element_text(color = INK, size = 9, face = "bold", margin = margin(t = 2, r = 2, b = 2, l = 2)),
    axis.text.y        = element_blank(),
    axis.text.r        = element_blank(),
    axis.ticks         = element_blank(),
    axis.line          = element_blank(),
    plot.title         = element_text(color = INK, size = title_fontsize, hjust = 0.5, margin = margin(b = 4)),
    plot.subtitle      = element_text(color = INK_SOFT, size = 10, hjust = 0.5, margin = margin(b = 8)),
    plot.margin        = margin(t = 6, r = 4, b = 2, l = 4)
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

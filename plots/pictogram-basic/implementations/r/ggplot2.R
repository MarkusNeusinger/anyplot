#' anyplot.ai
#' pictogram-basic: Pictogram Chart (Isotype Visualization)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
FRUIT      <- "Fruit"                       # role: category
PRODUCTION <- "Production (thousand tons)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("fruit.csv", check.names = FALSE)
df <- tibble::tibble(
  !!FRUIT      := c("Apples", "Grapes", "Oranges", "Mangoes", "Strawberries"),
  !!PRODUCTION := c(38, 31, 24, 19, 12)
)

# Plot: reads only df and the constants above
# A row without a value has no icons to draw
df <- df[!is.na(df[[PRODUCTION]]), ]
n_rows <- nrow(df)
unit_raw <- max(df[[PRODUCTION]], na.rm = TRUE) / 8
unit_mag <- 10^floor(log10(unit_raw))
steps    <- c(1, 2, 5, 10) * unit_mag
ICON_UNIT <- steps[which(steps >= unit_raw - 1e-9)[1]]  # 1 icon = a round number of units, at most 8 icons per row
n_max <- ceiling(max(df[[PRODUCTION]], na.rm = TRUE) / ICON_UNIT)

# Imprint colors in descending value order (highest -> brand green)
rank_order <- order(df[[PRODUCTION]], decreasing = TRUE)
color_map <- setNames(IMPRINT_PALETTE[seq_len(n_rows)], df[[FRUIT]][rank_order])

# Row position: highest value on top
row_y <- setNames(rank(df[[PRODUCTION]], ties.method = "first"), df[[FRUIT]])

# Icon geometry: a circle of radius ICON_R per slot; a filled icon is the disc cut at x_cut,
# so a fractional remainder fills only that share of the icon's width
ICON_R <- 0.36
theta  <- seq(0, 2 * pi, length.out = 73)
slot_disc <- function(cx, cy, x_cut, id) {
  data.frame(
    id = id, category = names(row_y)[match(cy, row_y)],
    x = pmin(cx + ICON_R * cos(theta), x_cut),
    y = cy + ICON_R * sin(theta)
  )
}

slots <- expand.grid(i = seq_len(n_rows), col = seq_len(n_max))
slots$value <- df[[PRODUCTION]][slots$i]
slots$cy    <- row_y[df[[FRUIT]][slots$i]]
slots$share <- pmin(pmax(slots$value / ICON_UNIT - (slots$col - 1), 0), 1)
slots$id    <- seq_len(nrow(slots))

rings <- do.call(rbind, lapply(seq_len(nrow(slots)), function(k)
  with(slots[k, ], slot_disc(col, cy, col + ICON_R, id))))
fills <- slots[slots$share > 0.05, ]
fills <- do.call(rbind, lapply(seq_len(nrow(fills)), function(k)
  with(fills[k, ], slot_disc(col, cy, col - ICON_R + 2 * ICON_R * share, id))))

# Value labels: exact totals right of the last icon column
label_df <- data.frame(
  y     = row_y[df[[FRUIT]]],
  x_pos = n_max + 0.75,
  label = paste0(df[[PRODUCTION]], " kt")
)

p <- ggplot() +
  # Empty slot outlines: a full-length track for every row
  geom_polygon(
    data = rings, aes(x = x, y = y, group = id),
    fill = NA, color = INK_MUTED, linewidth = 0.25
  ) +
  # Filled icons, the last one cut in proportion to the fraction
  geom_polygon(
    data = fills, aes(x = x, y = y, group = id, fill = category),
    color = NA
  ) +
  geom_text(
    data = label_df, aes(x = x_pos, y = y, label = label),
    hjust = 0, color = INK_SOFT, size = 3.5
  ) +
  scale_fill_manual(values = color_map) +
  scale_x_continuous(
    limits = c(0.4, n_max + 2),
    expand = expansion(mult = 0)
  ) +
  scale_y_continuous(
    breaks = unname(row_y), labels = names(row_y),
    expand = expansion(add = 0.5)
  ) +
  coord_fixed() +
  labs(
    title   = "pictogram-basic · r · ggplot2 · anyplot.ai",
    caption = paste0("Each ● represents ", ICON_UNIT, " thousand tons  |  a partly filled icon is a fraction of one unit")
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid       = element_blank(),
    axis.title       = element_blank(),
    axis.text.x      = element_blank(),
    axis.text.y      = element_text(color = INK, size = 10, hjust = 1,
                                    margin = margin(r = 6)),
    axis.ticks       = element_blank(),
    plot.title       = element_text(color = INK, size = 12, hjust = 0, face = "bold",
                                    margin = margin(b = 12)),
    plot.caption     = element_text(color = INK_MUTED, size = 9, hjust = 0,
                                    margin = margin(t = 12)),
    legend.position  = "none",
    plot.margin      = margin(22, 20, 16, 22, "pt")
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

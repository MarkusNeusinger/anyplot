#' anyplot.ai
#' line-styled: Styled Line Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Dash codes scale with the line width, so "12" stays a row of round dots and
# shares no leading sub-pattern with the dash-dot "6215". The extra entries are
# spares for tables with more series.
LINE_STYLES <- c("solid", "dashed", "12", "6215", "42", "9212", "2262", "F2")

# element_line() has no alpha, so blend the grid's alpha into the hex color.
GRID_COLOR <- grDevices::adjustcolor(INK, alpha.f = 0.2)

# Columns: set these to your table's column names
QUARTER <- "Quarter"                                                # role: x
SERIES  <- c("Hardware", "Software", "Services", "Accessories")     # role: y_

# Data: quarterly revenue index for four product lines on a common base, so the
# line style (not color) carries the reading for a black-and-white print.
set.seed(42)
df <- tibble::tibble(
  !!QUARTER   := 1:24,
  !!SERIES[1] := 100 + cumsum(rnorm(24, mean = 2.6, sd = 3.0)),
  !!SERIES[2] := 100 + cumsum(rnorm(24, mean = 1.1, sd = 2.4)),
  !!SERIES[3] := 100 + cumsum(rnorm(24, mean = 0.4, sd = 3.4)),
  !!SERIES[4] := 100 + cumsum(rnorm(24, mean = -0.8, sd = 2.0))
)

# Plot: reads only df and the constants above
long <- tidyr::pivot_longer(df, cols = all_of(SERIES), names_to = ".product", values_to = ".revenue")
long$.product <- factor(long$.product, levels = SERIES)

# The first series gets an endpoint marker and change label instead of a
# heavier line, since the spec asks for one width across all styles.
first_series <- long[long$.product == SERIES[1], ]
first_end    <- first_series[which.max(first_series[[QUARTER]]), ]

p <- ggplot(long, aes(x = .data[[QUARTER]], y = .revenue,
                      color = .product, linetype = .product)) +
  geom_line(linewidth = 1.4) +
  geom_point(data = first_end, size = 2.6, show.legend = FALSE) +
  annotate(
    "text",
    x        = first_end[[QUARTER]],
    y        = first_end$.revenue,
    label    = sprintf("%+.0f%%", first_end$.revenue - 100),
    color    = IMPRINT_PALETTE[1],
    hjust    = -0.15,
    size     = 2.8,
    fontface = "bold"
  ) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_linetype_manual(values = LINE_STYLES) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.12))) +
  labs(
    title    = "line-styled · r · ggplot2 · anyplot.ai",
    x        = QUARTER,
    y        = "Revenue Index (base = 100)",
    color    = "Product Line",
    linetype = "Product Line"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID_COLOR, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    panel.grid.major.x = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line          = element_line(color = INK_SOFT),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key.width   = unit(1.6, "cm"),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "right"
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

#' anyplot.ai
#' scatter-connected-temporal: Connected Scatter Plot with Temporal Path
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Imprint sequential ramp for marks (coloured points and lines on the page)
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
YEAR         <- "Year"               # role: time
UNEMPLOYMENT <- "Unemployment Rate"  # role: x
INFLATION    <- "Inflation Rate"     # role: y

# Data: unemployment vs inflation (Phillips curve dynamics), 1980-2019
# replace this block with your own table, for example df <- read.csv("phillips.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!YEAR         := 1980:2019,
  !!UNEMPLOYMENT := c(
    7.2, 7.6, 9.7, 9.6, 7.5, 7.2, 7.0, 6.2, 5.5, 5.3,
    5.6, 6.8, 7.5, 6.9, 6.1, 5.6, 5.4, 4.9, 4.5, 4.2,
    4.0, 4.7, 5.8, 6.0, 5.5, 5.1, 4.6, 4.6, 5.8, 9.3,
    9.6, 8.9, 8.1, 7.4, 6.2, 5.3, 4.9, 4.4, 3.9, 3.5
  ),
  !!INFLATION    := c(
    13.5, 10.3, 6.2, 3.2, 4.3, 3.6, 1.9, 3.6, 4.1, 4.8,
     5.4,  4.2, 3.0, 3.0, 2.6, 2.8, 2.9, 2.3, 1.6, 2.2,
     3.4,  2.8, 1.6, 2.3, 2.7, 3.4, 3.2, 2.9, 3.8, -0.4,
     1.6,  3.2, 2.1, 1.5, 1.6, 0.1, 1.3, 2.1, 2.4,  2.3
  )
)

# Plot: reads only df and the constants above
# Labels on the start, the end and each decade; each label sits on the side away from the next point
x_span     <- diff(range(df[[UNEMPLOYMENT]]))
y_span     <- diff(range(df[[INFLATION]]))
year_first <- min(df[[YEAR]])
year_last  <- max(df[[YEAR]])
decades    <- df[[YEAR]][df[[YEAR]] %% 10 == 0]
is_key     <- df[[YEAR]] %in% c(year_first, decades, year_last)
next_x     <- c(df[[UNEMPLOYMENT]][-1], NA)
df_labels  <- df[is_key, ]
side       <- -sign(next_x[is_key] - df_labels[[UNEMPLOYMENT]])
is_last    <- df_labels[[YEAR]] == year_last
df_labels$lbl_x <- df_labels[[UNEMPLOYMENT]] + ifelse(is_last, 0, side * 0.035 * x_span)
df_labels$lbl_y <- df_labels[[INFLATION]] + ifelse(is_last, -0.04, 0.035) * y_span

# Start arrow: from the first point toward the second, stopping short of the second marker
arrow_df <- data.frame(
  x    = df[[UNEMPLOYMENT]][1],
  y    = df[[INFLATION]][1],
  xend = df[[UNEMPLOYMENT]][1] + 0.8 * (df[[UNEMPLOYMENT]][2] - df[[UNEMPLOYMENT]][1]),
  yend = df[[INFLATION]][1] + 0.8 * (df[[INFLATION]][2] - df[[INFLATION]][1])
)

# Title: scale the font size for the long title
plot_title <- "Phillips Curve Dynamics · scatter-connected-temporal · r · ggplot2 · anyplot.ai"
title_size <- max(8L, round(12 * 67 / nchar(plot_title)))

p <- ggplot(df, aes(x = .data[[UNEMPLOYMENT]], y = .data[[INFLATION]])) +
  geom_path(
    aes(color = .data[[YEAR]]),
    linewidth = 1.0,
    alpha     = 0.85,
    lineend   = "round",
    linejoin  = "round"
  ) +
  geom_segment(
    data      = arrow_df,
    aes(x = x, y = y, xend = xend, yend = yend),
    color     = IMPRINT_PALETTE[1],
    linewidth = 1.2,
    arrow     = arrow(length = unit(0.25, "cm"), type = "closed")
  ) +
  geom_point(
    aes(color = .data[[YEAR]]),
    size  = 3.5,
    alpha = 0.95
  ) +
  geom_text(
    data     = df_labels,
    aes(x = lbl_x, y = lbl_y, label = .data[[YEAR]]),
    color    = INK,
    size     = 3.2,
    fontface = "bold"
  ) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    breaks  = c(year_first, decades, year_last),
    guide   = guide_colorbar(
      barwidth       = 8,
      barheight      = 0.5,
      title.position = "top",
      title.hjust    = 0.5
    )
  ) +
  scale_x_continuous(
    labels = label_number(suffix = "%"),
    expand = expansion(mult = c(0.05, 0.08))
  ) +
  scale_y_continuous(
    labels = label_number(suffix = "%"),
    expand = expansion(mult = c(0.05, 0.15))
  ) +
  labs(
    x     = UNEMPLOYMENT,
    y     = INFLATION,
    color = YEAR,
    title = plot_title
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major  = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.4),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    plot.title        = element_text(color = INK,        size = title_size, face = "bold"),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 9),
    plot.margin       = margin(20, 20, 10, 20)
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

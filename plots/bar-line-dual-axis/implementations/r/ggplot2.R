#' anyplot.ai
#' bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: columns take position 1, the line position 2
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BAR_COLOR  <- IMPRINT_PALETTE[1]
LINE_COLOR <- IMPRINT_PALETTE[2]

# Columns: set these to your table's column names
MONTH   <- "Month"                              # role: period
FUNDING <- "Grant funding awarded (thousand EUR)"  # role: bar_value
SUCCESS <- "Proposal success rate (%)"          # role: line_value

# Data: replace this block with your own table, for example df <- read.csv("grants.csv", check.names = FALSE)
df <- tibble::tibble(
  !!MONTH   := c("Sep 2024", "Oct 2024", "Nov 2024", "Dec 2024", "Jan 2025", "Feb 2025",
                 "Mar 2025", "Apr 2025", "May 2025", "Jun 2025", "Jul 2025", "Aug 2025"),
  !!FUNDING := c(310, 455, 620, 880, 240, 395, 710, 560, 430, 940, 365, 180),
  !!SUCCESS := c(24.5, 27.0, 22.8, 31.2, 19.6, 25.4, 28.9, 26.1, 23.3, 33.7, 29.8, 21.4)
)

# Plot: reads only df and the constants above
df <- df |> mutate(!!MONTH := factor(.data[[MONTH]], levels = unique(.data[[MONTH]])))

# Left axis: columns from a zero baseline up to a little above the tallest column
bar_top <- max(df[[FUNDING]], na.rm = TRUE) * 1.12

# Right axis: its own range from the line's data, padded on both sides,
# mapped linearly onto the left axis span so the two scales stay independent
line_range <- range(df[[SUCCESS]], na.rm = TRUE)
line_span  <- diff(line_range)
if (line_span == 0) line_span <- max(abs(line_range[1]), 1)
line_lo    <- line_range[1] - 0.25 * line_span
line_hi    <- line_range[2] + 0.15 * line_span
k          <- bar_top / (line_hi - line_lo)
df <- df |> mutate(line_y = (.data[[SUCCESS]] - line_lo) * k)

plot_title <- "bar-line-dual-axis · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[MONTH]])) +
  geom_col(aes(y = .data[[FUNDING]]), fill = BAR_COLOR, width = 0.68) +
  geom_line(aes(y = line_y, group = 1), color = LINE_COLOR, linewidth = 1.1, na.rm = TRUE) +
  geom_point(aes(y = line_y), shape = 21, size = 3.2, stroke = 0.9,
             fill = LINE_COLOR, color = PAGE_BG, na.rm = TRUE) +
  scale_y_continuous(
    name   = FUNDING,
    limits = c(0, bar_top),
    breaks = breaks_pretty(n = 6),
    labels = label_comma(),
    expand = expansion(mult = c(0, 0)),
    sec.axis = sec_axis(
      transform = ~ . / k + line_lo,
      name      = SUCCESS,
      breaks    = breaks_pretty(n = 6),
      labels    = label_number(accuracy = 1, suffix = "%")
    )
  ) +
  scale_x_discrete(labels = label_wrap(5)) +
  labs(x = MONTH, title = plot_title) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x  = element_blank(),
    panel.grid.minor    = element_blank(),
    axis.line.x.bottom  = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks.x        = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title.x        = element_text(color = INK, size = 10, margin = margin(t = 6)),
    axis.text.x         = element_text(color = INK_SOFT, size = 8),
    axis.title.y.left   = element_text(color = BAR_COLOR, size = 10, face = "bold", margin = margin(r = 8)),
    axis.text.y.left    = element_text(color = BAR_COLOR, size = 8),
    axis.title.y.right  = element_text(color = LINE_COLOR, size = 10, face = "bold", margin = margin(l = 8)),
    axis.text.y.right   = element_text(color = LINE_COLOR, size = 8),
    plot.title          = element_text(color = INK, size = 12, face = "bold", margin = margin(b = 10)),
    plot.margin         = margin(12, 14, 10, 12)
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

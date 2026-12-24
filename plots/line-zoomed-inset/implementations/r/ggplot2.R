#' anyplot.ai
#' line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 90/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"  # muted anchor: frame, connectors, inset border
GRID        <- alpha(INK, 0.15)
GRID_MINOR  <- alpha(INK, 0.05)

# Imprint palette: all eight positions, one per batch in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WINDOW_SHARE <- 0.15  # the magnified window covers the last 15 % of the x range

# Columns: set these to your table's column names
HOURS   <- "Time since pitching the yeast (h)"  # role: x
GRAVITY <- "Specific gravity"                   # role: y
BATCH   <- "Batch"                              # role: series

# Data: replace this block with your own table, for example df <- read.csv("fermentation.csv", check.names = FALSE)
set.seed(42)
hours   <- 0:336  # hourly readings of a floating hydrometer over two weeks
batches <- tibble::tibble(
  name   = c("Pale ale · English yeast", "Kölsch · German ale yeast", "Saison · farmhouse yeast"),
  og     = c(1.0520, 1.0500, 1.0510),
  fg     = c(1.0106, 1.0101, 1.0108),
  mid    = c(40, 54, 36),
  width  = c(9, 12, 8),
  stage2 = c(0, 0, 0.0012)  # the saison yeast picks up a slow second attenuation late in week two
)
df <- bind_rows(lapply(seq_len(nrow(batches)), function(i) {
  b <- batches[i, ]
  tibble::tibble(
    !!HOURS   := hours,
    !!GRAVITY := b$fg + (b$og - b$fg) / (1 + exp((hours - b$mid) / b$width)) -
      b$stage2 / (1 + exp(-(hours - 300) / 12)) + rnorm(length(hours), sd = 0.00008),
    !!BATCH   := b$name
  )
}))

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(BATCH), \(v) factor(v, levels = unique(v))))
n_series <- n_distinct(df[[BATCH]], na.rm = TRUE)

x_rng  <- range(df[[HOURS]], na.rm = TRUE)
y_rng  <- range(df[[GRAVITY]], na.rm = TRUE)
span_x <- diff(x_rng)
span_y <- diff(y_rng)

# Window: the last share of the x range, and the y range of the rows inside it
win_x  <- c(x_rng[2] - WINDOW_SHARE * span_x, x_rng[2])
in_win <- df[[HOURS]] >= win_x[1] & df[[HOURS]] <= win_x[2]
win_r  <- range(df[[GRAVITY]][in_win], na.rm = TRUE)
win_y  <- win_r + c(-1, 1) * max(0.12 * diff(win_r), 0.01 * span_y)

# Inset: upper middle of the panel, above every row in its x range and above the frame
ins_x   <- x_rng[1] + c(0.36, 0.78) * span_x
under   <- df[[HOURS]] >= ins_x[1] - 0.03 * span_x & df[[HOURS]] <= ins_x[2] + 0.03 * span_x
ins_bot <- max(c(df[[GRAVITY]][under], win_y[2]), na.rm = TRUE) + 0.10 * span_y
ins_y   <- c(ins_bot, ins_bot + 0.42 * span_y)

# Main limits: a margin past the window so all four frame sides stand clear of the axes
main_x <- c(x_rng[1], x_rng[2] + 0.025 * span_x)
main_y <- c(min(y_rng[1], win_y[1]) - 0.05 * span_y, max(y_rng[2], ins_y[2] + 0.09 * span_y))

# Inset ticks: round values inside the window, with enough decimals to tell them apart
ins_brk_x <- pretty(win_x, n = 4)
ins_brk_x <- ins_brk_x[ins_brk_x >= win_x[1] & ins_brk_x <= win_x[2]]
ins_brk_y <- pretty(win_y, n = 4)
ins_brk_y <- ins_brk_y[ins_brk_y >= win_y[1] & ins_brk_y <= win_y[2]]
to_ins_x  <- function(v) ins_x[1] + (v - win_x[1]) / diff(win_x) * diff(ins_x)
to_ins_y  <- function(v) ins_y[1] + (v - win_y[1]) / diff(win_y) * diff(ins_y)
tick_x <- tibble::tibble(x = to_ins_x(ins_brk_x), y = ins_y[2] + 0.018 * span_y, label = label_number()(ins_brk_x))
tick_y <- tibble::tibble(x = ins_x[1] - 0.008 * span_x, y = to_ins_y(ins_brk_y), label = label_number()(ins_brk_y))

# Inset: the same rows and colours, its limits equal to the window, clipped at its border
p_inset <- ggplot(df, aes(x = .data[[HOURS]], y = .data[[GRAVITY]], colour = .data[[BATCH]])) +
  geom_line(linewidth = 1.1, na.rm = TRUE) +
  scale_colour_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(breaks = ins_brk_x) +
  scale_y_continuous(breaks = ins_brk_y) +
  coord_cartesian(xlim = win_x, ylim = win_y, expand = FALSE) +
  theme_void() +
  theme(
    legend.position  = "none",
    panel.background = element_rect(fill = ELEVATED_BG, colour = NA),
    panel.grid.major = element_line(colour = GRID, linewidth = 0.25)
  )
inset_panel <- gtable::gtable_filter(ggplotGrob(p_inset), "panel")

connectors <- tibble::tibble(
  x    = c(win_x[1], win_x[2]),
  y    = c(win_y[1], win_y[2]),
  xend = c(ins_x[1], ins_x[2]),
  yend = c(ins_y[1], ins_y[2])
)

plot_title <- "Ale Fermentation Gravity · line-zoomed-inset · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot(df, aes(x = .data[[HOURS]], y = .data[[GRAVITY]], colour = .data[[BATCH]])) +
  geom_line(linewidth = 0.8, na.rm = TRUE) +
  annotate("rect", xmin = win_x[1], xmax = win_x[2], ymin = win_y[1], ymax = win_y[2],
           fill = NA, colour = INK_MUTED, linewidth = 0.45) +
  geom_segment(data = connectors, aes(x = x, y = y, xend = xend, yend = yend),
               inherit.aes = FALSE, colour = INK_MUTED, linewidth = 0.3) +
  annotation_custom(inset_panel, xmin = ins_x[1], xmax = ins_x[2], ymin = ins_y[1], ymax = ins_y[2]) +
  annotate("rect", xmin = ins_x[1], xmax = ins_x[2], ymin = ins_y[1], ymax = ins_y[2],
           fill = NA, colour = INK_MUTED, linewidth = 0.45) +
  geom_text(data = tick_x, aes(x = x, y = y, label = label), inherit.aes = FALSE,
            colour = INK_SOFT, size = 2.5, vjust = 0) +
  geom_text(data = tick_y, aes(x = x, y = y, label = label), inherit.aes = FALSE,
            colour = INK_SOFT, size = 2.5, hjust = 1) +
  scale_colour_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(breaks = breaks_pretty(n = 8)) +
  scale_y_continuous(breaks = breaks_pretty(n = 6), labels = label_number()) +
  coord_cartesian(xlim = main_x, ylim = main_y, expand = FALSE) +
  guides(colour = if (n_series > 1) guide_legend(override.aes = list(linewidth = 1.4)) else "none") +
  labs(title = plot_title, x = HOURS, y = GRAVITY, colour = BATCH) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    panel.grid.major  = element_line(colour = GRID, linewidth = 0.3),
    panel.grid.minor  = element_line(colour = GRID_MINOR, linewidth = 0.2),
    panel.border      = element_blank(),
    axis.line         = element_line(colour = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(colour = INK, size = 10),
    axis.text         = element_text(colour = INK_SOFT, size = 8),
    plot.title        = element_text(colour = INK, size = title_size, face = "bold"),
    legend.position   = "top",
    legend.justification = "left",
    legend.background = element_rect(fill = PAGE_BG, colour = NA),
    legend.key        = element_rect(fill = PAGE_BG, colour = NA),
    legend.text       = element_text(colour = INK_SOFT, size = 8),
    legend.title      = element_text(colour = INK, size = 10),
    plot.margin       = margin(12, 16, 10, 12)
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

#' anyplot.ai
#' parallel-basic: Basic Parallel Coordinates Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-24

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SEGMENT         <- "Segment"                          # role: category
DIMENSION_COLS  <- c("Price ($)", "Rating (stars)", "Sales Volume (units)",
                     "Inventory Turnover (turns/year)", "Customer Satisfaction (%)",
                     "Market Share (%)")  # role: dimension_

# Data: replace this block with your own table, for example df <- read.csv("products.csv", check.names = FALSE)
# Product feature comparison across 6 metrics for 3 market segments.
set.seed(42)
n_per_segment  <- 30
segment_levels <- c("Budget", "Mid-range", "Premium")
seg_idx        <- rep(1:3, each = n_per_segment)
n              <- length(seg_idx)

df <- tibble::tibble(
  !!SEGMENT      := segment_levels[seg_idx],
  !!DIMENSION_COLS[1]        := pmax(rnorm(n, c(45, 150, 380)[seg_idx], c(15, 40, 90)[seg_idx]), 10),
  !!DIMENSION_COLS[2]       := pmin(pmax(rnorm(n, c(3.3, 4.0, 4.6)[seg_idx], c(0.4, 0.3, 0.25)[seg_idx]), 1), 5),
  !!DIMENSION_COLS[3] := pmax(rnorm(n, c(9000, 4000, 900)[seg_idx], c(2500, 1500, 400)[seg_idx]), 100),
  !!DIMENSION_COLS[4]     := pmax(rnorm(n, c(14, 8, 3.5)[seg_idx], c(3, 2, 1.2)[seg_idx]), 1),
  !!DIMENSION_COLS[5] := pmin(pmax(rnorm(n, c(72, 84, 93)[seg_idx], c(7, 6, 4)[seg_idx]), 40), 100),
  !!DIMENSION_COLS[6] := pmax(rnorm(n, c(15, 8, 3)[seg_idx], c(4, 3, 1.5)[seg_idx]), 0.2)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(
    id = row_number(),
    across(all_of(SEGMENT), \(v) factor(v, levels = unique(v)))
  )

# Min-max normalize each dimension to [0, 1] so all axes are comparable.
norm_minmax <- function(v) (v - min(v, na.rm = TRUE)) / (max(v, na.rm = TRUE) - min(v, na.rm = TRUE))

df_long <- df |>
  pivot_longer(cols = all_of(DIMENSION_COLS), names_to = "dimension", values_to = "raw") |>
  mutate(dimension = factor(dimension, levels = DIMENSION_COLS)) |>
  group_by(dimension) |>
  mutate(value = norm_minmax(raw)) |>
  ungroup()

# Original-scale min/max labels shown at each axis endpoint.
axis_range <- df_long |>
  group_by(dimension) |>
  summarise(min = min(raw, na.rm = TRUE), max = max(raw, na.rm = TRUE), .groups = "drop") |>
  mutate(
    x         = as.numeric(dimension),
    min_label = vapply(signif(min, 3), format, "", big.mark = ",", trim = TRUE),
    max_label = vapply(signif(max, 3), format, "", big.mark = ",", trim = TRUE)
  )

anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid         = element_blank(),
    panel.border       = element_blank(),
    axis.line          = element_blank(),
    axis.ticks         = element_blank(),
    axis.text.y        = element_blank(),
    axis.title         = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10)
  )

p <- ggplot() +
  geom_vline(
    data = axis_range, aes(xintercept = x),
    color = INK_SOFT, alpha = 0.3, linewidth = 0.4
  ) +
  geom_line(
    data = df_long,
    aes(x = dimension, y = value, group = id, color = .data[[SEGMENT]]),
    alpha = 0.45, linewidth = 0.5
  ) +
  geom_point(
    data = df_long,
    aes(x = dimension, y = value, color = .data[[SEGMENT]]),
    size = 1.5, alpha = 0.6
  ) +
  geom_text(
    data = axis_range, aes(x = x, y = -0.1, label = min_label),
    color = INK_SOFT, size = 2.6, vjust = 1
  ) +
  geom_text(
    data = axis_range, aes(x = x, y = 1.1, label = max_label),
    color = INK_SOFT, size = 2.6, vjust = 0
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, name = SEGMENT) +
  scale_x_discrete(labels = scales::label_wrap(14), expand = expansion(add = 0.6)) +
  coord_cartesian(ylim = c(-0.22, 1.22), clip = "off") +
  labs(title = "parallel-basic · r · ggplot2 · anyplot.ai") +
  anyplot_theme +
  theme(plot.margin = margin(t = 20, r = 20, b = 15, l = 20))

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

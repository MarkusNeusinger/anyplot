#' anyplot.ai
#' sankey-basic: Basic Sankey Diagram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-25

library(ggplot2)
library(dplyr)
library(tidyr)
library(tibble)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE <- "source"  # role: source
TARGET <- "target"  # role: target
VALUE  <- "value"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("flows.csv", check.names = FALSE)
# National energy supply (PJ/year) by source and end-use sector
set.seed(42)
df <- tibble::tibble(
  !!SOURCE := c(rep("Coal", 4), rep("Gas", 4), rep("Nuclear", 3), rep("Wind", 3), rep("Solar", 3)),
  !!TARGET := c("Industrial", "Residential", "Commercial", "Transport",
                "Residential", "Commercial", "Industrial", "Transport",
                "Industrial", "Commercial", "Residential",
                "Residential", "Commercial", "Industrial",
                "Residential", "Commercial", "Industrial"),
  !!VALUE  := c(220, 40, 90, 30,
                140, 80, 70, 20,
                100, 70, 70,
                60, 50, 40,
                50, 30, 10)
)

# Plot: reads only df and the constants above
flows <- df |> select(origin = all_of(SOURCE), dest = all_of(TARGET), flow = all_of(VALUE))
origin_order <- unique(flows$origin)
dest_order <- unique(flows$dest)

# ggplot2 has no native Sankey geom; nodes/links are laid out by hand below
# (geom_rect for nodes, geom_ribbon with smoothstep-eased curves for links)
# with ggplot2 + dplyr/tidyr pipelines, no ggalluvial/ggsankey/ggforce dependency.

# --- Layout: stack nodes top-down with a fixed padding between them -----
node_width <- 0.07
gap_frac   <- 0.025
total_value <- sum(flows$flow)
gap <- gap_frac * total_value

origin_totals <- flows |> group_by(origin) |> summarise(total = sum(flow)) |> tibble::deframe()
dest_totals <- flows |> group_by(dest) |> summarise(total = sum(flow)) |> tibble::deframe()

node_stack <- bind_rows(
  tibble::tibble(side = "left", name = origin_order, total = as.numeric(origin_totals[origin_order])),
  tibble::tibble(side = "right", name = dest_order, total = as.numeric(dest_totals[dest_order]))
) |>
  group_by(side) |>
  mutate(
    cum_before   = cumsum(lag(total + gap, default = 0)),
    total_height = sum(total) + gap * (n() - 1),
    y1           = total_height - cum_before,
    y0           = y1 - total
  ) |>
  ungroup()

origin_nodes <- node_stack |>
  filter(side == "left") |>
  mutate(xmin = 0, xmax = node_width,
         fill_color = IMPRINT_PALETTE[(match(name, origin_order) - 1) %% length(IMPRINT_PALETTE) + 1])

dest_nodes <- node_stack |>
  filter(side == "right") |>
  mutate(xmin = 1 - node_width, xmax = 1, fill_color = INK_SOFT)

node_rects <- bind_rows(origin_nodes, dest_nodes)

# --- Assign each link a vertical slice within its origin and dest nodes
link_positions <- flows |>
  arrange(match(origin, origin_order), match(dest, dest_order)) |>
  group_by(origin) |>
  mutate(src_cum1 = cumsum(flow), src_cum0 = src_cum1 - flow) |>
  ungroup() |>
  arrange(match(dest, dest_order), match(origin, origin_order)) |>
  group_by(dest) |>
  mutate(tgt_cum1 = cumsum(flow), tgt_cum0 = tgt_cum1 - flow) |>
  ungroup() |>
  left_join(origin_nodes |> select(origin = name, src_top = y1), by = "origin") |>
  left_join(dest_nodes |> select(dest = name, tgt_top = y1), by = "dest") |>
  mutate(
    src_ymin = src_top - src_cum1,
    src_ymax = src_top - src_cum0,
    tgt_ymin = tgt_top - tgt_cum1,
    tgt_ymax = tgt_top - tgt_cum0,
    link_id  = row_number()
  )

# --- Interpolate every link into a smooth ribbon (cubic smoothstep ease) -
# One vectorized crossing (data x sample-points) replaces a per-row helper.
curves <- link_positions |>
  select(link_id, origin, src_ymin, src_ymax, tgt_ymin, tgt_ymax) |>
  crossing(t = seq(0, 1, length.out = 60)) |>
  mutate(
    ease = t^2 * (3 - 2 * t),
    x    = node_width + (1 - 2 * node_width) * t,
    ymin = src_ymin + (tgt_ymin - src_ymin) * ease,
    ymax = src_ymax + (tgt_ymax - src_ymax) * ease
  )

curve_fill_values <- setNames(IMPRINT_PALETTE[(seq_along(origin_order) - 1) %% length(IMPRINT_PALETTE) + 1], origin_order)

# --- Title (fontsize scales with title length, see plot-generator.md) ---
title_str <- "sankey-basic · r · ggplot2 · anyplot.ai"
title_ratio <- if (nchar(title_str) > 67) 67 / nchar(title_str) else 1.0
title_fontsize <- round(12 * title_ratio)

# --- Plot -----------------------------------------------------------------
p <- ggplot() +
  # Flat fills for every ribbon.
  geom_ribbon(
    data = curves,
    aes(x = x, ymin = ymin, ymax = ymax, group = link_id, fill = origin),
    alpha = 0.55, color = NA
  ) +
  # Thin edge stroke on every ribbon keeps individual flows legible where
  # dense crossing bands would otherwise blend into a muddy overlap.
  geom_ribbon(
    data = curves,
    aes(x = x, ymin = ymin, ymax = ymax, group = link_id, color = origin),
    fill = NA, alpha = 0.9, linewidth = 0.15
  ) +
  geom_rect(
    data = node_rects,
    aes(xmin = xmin, xmax = xmax, ymin = y0, ymax = y1, fill = I(fill_color)),
    color = PAGE_BG, linewidth = 0.6
  ) +
  geom_text(
    data = origin_nodes,
    aes(x = xmin - 0.015, y = (y0 + y1) / 2, label = paste0(name, "  ·  ", total, " PJ")),
    hjust = 1, size = 3.2, color = INK
  ) +
  geom_text(
    data = dest_nodes,
    aes(x = xmax + 0.015, y = (y0 + y1) / 2, label = paste0(name, "  ·  ", total, " PJ")),
    hjust = 0, size = 3.2, color = INK
  ) +
  scale_fill_manual(values = curve_fill_values) +
  scale_color_manual(values = curve_fill_values) +
  scale_y_continuous(expand = expansion(mult = c(0.02, 0.05))) +
  coord_cartesian(xlim = c(-0.34, 1.34), clip = "off") +
  labs(title = title_str) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_fontsize,
                                      margin = margin(b = 16)),
    legend.position   = "none",
    plot.margin       = margin(t = 24, r = 100, b = 14, l = 100)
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

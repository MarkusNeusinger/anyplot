#' anyplot.ai
#' hive-basic: Basic Hive Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Constants ---------------------------------------------------------------
BEZIER_PULL <- 2.5  # edge control point = midpoint of the endpoints / this

# Columns: set these to your table's column names
SOURCE       <- "source"        # role: source
TARGET       <- "target"        # role: target
SOURCE_GROUP <- "source_group"  # role: source_group
TARGET_GROUP <- "target_group"  # role: target_group
WEIGHT       <- "weight"        # role: weight

sample_edges <- function(from_ids, to_ids, n) {
  tibble(
    from   = sample(from_ids, n, replace = TRUE),
    to     = sample(to_ids, n, replace = TRUE),
    weight = sample(1:5, n, replace = TRUE)
  )
}

# Data: replace this block with your own edge list, for example df <- read.csv("edges.csv", check.names = FALSE)
# Software module dependency network, one row per edge
set.seed(42)
ids_core      <- paste0("core_", 1:12)
ids_utility   <- paste0("utility_", 1:10)
ids_interface <- paste0("interface_", 1:8)
edges <- bind_rows(
  sample_edges(ids_core, ids_utility, 22),
  sample_edges(ids_utility, ids_interface, 18),
  sample_edges(ids_core, ids_interface, 10)
) %>%
  filter(from != to) %>%
  distinct(from, to, .keep_all = TRUE)
df <- tibble::tibble(
  !!SOURCE       := edges$from,
  !!TARGET       := edges$to,
  !!SOURCE_GROUP := sub("_.*$", "", edges$from),
  !!TARGET_GROUP := sub("_.*$", "", edges$to),
  !!WEIGHT       := edges$weight
)

# Plot: reads only df and the constants above
# Nodes are the distinct values of source and target; a node's distance from
# the hive center is its degree rank within its axis, so busier modules sit farther out.
groups <- unique(c(df[[SOURCE_GROUP]], df[[TARGET_GROUP]]))
nodes <- tibble(
  id    = c(df[[SOURCE]], df[[TARGET]]),
  group = c(df[[SOURCE_GROUP]], df[[TARGET_GROUP]])
) %>%
  group_by(id, group) %>%
  summarise(degree = n(), .groups = "drop") %>%
  mutate(group = factor(group, levels = groups), index = as.integer(sub("^.*_", "", id))) %>%
  arrange(group, index) %>%
  group_by(group) %>%
  mutate(
    level  = dense_rank(degree),
    span   = max(level) - 1,
    radius = 0.18 + 0.78 * if_else(span == 0, 0.5, (level - 1) / span)
  ) %>%
  ungroup()

# Radial axes always 120 degrees apart (two groups keep that angle too), the first group pointing up
axis_angle <- pi / 2 + 2 * pi / 3 * (seq_along(groups) - 1)
names(axis_angle) <- groups
nodes <- nodes %>%
  mutate(angle = axis_angle[as.character(group)], x = radius * cos(angle), y = radius * sin(angle))

axis_lines <- tibble(
  group = groups,
  angle = axis_angle[groups],
  x1 = cos(angle),
  y1 = sin(angle)
)

axis_labels <- axis_lines %>%
  mutate(x = 1.14 * x1, y = 1.14 * y1, label = tools::toTitleCase(group))

# Edge curves: quadratic Bezier bent toward the hive center, the classic hive-plot
# device for keeping dense cross-axis connections legible
bezier_points <- function(x0, y0, x1, y1, n = 30) {
  cx <- (x0 + x1) / BEZIER_PULL
  cy <- (y0 + y1) / BEZIER_PULL
  t <- seq(0, 1, length.out = n)
  tibble(
    x = (1 - t)^2 * x0 + 2 * (1 - t) * t * cx + t^2 * x1,
    y = (1 - t)^2 * y0 + 2 * (1 - t) * t * cy + t^2 * y1
  )
}

edge_coords <- df %>%
  mutate(edge_id = row_number()) %>%
  left_join(nodes %>% select(id, x0 = x, y0 = y), by = setNames("id", SOURCE)) %>%
  left_join(nodes %>% select(id, x1 = x, y1 = y), by = setNames("id", TARGET))

# Edges within one group are not drawn; they are counted in the caption
n_within <- sum(edge_coords[[SOURCE_GROUP]] == edge_coords[[TARGET_GROUP]])
edge_coords <- edge_coords[edge_coords[[SOURCE_GROUP]] != edge_coords[[TARGET_GROUP]], ]
caption_text <- paste0(
  "Distance from center: rank by degree, highest outermost · edge opacity: weight\n",
  n_within, " edges within one group not drawn"
)

edge_curves <- bind_rows(lapply(seq_len(nrow(edge_coords)), function(i) {
  row <- edge_coords[i, ]
  bind_cols(bezier_points(row$x0, row$y0, row$x1, row$y1),
            edge_id = row$edge_id, !!WEIGHT := row[[WEIGHT]])
}))

p <- ggplot() +
  geom_segment(
    data = axis_lines,
    aes(x = 0, y = 0, xend = x1, yend = y1),
    color = INK_SOFT, linewidth = 0.6
  ) +
  geom_path(
    data = edge_curves,
    aes(x = x, y = y, group = edge_id, alpha = .data[[WEIGHT]]),
    color = INK_MUTED, linewidth = 0.5
  ) +
  scale_alpha_continuous(range = c(0.3, 0.65), guide = "none") +
  geom_point(
    data = nodes,
    aes(x = x, y = y, color = group),
    size = 2.8
  ) +
  scale_color_manual(
    values = rep_len(IMPRINT_PALETTE, length(groups)),
    labels = tools::toTitleCase,
    name   = "Module type"
  ) +
  geom_text(
    data = axis_labels,
    aes(x = x, y = y, label = label),
    color = INK, size = 3.5, fontface = "bold"
  ) +
  labs(title = "hive-basic · r · ggplot2 · anyplot.ai", subtitle = caption_text) +
  coord_equal(xlim = c(-1.05, 1.05), ylim = c(-0.62, 1.18), clip = "off") +
  theme_void(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    plot.title         = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 4)),
    plot.subtitle      = element_text(color = INK_SOFT, size = 8, hjust = 0.5, lineheight = 1.2,
                                      margin = margin(b = 22)),
    legend.position    = "bottom",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    plot.margin        = margin(20, 30, 20, 30)
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

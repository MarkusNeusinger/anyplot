#' anyplot.ai
#' network-directed: Directed Network Graph
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
NODE_RADIUS  <- 0.2   # node radius plus a small gap, in x units: the edge ends this far from a node center
CLEARANCE    <- 0.3   # an edge passing a node or label closer than this (x units) is bowed away from it
BEND         <- 0.35  # curvature of a bowed edge
PLOT_ASPECT  <- 0.62  # panel height per unit of y relative to its width per unit of x

# Columns: set these to your table's column names
SOURCE       <- "Source package"        # role: source
TARGET       <- "Target package"        # role: target
WEIGHT       <- "Calls per day"         # role: weight
SOURCE_GROUP <- "Architecture layer"    # role: source_group
TARGET_GROUP <- "Target layer"          # role: target_group

# Data: replace this block with your own edge list, for example df <- read.csv("edges.csv", check.names = FALSE)
# A software package dependency graph: an edge (source -> target) means "source" imports "target".
set.seed(42)
layers <- c("Foundation", "Core services", "Domain logic", "Application", "Entry point")
layer_of <- c(
  utils = 1, config = 1, logging = 1,
  database = 2, cache = 2, auth = 2,
  validators = 3, api_client = 3,
  orders_svc = 4, users_svc = 4, payments_svc = 4,
  web_app = 5, cli_tool = 5
)
imports <- tibble::tribble(
  ~from,           ~to,
  "database",      "utils",
  "database",      "config",
  "cache",         "config",
  "auth",          "utils",
  "auth",          "logging",
  "validators",    "utils",
  "api_client",    "logging",
  "api_client",    "config",
  "orders_svc",    "database",
  "orders_svc",    "validators",
  "orders_svc",    "api_client",
  "users_svc",     "database",
  "users_svc",     "auth",
  "users_svc",     "validators",
  "payments_svc",  "database",
  "payments_svc",  "api_client",
  "payments_svc",  "auth",
  "web_app",       "orders_svc",
  "web_app",       "users_svc",
  "web_app",       "payments_svc",
  "cli_tool",      "orders_svc",
  "cli_tool",      "payments_svc"
)
df <- tibble::tibble(
  !!SOURCE       := imports$from,
  !!TARGET       := imports$to,
  !!WEIGHT       := sample(5:40, nrow(imports), replace = TRUE),
  !!SOURCE_GROUP := factor(layers[layer_of[imports$from]], levels = layers),
  !!TARGET_GROUP := factor(layers[layer_of[imports$to]], levels = layers)
)

# Plot: reads only df and the constants above
# Nodes are the distinct endpoints; the layer picks the column, the order of
# appearance spreads the nodes of a layer evenly down it.
nodes <- bind_rows(
  tibble(id = df[[SOURCE]], group = df[[SOURCE_GROUP]]),
  tibble(id = df[[TARGET]], group = df[[TARGET_GROUP]])
) %>%
  distinct(id, .keep_all = TRUE) %>%
  group_by(group) %>%
  mutate(
    spread = pmin(1, 0.35 * n()),
    y      = if (n() == 1) 0 else seq(-first(spread), first(spread), length.out = n())
  ) %>%
  ungroup() %>%
  mutate(
    x = as.integer(group) - 1,
    # label sits on the outer side of the node, away from the middle of its column
    label_y = y + ifelse(y > 0, 0.34, -0.34)
  )

# Trim each edge toward the node radius so the arrowhead lands just short
# of the target circle instead of disappearing underneath it.
edge_coords <- df %>%
  left_join(select(nodes, id, x, y), by = setNames("id", SOURCE)) %>%
  rename(x0 = x, y0 = y) %>%
  left_join(select(nodes, id, x, y), by = setNames("id", TARGET)) %>%
  rename(x1 = x, y1 = y) %>%
  mutate(
    trim = NODE_RADIUS / sqrt((x1 - x0)^2 + ((y1 - y0) * PLOT_ASPECT)^2),
    xs = x0 + trim * (x1 - x0),
    ys = y0 + trim * (y1 - y0),
    xe = x1 - trim * (x1 - x0),
    ye = y1 - trim * (y1 - y0)
  )

# An edge that passes through a node it neither starts nor ends at is bowed
# away from that node, on the side the node does not lie.
bow <- edge_coords %>%
  mutate(edge = row_number()) %>%
  select(edge, all_of(c(SOURCE, TARGET)), x0, y0, x1, y1) %>%
  cross_join(bind_rows(select(nodes, id, px = x, py = y), select(nodes, id, px = x, py = label_y))) %>%
  filter(id != .data[[SOURCE]], id != .data[[TARGET]]) %>%
  mutate(
    dx = (x1 - x0), dy = (y1 - y0) * PLOT_ASPECT,
    t  = pmin(1, pmax(0, ((px - x0) * dx + (py - y0) * PLOT_ASPECT * dy) / (dx^2 + dy^2))),
    gap  = sqrt((px - x0 - t * dx)^2 + ((py - y0) * PLOT_ASPECT - t * dy)^2),
    side = dx * (py - y0) * PLOT_ASPECT - dy * (px - x0)
  ) %>%
  filter(gap < CLEARANCE) %>%
  group_by(edge) %>%
  slice_min(gap, n = 1, with_ties = FALSE) %>%
  ungroup() %>%
  transmute(edge, curvature = ifelse(side > 0, BEND, -BEND))

edge_coords <- edge_coords %>%
  mutate(edge = row_number()) %>%
  left_join(bow, by = "edge") %>%
  mutate(curvature = coalesce(curvature, 0))

straight_edges <- filter(edge_coords, curvature == 0)
curved_pos     <- filter(edge_coords, curvature > 0)
curved_neg     <- filter(edge_coords, curvature < 0)

edge_arrow <- arrow(length = unit(3, "mm"), type = "closed", angle = 25)

p <- ggplot() +
  geom_segment(
    data = straight_edges,
    aes(x = xs, y = ys, xend = xe, yend = ye, linewidth = .data[[WEIGHT]]),
    color = INK_SOFT, alpha = 0.6, lineend = "round", arrow = edge_arrow
  ) +
  geom_curve(
    data = curved_pos,
    aes(x = xs, y = ys, xend = xe, yend = ye, linewidth = .data[[WEIGHT]]),
    color = INK_SOFT, alpha = 0.6, lineend = "round", arrow = edge_arrow,
    curvature = BEND
  ) +
  geom_curve(
    data = curved_neg,
    aes(x = xs, y = ys, xend = xe, yend = ye, linewidth = .data[[WEIGHT]]),
    color = INK_SOFT, alpha = 0.6, lineend = "round", arrow = edge_arrow,
    curvature = -BEND
  ) +
  scale_linewidth(range = c(0.5, 2.2), name = WEIGHT, breaks = c(10, 20, 30, 40)) +
  geom_point(
    data = nodes, aes(x = x, y = y, color = group),
    size = 16
  ) +
  geom_label(
    data = nodes, aes(x = x, y = label_y, label = id),
    size = 3.2, color = INK, fill = PAGE_BG, linewidth = 0,
    label.padding = unit(0.12, "lines")
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, name = SOURCE_GROUP) +
  guides(
    color = guide_legend(order = 1, nrow = 2, byrow = TRUE,
                         override.aes = list(size = 6)),
    linewidth = guide_legend(order = 2, nrow = 1,
                             override.aes = list(color = INK_SOFT, alpha = 0.6))
  ) +
  labs(title = "network-directed · r · ggplot2 · anyplot.ai") +
  coord_cartesian(xlim = c(-0.4, max(nodes$x) + 0.4), ylim = c(-1.6, 1.6), expand = FALSE) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5,
                                      margin = margin(b = 10)),
    plot.margin       = margin(15, 20, 15, 20),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.size   = unit(0.8, "lines"),
    legend.margin     = margin(4, 4, 4, 4)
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

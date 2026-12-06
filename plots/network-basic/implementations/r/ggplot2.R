#' anyplot.ai
#' network-basic: Basic Network Graph
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE       <- "Source"        # role: source
TARGET       <- "Target"        # role: target
SOURCE_GROUP <- "Source group"  # role: source_group
TARGET_GROUP <- "Target group"  # role: target_group
WEIGHT       <- "Friendship"    # role: weight

# Data: friendship network across three social circles, one row per friendship.
# Replace this block with your own edge list, for example df <- read.csv("edges.csv", check.names = FALSE)
set.seed(42)
people <- c(
  "Ava", "Liam", "Mia", "Noah", "Zoe", "Ethan",
  "Lily", "Mason", "Grace", "Owen", "Ella", "Lucas",
  "Nora", "Jack", "Ruby", "Leo", "Ivy", "Felix", "Maya", "Theo"
)
# Each person belongs to one friend circle; the last three edges bridge circles.
circles <- c(rep("Circle A", 6), rep("Circle B", 6), rep("Circle C", 8))
from_id <- c(1, 1, 2, 2, 3, 4, 4, 1,
             7, 7, 8, 8, 9, 10, 10, 7,
             13, 13, 14, 14, 15, 16, 16, 17, 18, 18, 19, 13,
             4, 6, 10)
to_id   <- c(2, 3, 3, 4, 5, 5, 6, 6,
             8, 9, 9, 10, 11, 11, 12, 12,
             14, 15, 15, 16, 17, 17, 18, 19, 19, 20, 20, 20,
             8, 13, 16)
df <- tibble::tibble(
  !!SOURCE       := people[from_id],
  !!TARGET       := people[to_id],
  !!SOURCE_GROUP := circles[from_id],
  !!TARGET_GROUP := circles[to_id],
  # Within-circle ties run stronger than the sparse cross-circle bridges
  !!WEIGHT       := c(4, 3, 4, 3, 5, 3, 4, 3,
                      3, 4, 5, 3, 4, 3, 4, 3,
                      4, 3, 5, 3, 4, 3, 4, 3, 4, 3, 5, 3,
                      1, 1, 1)
)

# Plot
# Nodes in order of first appearance in the edge list, with their circle
ends  <- c(rbind(df[[SOURCE]], df[[TARGET]]))
ends_group <- c(rbind(df[[SOURCE_GROUP]], df[[TARGET_GROUP]]))
first <- !duplicated(ends)
nodes <- tibble::tibble(name = ends[first], group = ends_group[first])
n_nodes <- nrow(nodes)
edge_i  <- match(df[[SOURCE]], nodes$name)
edge_j  <- match(df[[TARGET]], nodes$name)

# Force-directed layout (Fruchterman-Reingold): repulsion between all pairs,
# attraction along edges, cooling schedule. No layout package required.
area <- 4
k    <- sqrt(area / n_nodes)
temp <- 0.15
iterations <- 300

pos <- tibble::tibble(x = runif(n_nodes, -1, 1), y = runif(n_nodes, -1, 1))

for (iter in seq_len(iterations)) {
  dx <- outer(pos$x, pos$x, "-")
  dy <- outer(pos$y, pos$y, "-")
  dist_mat <- sqrt(dx^2 + dy^2)
  diag(dist_mat) <- 1

  rep_force <- (k^2) / dist_mat
  fx <- rowSums(rep_force * dx / dist_mat)
  fy <- rowSums(rep_force * dy / dist_mat)

  edx <- pos$x[edge_i] - pos$x[edge_j]
  edy <- pos$y[edge_i] - pos$y[edge_j]
  edist <- pmax(sqrt(edx^2 + edy^2), 0.01)
  att_force <- (edist^2) / k
  fax <- att_force * edx / edist
  fay <- att_force * edy / edist

  for (e in seq_along(edge_i)) {
    fx[edge_i[e]] <- fx[edge_i[e]] - fax[e]
    fy[edge_i[e]] <- fy[edge_i[e]] - fay[e]
    fx[edge_j[e]] <- fx[edge_j[e]] + fax[e]
    fy[edge_j[e]] <- fy[edge_j[e]] + fay[e]
  }

  disp <- pmax(sqrt(fx^2 + fy^2), 0.01)
  step <- pmin(disp, temp)
  pos$x <- pos$x + (fx / disp) * step
  pos$y <- pos$y + (fy / disp) * step

  temp <- temp * 0.99
}

# Rescale to a fixed coordinate span so label offsets stay predictable
span <- max(abs(c(pos$x, pos$y)))
nodes$x <- pos$x / span * 5
nodes$y <- pos$y / span * 5
nodes$degree <- tabulate(c(edge_i, edge_j), nbins = n_nodes)

edges_pos <- df %>%
  mutate(x_from = nodes$x[edge_i], y_from = nodes$y[edge_i],
         x_to   = nodes$x[edge_j], y_to   = nodes$y[edge_j])

groups <- unique(nodes$group)
group_colors <- setNames(IMPRINT_PALETTE[seq_along(groups)], groups)

anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    legend.position   = "bottom",
    legend.title      = element_text(color = INK, size = 8),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.margin     = margin(t = -4),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    plot.caption      = element_text(color = INK_SOFT, size = 7, hjust = 0.5, margin = margin(t = 6)),
    plot.margin       = margin(14, 14, 10, 14, "pt")
  )

p <- ggplot() +
  geom_segment(
    data = edges_pos,
    aes(x = x_from, y = y_from, xend = x_to, yend = y_to, linewidth = .data[[WEIGHT]]),
    color = INK_SOFT, alpha = 0.45, lineend = "round"
  ) +
  geom_point(
    data = nodes,
    aes(x = x, y = y, size = degree, fill = group),
    shape = 21, color = INK_SOFT, stroke = 0.4, alpha = 0.95
  ) +
  geom_text(
    data = nodes,
    aes(x = x, y = y, label = name),
    color = INK, size = 3.1, nudge_y = -0.42
  ) +
  scale_size(range = c(3.5, 7), guide = "none") +
  scale_linewidth(range = c(0.3, 1.0), guide = "none") +
  scale_fill_manual(values = group_colors) +
  coord_equal(clip = "off") +
  labs(
    title   = "network-basic · r · ggplot2 · anyplot.ai",
    fill    = "Friend group",
    caption = "Node size = number of friendships  ·  edge thickness = friendship strength"
  ) +
  guides(fill = guide_legend(override.aes = list(size = 4))) +
  anyplot_theme

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

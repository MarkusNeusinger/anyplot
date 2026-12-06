#' anyplot.ai
#' network-basic: Basic Network Graph
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
circles <- c(rep("Climbing club", 6), rep("Coworkers", 6), rep("Choir", 8))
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

# Starting positions from a seed whose layout leaves every node clear of edges it is not part of
set.seed(27)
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

# Label anchor: try 16 directions around each node and keep the one whose text box
# stays farthest from every edge and from the other nodes
seg_dist <- function(px, py, ax, ay, bx, by) {
  t <- pmax(0, pmin(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax)^2 + (by - ay)^2)))
  sqrt((px - ax - t * (bx - ax))^2 + (py - ay - t * (by - ay))^2)
}
angles <- seq(0, 2 * pi, length.out = 17)[-17]
lab_ux <- numeric(n_nodes)
lab_uy <- numeric(n_nodes)
for (v in seq_len(n_nodes)) {
  w <- 0.17 * nchar(nodes$name[v])
  h <- 0.33
  gap <- 0.2 + 0.1 * nodes$degree[v] / max(nodes$degree)
  grid <- expand.grid(fx = seq(-0.5, 0.5, length.out = 5), fy = seq(-0.5, 0.5, length.out = 3))
  score <- sapply(angles, function(a) {
    cx <- nodes$x[v] + cos(a) * gap + cos(a) * w / 2
    cy <- nodes$y[v] + sin(a) * gap + sin(a) * h / 2
    px <- cx + grid$fx * w
    py <- cy + grid$fy * h
    d_edge <- sapply(seq_along(px), function(k) {
      min(seg_dist(px[k], py[k], nodes$x[edge_i], nodes$y[edge_i], nodes$x[edge_j], nodes$y[edge_j]))
    })
    d_node <- sapply(seq_along(px), function(k) {
      min(sqrt((px[k] - nodes$x[-v])^2 + (py[k] - nodes$y[-v])^2)) - 0.25
    })
    min(d_edge, d_node)
  })
  best <- angles[which.max(score)]
  lab_ux[v] <- cos(best)
  lab_uy[v] <- sin(best)
}
lab_gap <- 0.2 + 0.1 * nodes$degree / max(nodes$degree)
nodes$lab_ux <- lab_ux
nodes$lab_uy <- lab_uy
nodes$lab_x <- nodes$x + lab_ux * lab_gap
nodes$lab_y <- nodes$y + lab_uy * lab_gap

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
    aes(x = lab_x, y = lab_y, label = name,
        hjust = (1 - lab_ux) / 2, vjust = (1 - lab_uy) / 2),
    color = INK, size = 3.1
  ) +
  scale_size(range = c(3.5, 7), guide = "none") +
  scale_linewidth(range = c(0.3, 1.0), guide = "none") +
  scale_fill_manual(values = group_colors, breaks = groups) +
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

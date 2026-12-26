#' anyplot.ai
#' network-weighted: Weighted Network Graph with Edge Thickness
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
EDGE_GRAY <- if (THEME == "light") "#8F8E87" else "#7A796F"
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE       <- "Department A"        # role: source
TARGET       <- "Department B"        # role: target
WEIGHT       <- "Messages per week"   # role: weight
SOURCE_GROUP <- "Division A"          # role: source_group
TARGET_GROUP <- "Division B"          # role: target_group

# Data: replace this block with your own edge table, for example df <- read.csv("messages.csv", check.names = FALSE)
set.seed(42)
departments <- c("Design", "Engineering", "Research", "Quality Assurance",
                 "Logistics", "Procurement", "Manufacturing", "Customer Support",
                 "Marketing", "Sales", "Partnerships", "Communications",
                 "Finance", "Human Resources", "Legal")
divisions <- rep(c("Product", "Operations", "Market", "Administration"), times = c(4, 4, 4, 3))
src <- c(1, 2, 2, 3, 4, 7, 7, 5, 5, 8, 8, 9, 9, 9, 10, 11, 10, 6, 13, 13, 14, 11, 12, 3, 2, 10, 6)
dst <- c(2, 3, 4, 1, 7, 5, 6, 6, 8, 4, 10, 10, 12, 1, 11, 12, 13, 13, 14, 15, 15, 15, 14, 14, 8, 2, 15)
df <- tibble::tibble(
  !!SOURCE       := departments[src],
  !!TARGET       := departments[dst],
  !!WEIGHT       := c(610, 340, 560, 260, 430, 520, 310, 270, 190, 230, 380, 590, 410, 150,
                      330, 120, 210, 360, 280, 240, 170, 90, 60, 50, 140, 100, 80),
  !!SOURCE_GROUP := divisions[src],
  !!TARGET_GROUP := divisions[dst]
)

# Plot: reads only df and the constants above
node_ids <- unique(c(df[[SOURCE]], df[[TARGET]]))
n <- length(node_ids)
ia <- match(df[[SOURCE]], node_ids)
ib <- match(df[[TARGET]], node_ids)
n_edges <- nrow(df)
weight_v <- replace(df[[WEIGHT]], is.na(df[[WEIGHT]]), min(df[[WEIGHT]], na.rm = TRUE))
w <- weight_v / max(weight_v)
node_group <- c(df[[SOURCE_GROUP]], df[[TARGET_GROUP]])[match(node_ids, c(df[[SOURCE]], df[[TARGET]]))]
group_levels <- unique(node_group)
group_colors <- setNames(IMPRINT_PALETTE[seq_along(group_levels)], group_levels)

# Sizes in inches, shared by the drawing and the layout search
PANEL_W <- 5.45
PANEL_H <- 3.75
NODE_SIZE <- 6
LABEL_SIZE <- 3.2
LW_RANGE <- c(0.5, 4)
node_d <- (NODE_SIZE * .pt + 0.5 * .stroke / 2) / 72
label_h <- LABEL_SIZE * .pt / 72 * 1.1
agg_png(tempfile(fileext = ".png"), width = 8, height = 4.5, units = "in", res = 400,
        pointsize = LABEL_SIZE * .pt)
label_w <- strwidth(node_ids, units = "inches", font = 2) + 0.03
invisible(dev.off())
edge_lw <- (LW_RANGE[1] + (LW_RANGE[2] - LW_RANGE[1]) *
              (weight_v - min(weight_v)) / max(max(weight_v) - min(weight_v), 1e-9)) * .pt / 96
label_gap <- 0.05
x_hi <- PANEL_W - node_d / 2 - label_gap - label_w - 0.04
x_lo <- rep(node_d / 2 + 0.03, n)
y_lo <- node_d / 2 + 0.03
y_hi <- PANEL_H - node_d / 2 - 0.03
samples <- seq(0, 1, length.out = 36)

# Layout cost: hard geometric rules plus a weighted spring pull
layout_cost <- function(P) {
  ax <- P[ia, 1]; ay <- P[ia, 2]
  ex <- P[ib, 1] - ax; ey <- P[ib, 2] - ay
  len <- pmax(sqrt(ex^2 + ey^2), 1e-6)
  # heavy pairs close, but at least half a node diameter of every edge visible
  short <- sum(pmax(0, 1.75 * node_d - len))
  # no edge behind a node it does not join
  PX <- matrix(P[, 1], n_edges, n, byrow = TRUE)
  PY <- matrix(P[, 2], n_edges, n, byrow = TRUE)
  tt <- pmin(1, pmax(0, ((PX - ax) * ex + (PY - ay) * ey) / len^2))
  dd <- sqrt((PX - (ax + tt * ex))^2 + (PY - (ay + tt * ey))^2)
  skip <- matrix(TRUE, n_edges, n)
  skip[cbind(seq_len(n_edges), ia)] <- FALSE
  skip[cbind(seq_len(n_edges), ib)] <- FALSE
  behind <- sum(pmax(0, node_d / 2 + 0.07 + edge_lw / 2 - dd) * skip)
  # labels clear of nodes, of each other and of every edge
  x0 <- P[, 1] + node_d / 2 + label_gap
  x1 <- x0 + label_w
  y0 <- P[, 2] - label_h / 2
  y1 <- P[, 2] + label_h / 2
  cx <- pmin(pmax(matrix(P[, 1], n, n, byrow = TRUE), x0), x1)
  cy <- pmin(pmax(matrix(P[, 2], n, n, byrow = TRUE), y0), y1)
  dn <- sqrt((cx - matrix(P[, 1], n, n, byrow = TRUE))^2 + (cy - matrix(P[, 2], n, n, byrow = TRUE))^2)
  diag(dn) <- Inf
  lab_node <- sum(pmax(0, node_d / 2 + 0.04 - dn))
  ox <- pmax(0, outer(x1, x1, pmin) - outer(x0, x0, pmax) + 0.04)
  oy <- pmax(0, outer(y1, y1, pmin) - outer(y0, y0, pmax) + 0.03)
  lab_lab <- sum(pmin(ox, oy)[upper.tri(ox)] * (ox * oy > 0)[upper.tri(ox)])
  SX <- as.vector(outer(ax, samples, function(a, s) a) + outer(ex, samples))
  SY <- as.vector(outer(ay, samples, function(a, s) a) + outer(ey, samples))
  inside <- outer(x0 - 0.03, SX, "<") & outer(x1 + 0.03, SX, ">") &
    outer(y0 - 0.025, SY, "<") & outer(y1 + 0.025, SY, ">")
  lab_edge <- sum(inside)
  hard <- 400 * (short + behind + lab_node + lab_lab) + 15 * lab_edge
  # soft: heavy pairs closest, nodes spread over the panel
  D <- as.matrix(dist(P))
  spring <- 20 * sum((0.1 + w^2) * len)
  repel <- 0.004 * sum(1 / (D[upper.tri(D)]^2 + 0.05))
  fill <- 1.5 * (PANEL_W - (max(x1) - min(P[, 1]))) + 1.5 * (PANEL_H - (max(P[, 2]) - min(P[, 2])))
  hard + spring + repel + fill
}

best_cost <- Inf
for (restart in 1:4) {
  P <- cbind(runif(n, x_lo, x_hi), runif(n, y_lo, y_hi))
  cur <- layout_cost(P)
  n_iter <- min(25000, round(1e7 / (n_edges * n)))
  for (it in seq_len(n_iter)) {
    frac <- it / n_iter
    temp <- 6 * (0.002 / 6)^frac
    step <- 0.6 * (0.02 / 0.6)^frac
    i <- sample.int(n, 1)
    Q <- P
    Q[i, ] <- c(min(x_hi[i], max(x_lo[i], P[i, 1] + rnorm(1, sd = step))),
                min(y_hi, max(y_lo, P[i, 2] + rnorm(1, sd = step))))
    new <- layout_cost(Q)
    if (new < cur || runif(1) < exp((cur - new) / temp)) {
      P <- Q
      cur <- new
    }
  }
  if (cur < best_cost) {
    best_cost <- cur
    pos <- P
  }
}

nodes <- tibble::tibble(node = node_ids, x = pos[, 1], y = pos[, 2], group = factor(node_group, levels = group_levels))
edges <- df |>
  mutate(
    x    = nodes$x[ia], y    = nodes$y[ia],
    xend = nodes$x[ib], yend = nodes$y[ib]
  )

p <- ggplot() +
  geom_segment(
    data = edges,
    aes(x = x, y = y, xend = xend, yend = yend, linewidth = .data[[WEIGHT]]),
    color = EDGE_GRAY, alpha = 0.8, lineend = "round"
  ) +
  geom_point(
    data = nodes, aes(x = x, y = y, fill = group),
    shape = 21, size = NODE_SIZE, color = PAGE_BG, stroke = 0.5
  ) +
  geom_text(
    data = nodes, aes(x = x + node_d / 2 + label_gap, y = y, label = node),
    color = INK, size = LABEL_SIZE, fontface = "bold", hjust = 0
  ) +
  scale_fill_manual(values = group_colors, name = "Division", guide = guide_legend(order = 1)) +
  scale_linewidth_continuous(
    range = LW_RANGE, breaks = c(100, 300, 600), name = WEIGHT,
    guide = guide_legend(order = 2, override.aes = list(alpha = 0.8, colour = EDGE_GRAY))
  ) +
  coord_fixed(xlim = c(0, PANEL_W), ylim = c(0, PANEL_H), expand = FALSE) +
  labs(title = "Company Messages · network-weighted · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    legend.background = element_rect(fill = PAGE_BG, color = NA, linewidth = 0),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 9),
    legend.title      = element_text(color = INK, size = 10),
    legend.key.width  = unit(1.0, "cm"),
    legend.justification = "center",
    plot.margin       = margin(10, 10, 10, 10, "pt")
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

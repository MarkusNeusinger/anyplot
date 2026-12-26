#' anyplot.ai
#' network-force-directed: Force-Directed Graph
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26
library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE       <- "Source service"  # role: source
TARGET       <- "Target service"  # role: target
WEIGHT       <- "Call weight"     # role: weight
SOURCE_GROUP <- "Layer"           # role: source_group
TARGET_GROUP <- "Target layer"    # role: target_group

# Data: replace this block with your own edge list, for example df <- read.csv("edges.csv", check.names = FALSE)
set.seed(42)
layers <- list(
  Frontend = c("web", "mobile", "admin", "embed", "portal", "kiosk", "docs", "sdk", "cli"),
  Backend  = c("auth", "users", "orders", "payments", "notify", "search", "catalog", "pricing", "shipping"),
  Data     = c("db-primary", "db-replica", "cache", "queue", "warehouse", "lake", "etl", "backup", "index"),
  Infra    = c("gateway", "lb", "cdn", "dns", "monitor", "logging", "secrets", "ci", "registry")
)
layer_of <- setNames(rep(names(layers), times = lengths(layers)), unlist(layers, use.names = FALSE))

# Within-layer edges: a ring plus a handful of random chords per layer
intra_edges <- bind_rows(lapply(layers, function(ids) {
  n <- length(ids)
  ring <- tibble::tibble(from = ids, to = ids[c(2:n, 1)])
  chord_i <- sample.int(n, size = round(n * 0.55))
  chords <- tibble::tibble(
    from = ids[chord_i],
    to   = ids[sapply(chord_i, function(i) sample(setdiff(seq_len(n), i), 1))]
  )
  bind_rows(ring, chords)
}))

# Cross-layer edges: calls that cross architectural boundaries
bridge_edges <- tibble::tibble(
  from = c("web", "mobile", "admin", "gateway", "gateway", "gateway", "auth",
           "orders", "payments", "catalog", "search", "notify", "orders",
           "etl", "warehouse", "ci", "monitor", "secrets", "cdn", "lb"),
  to   = c("gateway", "gateway", "gateway", "auth", "users", "orders", "cache",
           "db-primary", "db-primary", "index", "index", "queue", "queue",
           "warehouse", "lake", "registry", "logging", "auth", "web", "gateway")
)

edges <- bind_rows(intra_edges, bridge_edges) %>%
  mutate(pair_key = ifelse(from < to, paste(from, to), paste(to, from))) %>%
  distinct(pair_key, .keep_all = TRUE) %>%
  filter(from != to) %>%
  select(from, to)

df <- tibble::tibble(
  !!SOURCE       := edges$from,
  !!TARGET       := edges$to,
  !!WEIGHT       := sample(1:5, nrow(edges), replace = TRUE),
  !!SOURCE_GROUP := unname(layer_of[edges$from]),
  !!TARGET_GROUP := unname(layer_of[edges$to])
)

# Plot: reads only df and the constants above
# Nodes are the distinct endpoints; each takes the group of the side it appears on
nodes <- bind_rows(
  tibble::tibble(id = df[[SOURCE]], cluster = df[[SOURCE_GROUP]]),
  tibble::tibble(id = df[[TARGET]], cluster = df[[TARGET_GROUP]])
) %>%
  filter(!is.na(id)) %>%
  distinct(id, .keep_all = TRUE) %>%
  mutate(cluster = factor(cluster, levels = unique(c(df[[SOURCE_GROUP]], df[[TARGET_GROUP]]))))
degree <- table(c(df[[SOURCE]], df[[TARGET]]))
nodes$degree <- as.numeric(degree[nodes$id])
nodes$degree[is.na(nodes$degree)] <- 0

# --- Label geometry (layout units are scaled to inches from the node spread) --
# The three best-connected services of each layer carry their name right beside the node.
hub_idx <- nodes %>%
  mutate(row = row_number()) %>%
  group_by(cluster) %>%
  slice_max(degree, n = 3, with_ties = FALSE) %>%
  ungroup() %>%
  arrange(desc(degree)) %>%
  pull(row)
dirs <- list(c(1, 0), c(-1, 0), c(0, 1), c(0, -1), c(1, 1), c(-1, 1), c(1, -1), c(-1, -1))

# Picks, for every hub in turn, the side and distance whose name clears all nodes and
# earlier names and crosses the fewest lines; returns the boxes and the number of clashes.
place_labels <- function(x, y, from_i, to_i, with_lines) {
  unit_in <- max((diff(range(x)) + 0.3) / 6.0, (diff(range(y)) + 0.3) / 3.5)
  deg_rng <- max(diff(range(nodes$degree)), 1)
  radius  <- (3.2 + (nodes$degree - min(nodes$degree)) / deg_rng * 4) * 0.0165 * unit_in
  pad     <- 0.02 * unit_in
  label_h <- 0.15 * unit_in
  tt      <- seq(0, 1, length.out = 25)
  placed  <- list(); choice <- list(); clashes <- 0
  for (i in hub_idx) {
    w <- nchar(nodes$id[i]) * 0.097 * unit_in
    best <- NULL; best_cost <- Inf; best_clash <- 0
    for (cand in seq_len(length(dirs) * 3)) {
      d   <- dirs[[(cand - 1) %% length(dirs) + 1]]
      gm  <- c(1, 2, 3.2)[(cand - 1) %/% length(dirs) + 1]
      gap <- radius[i] + 0.035 * unit_in * gm
      x0  <- if (d[1] > 0) x[i] + gap else if (d[1] < 0) x[i] - gap - w else x[i] - w / 2
      y0  <- if (d[2] > 0) y[i] + gap * 0.6 else if (d[2] < 0) y[i] - gap * 0.6 - label_h else y[i] - label_h / 2
      rr  <- c(x0, y0, x0 + w, y0 + label_h)
      ddx <- pmax(rr[1] - x, 0, x - rr[3]); ddy <- pmax(rr[2] - y, 0, y - rr[4])
      clash <- sum(sqrt(ddx^2 + ddy^2) < radius + pad)
      for (o in placed) {
        clash <- clash + (rr[1] < o[3] + pad && rr[3] > o[1] - pad && rr[2] < o[4] + pad && rr[4] > o[2] - pad)
      }
      # A name stacked close to another hub's name reads as one label: soft cost
      near <- 0
      for (o in placed) {
        near <- near + (rr[1] < o[3] + 3 * pad && rr[3] > o[1] - 3 * pad && rr[2] < o[4] + 3 * pad && rr[4] > o[2] - 3 * pad)
      }
      cost <- clash * 100 + near * 3 + abs(d[2]) * 0.2 + (d[1] <= 0) * 0.1 + gm * 0.3
      if (with_lines && length(from_i) > 0) {
        sx <- outer(tt, x[to_i] - x[from_i]) + rep(x[from_i], each = length(tt))
        sy <- outer(tt, y[to_i] - y[from_i]) + rep(y[from_i], each = length(tt))
        hit <- sx > rr[1] & sx < rr[3] & sy > rr[2] & sy < rr[4]
        cost <- cost + sum(colSums(hit) > 0) * 0.5
      }
      if (cost < best_cost) { best_cost <- cost; best <- list(rr = rr, d = d); best_clash <- clash }
    }
    placed[[length(placed) + 1]] <- best$rr
    choice[[length(choice) + 1]] <- best$d
    clashes <- clashes + best_clash
  }
  list(boxes = do.call(rbind, placed), dirs = choice, clashes = clashes, unit_in = unit_in)
}

# --- Force-directed layout (Fruchterman-Reingold) ---------------------------
# The layout box is wider than tall so the network fills the panel left of the legends.
# Late in each run an extra force pushes every node off the lines it does not join.
# Several random starts run; the one with the fewest lines behind nodes, the roomiest
# names and the best fit wins.
n_nodes  <- nrow(nodes)
ASPECT   <- 1.45
k_ideal  <- sqrt(4 * ASPECT / max(n_nodes, 1))
from_idx <- match(df[[SOURCE]], nodes$id)
to_idx   <- match(df[[TARGET]], nodes$id)
linked   <- !is.na(from_idx) & !is.na(to_idx)
from_idx <- from_idx[linked]
to_idx   <- to_idx[linked]
n_iter   <- 500
clear_r  <- 0.13
n_starts <- max(2, min(60, floor(216000 / (n_nodes * max(length(from_idx), 1)))))  # fewer starts on bigger tables
best_pos <- NULL
best_score <- Inf

for (start in seq_len(n_starts)) {
  pos  <- cbind(runif(n_nodes, -ASPECT, ASPECT), runif(n_nodes, -1, 1))
  temp <- 0.15
  for (iter in seq_len(n_iter)) {
    dx   <- outer(pos[, 1], pos[, 1], "-")
    dy   <- outer(pos[, 2], pos[, 2], "-")
    dist <- sqrt(dx^2 + dy^2)
    diag(dist) <- Inf
    repulse <- (k_ideal^2) / dist
    disp    <- cbind(rowSums(repulse * dx / dist), rowSums(repulse * dy / dist))

    if (length(from_idx) > 0) {
      edge_dx   <- pos[from_idx, 1] - pos[to_idx, 1]
      edge_dy   <- pos[from_idx, 2] - pos[to_idx, 2]
      edge_dist <- pmax(sqrt(edge_dx^2 + edge_dy^2), 1e-6)
      attract   <- (edge_dist^2) / k_ideal
      attract_x <- (edge_dx / edge_dist) * attract
      attract_y <- (edge_dy / edge_dist) * attract

      for (e in seq_along(from_idx)) {
        disp[from_idx[e], 1] <- disp[from_idx[e], 1] - attract_x[e]
        disp[from_idx[e], 2] <- disp[from_idx[e], 2] - attract_y[e]
        disp[to_idx[e], 1]   <- disp[to_idx[e], 1] + attract_x[e]
        disp[to_idx[e], 2]   <- disp[to_idx[e], 2] + attract_y[e]
      }

      # Distance of every node (rows) to every segment (columns), own endpoints excluded
      ax <- pos[from_idx, 1]; ay <- pos[from_idx, 2]
      ex <- pos[to_idx, 1] - ax; ey <- pos[to_idx, 2] - ay
      len2 <- pmax(ex^2 + ey^2, 1e-9)
      px <- outer(pos[, 1], ax, "-"); py <- outer(pos[, 2], ay, "-")
      t  <- pmin(pmax((px * rep(ex, each = n_nodes) + py * rep(ey, each = n_nodes)) /
                        rep(len2, each = n_nodes), 0), 1)
      cx <- px - t * rep(ex, each = n_nodes); cy <- py - t * rep(ey, each = n_nodes)
      d  <- pmax(sqrt(cx^2 + cy^2), 1e-6)
      own <- outer(seq_len(n_nodes), from_idx, "==") | outer(seq_len(n_nodes), to_idx, "==")
      if (iter > n_iter * 0.4) {
        push <- ifelse(own | d >= clear_r, 0, (clear_r - d) * 2)
        disp <- disp + cbind(rowSums(push * cx / d), rowSums(push * cy / d)) * 4
      }
    }

    disp_len <- pmax(sqrt(rowSums(disp^2)), 1e-6)
    step     <- pmin(disp_len, temp)
    pos      <- pos + (disp / disp_len) * step
    temp     <- temp * 0.99
  }
  behind <- if (length(from_idx) > 0) sum(!own & d < clear_r) else 0
  ratio  <- diff(range(pos[, 1])) / max(diff(range(pos[, 2])), 1e-6)
  crowd  <- sum(dist < 0.2) / 2
  names_clash <- place_labels(pos[, 1], pos[, 2], from_idx, to_idx, FALSE)$clashes
  score  <- behind + crowd * 2 + names_clash * 5 + abs(log(ratio / ASPECT)) * 3
  if (score < best_score) { best_score <- score; best_pos <- pos }
}
pos <- best_pos

nodes$x <- pos[, 1]
nodes$y <- pos[, 2]

edge_positions <- df %>%
  left_join(nodes %>% select(id, x, y), by = setNames("id", SOURCE)) %>%
  left_join(nodes %>% select(id, xend = x, yend = y), by = setNames("id", TARGET)) %>%
  filter(!is.na(x), !is.na(xend))

# --- Labels -----------------------------------------------------------------
placement <- place_labels(nodes$x, nodes$y, from_idx, to_idx, TRUE)
label_box <- placement$boxes
unit_in   <- placement$unit_in
hub_nodes <- nodes[hub_idx, ]
side      <- vapply(placement$dirs, function(d) d[1], numeric(1))
hub_nodes$hj <- ifelse(side > 0, 0, ifelse(side < 0, 1, 0.5))
hub_nodes$lx <- ifelse(side > 0, label_box[, 1], ifelse(side < 0, label_box[, 3], (label_box[, 1] + label_box[, 3]) / 2))
hub_nodes$ly <- (label_box[, 2] + label_box[, 4]) / 2

# Page-colored halo: the name repeated around its position, so lines fade out behind the letters
halo_ring <- expand.grid(a = seq(0, 2 * pi, length.out = 13)[-13], r = c(0.012, 0.024) * unit_in)
halo <- do.call(rbind, lapply(seq_len(nrow(halo_ring)), function(i) {
  transform(hub_nodes, lx = lx + halo_ring$r[i] * cos(halo_ring$a[i]),
            ly = ly + halo_ring$r[i] * sin(halo_ring$a[i]))
}))

# --- Plot ---------------------------------------------------------------
p <- ggplot() +
  geom_segment(
    data = edge_positions,
    aes(x = x, y = y, xend = xend, yend = yend, linewidth = .data[[WEIGHT]]),
    color = INK_MUTED, alpha = 0.35, lineend = "round"
  ) +
  geom_text(data = halo, aes(x = lx, y = ly, label = id, hjust = hj),
            color = PAGE_BG, size = 3.4, fontface = "bold", vjust = 0.5) +
  geom_point(
    data = nodes,
    aes(x = x, y = y, color = cluster, size = degree)
  ) +
  geom_text(data = hub_nodes, aes(x = lx, y = ly, label = id, hjust = hj),
            color = INK, size = 3.4, fontface = "bold", vjust = 0.5) +
  geom_blank(data = data.frame(x = c(label_box[, 1], label_box[, 3]),
                               y = c(label_box[, 2], label_box[, 4])), aes(x = x, y = y)) +
  scale_color_manual(values = IMPRINT_PALETTE, name = SOURCE_GROUP,
                     guide = guide_legend(order = 1, override.aes = list(size = 5))) +
  scale_size_continuous(range = c(3.2, 7.2), name = "Connections (degree)",
                        guide = guide_legend(order = 2, override.aes = list(color = INK_SOFT))) +
  scale_linewidth_continuous(range = c(0.3, 1.4), name = WEIGHT,
                             guide = guide_legend(order = 3, override.aes = list(alpha = 0.8, color = INK_SOFT))) +
  scale_x_continuous(expand = expansion(mult = 0.02)) +
  scale_y_continuous(expand = expansion(mult = 0.04)) +
  coord_equal() +
  labs(title = "network-force-directed · r · ggplot2 · anyplot.ai",
       caption = "Line = calls between two services") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 12)),
    plot.caption      = element_text(color = INK_SOFT, size = 9, hjust = 0.5, margin = margin(t = 8)),
    legend.position   = "right",
    legend.title      = element_text(color = INK, size = 10),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    plot.margin       = margin(15, 15, 15, 15)
  )

# --- Save ---------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

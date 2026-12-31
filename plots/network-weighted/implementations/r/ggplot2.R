#' anyplot.ai
#' network-weighted: Weighted Network Graph with Edge Thickness
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-31

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE   <- "Department A"           # role: source
TARGET   <- "Department B"           # role: target
WEIGHT   <- "Messages per week"      # role: weight
SRC_GRP  <- "Division A"             # role: source_group
TGT_GRP  <- "Division B"             # role: target_group

# Data: replace this block with your own edge table, for example df <- read.csv("messages.csv", check.names = FALSE)
set.seed(42)
edge_rows <- tibble::tribble(
  ~a,               ~ga,              ~b,               ~gb,              ~w,
  "Design",         "Product",        "Engineering",    "Product",        610,
  "Engineering",    "Product",        "Quality",        "Product",        480,
  "Research",       "Product",        "Engineering",    "Product",        350,
  "Design",         "Product",        "Research",       "Product",        220,
  "Design",         "Product",        "Quality",        "Product",        150,
  "Sales",          "Market",         "Marketing",      "Market",         590,
  "Sales",          "Market",         "Support",        "Market",         440,
  "Sales",          "Market",         "Partnerships",   "Market",         340,
  "Marketing",      "Market",         "Partnerships",   "Market",         230,
  "Marketing",      "Market",         "Support",        "Market",         160,
  "Finance",        "Administration", "Legal",          "Administration", 300,
  "Finance",        "Administration", "People",         "Administration", 250,
  "Legal",          "Administration", "People",         "Administration", 180,
  "Manufacturing",  "Operations",     "Logistics",      "Operations",     560,
  "Procurement",    "Operations",     "Manufacturing",  "Operations",     430,
  "Logistics",      "Operations",     "Procurement",    "Operations",     330,
  "Facilities",     "Operations",     "Manufacturing",  "Operations",     210,
  "Facilities",     "Operations",     "Logistics",      "Operations",     150,
  "Design",         "Product",        "Marketing",      "Market",         120,
  "Research",       "Product",        "Partnerships",   "Market",          60,
  "Partnerships",   "Market",         "Legal",          "Administration",  50,
  "Support",        "Market",         "People",         "Administration", 100,
  "Finance",        "Administration", "Procurement",    "Operations",      90,
  "People",         "Administration", "Facilities",     "Operations",      70,
  "Quality",        "Product",        "Facilities",     "Operations",      80,
  "Engineering",    "Product",        "Manufacturing",  "Operations",     140
)
df <- tibble::tibble(
  !!SOURCE  := edge_rows$a,
  !!SRC_GRP := edge_rows$ga,
  !!TARGET  := edge_rows$b,
  !!TGT_GRP := edge_rows$gb,
  !!WEIGHT  := edge_rows$w
)

# Plot: reads only df and the constants above
# Spring layout (Fruchterman-Reingold): heavier edges pull their nodes closer;
# every division starts in its own corner of the canvas
node_ids <- unique(c(df[[SOURCE]], df[[TARGET]]))
n <- length(node_ids)
ia <- match(df[[SOURCE]], node_ids)
ib <- match(df[[TARGET]], node_ids)
w  <- df[[WEIGHT]] / max(df[[WEIGHT]], na.rm = TRUE)
w[is.na(w)] <- 0
node_group <- c(df[[SRC_GRP]], df[[TGT_GRP]])[match(node_ids, c(df[[SOURCE]], df[[TARGET]]))]
groups <- unique(c(df[[SRC_GRP]], df[[TGT_GRP]]))
g_idx <- match(node_group, groups)
g_ang <- pi / 4 + 2 * pi * (seq_along(groups) - 1) / length(groups)
anchor <- cbind(2.6 * cos(g_ang), sin(g_ang))[g_idx, , drop = FALSE]
pos <- anchor + matrix(rnorm(2 * n, sd = 0.15), n, 2)
k <- 1.2
temp <- 0.3
for (iter in 1:500) {
  disp <- matrix(0, n, 2)
  for (i in 1:n) {
    d <- matrix(pos[i, ], n, 2, byrow = TRUE) - pos
    dist <- pmax(sqrt(rowSums(d^2)), 1e-6)
    disp[i, ] <- colSums(d / dist * (k^2 / dist) * (seq_len(n) != i))
  }
  for (e in seq_along(ia)) {
    d <- pos[ia[e], ] - pos[ib[e], ]
    dist <- max(sqrt(sum(d^2)), 1e-6)
    f <- (dist^2 / k) * (0.5 + 3 * w[e]^2) * d / dist
    disp[ia[e], ] <- disp[ia[e], ] - f
    disp[ib[e], ] <- disp[ib[e], ] + f
  }
  disp <- disp - 0.2 * (pos - anchor)
  len <- pmax(sqrt(rowSums(disp^2)), 1e-6)
  pos <- pos + disp / len * pmin(len, temp)
  temp <- temp * 0.99
}
pos[, 1] <- pos[, 1] * 1.3  # widen the layout to the landscape canvas
nodes <- tibble::tibble(node = node_ids, group = factor(node_group, levels = groups),
                        x = pos[, 1], y = pos[, 2])

# Each name sits beside its node, on the side (right, left, above or below) where
# it touches the fewest edges, nodes and other names
LABEL_W <- 0.1; LABEL_H <- 0.2; GAP <- 0.24
cand <- list(c(1, 0), c(-1, 0), c(0, 1), c(0, -1), c(1, 1), c(1, -1), c(-1, 1), c(-1, -1))
seg_hits_box <- function(a, b, box) {
  t <- seq(0, 1, length.out = 60)
  px <- a[1] + t * (b[1] - a[1]); py <- a[2] + t * (b[2] - a[2])
  any(px > box[1] & px < box[2] & py > box[3] & py < box[4])
}
label_box <- function(i, cd) {
  wd <- LABEL_W * nchar(node_ids[i])
  x0 <- pos[i, 1] + cd[1] * GAP; y0 <- pos[i, 2] + cd[2] * GAP
  xs <- if (cd[1] > 0) c(x0, x0 + wd) else if (cd[1] < 0) c(x0 - wd, x0) else c(x0 - wd / 2, x0 + wd / 2)
  ys <- if (cd[2] > 0) c(y0, y0 + LABEL_H) else if (cd[2] < 0) c(y0 - LABEL_H, y0) else c(y0 - LABEL_H / 2, y0 + LABEL_H / 2)
  c(xs, ys)
}
choice <- integer(n)
boxes <- vector("list", n)
for (i in order(-tabulate(c(ia, ib), n))) {
  costs <- sapply(seq_along(cand), \(c_i) {
    bx <- label_box(i, cand[[c_i]])
    hit_e <- sum(sapply(seq_along(ia), \(e) seg_hits_box(pos[ia[e], ], pos[ib[e], ], bx)))
    hit_n <- sum(pos[-i, 1] > bx[1] - 0.1 & pos[-i, 1] < bx[2] + 0.1 & pos[-i, 2] > bx[3] - 0.1 & pos[-i, 2] < bx[4] + 0.1)
    hit_l <- sum(vapply(Filter(Negate(is.null), boxes), \(o) bx[1] < o[2] && bx[2] > o[1] && bx[3] < o[4] && bx[4] > o[3], logical(1)))
    10 * hit_e + 10 * hit_n + 20 * hit_l + (c_i - 1) * 0.1
  })
  choice[i] <- which.min(costs)
  boxes[[i]] <- label_box(i, cand[[choice[i]]])
}
cd_m <- do.call(rbind, cand[choice])
nodes <- nodes |> mutate(
  label_x = x + cd_m[, 1] * GAP, label_y = y + cd_m[, 2] * GAP,
  hj = ifelse(cd_m[, 1] > 0, 0, ifelse(cd_m[, 1] < 0, 1, 0.5)),
  vj = ifelse(cd_m[, 2] > 0, 0, ifelse(cd_m[, 2] < 0, 1, 0.5))
)

edges <- df |>
  mutate(
    x    = nodes$x[ia], y    = nodes$y[ia],
    xend = nodes$x[ib], yend = nodes$y[ib]
  )

p <- ggplot() +
  geom_segment(
    data = edges,
    aes(x = x, y = y, xend = xend, yend = yend, linewidth = .data[[WEIGHT]]),
    color = INK_MUTED, alpha = 0.85, lineend = "butt"
  ) +
  geom_point(data = nodes, aes(x = x, y = y, color = group), size = 6) +
  geom_text(
    data = nodes,
    aes(x = label_x, y = label_y, label = node, hjust = hj, vjust = vj),
    color = INK, size = 3.6
  ) +
  scale_color_manual(values = IMPRINT_PALETTE, name = "Division") +
  scale_linewidth_continuous(
    range = c(0.4, 4), breaks = \(lim) pretty(lim, n = 3), name = WEIGHT,
    guide = guide_legend(override.aes = list(alpha = 0.85, colour = INK_MUTED))
  ) +
  coord_equal(expand = TRUE, clip = "off") +
  scale_x_continuous(expand = expansion(mult = c(0.06, 0.2))) +
  scale_y_continuous(expand = expansion(mult = 0.04)) +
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
    legend.key.width  = unit(1.2, "cm"),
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

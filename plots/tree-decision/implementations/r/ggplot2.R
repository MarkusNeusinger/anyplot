#' anyplot.ai
#' tree-decision: Decision Tree Visualization with Probabilities
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-04

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette positions used
COL_DEC  <- "#009E73"  # position 1 — decision nodes (brand green)
COL_CHC  <- "#C475FD"  # position 2 — chance nodes (violet)
COL_TERM <- "#4467A3"  # position 3 — terminal nodes (blue)
CHC_INK  <- "#1A1A17"  # dark text on the light violet chance nodes, both themes

# Columns: set these to your table's column names
NODE_ID      <- "node_id"       # role: node_id
NODE_TYPE    <- "node_type"     # role: node_type
PARENT_ID    <- "parent_id"     # role: parent_id
BRANCH_LABEL <- "branch_label"  # role: branch_label
PROBABILITY  <- "probability"   # role: probability
PAYOFF       <- "payoff"        # role: payoff
EMV          <- "emv"           # role: emv
PRUNED       <- "pruned"        # role: pruned

# Data: replace this block with your own tree, for example df <- read.csv("tree.csv")
# Tech startup product launch decision tree, one row per node (parents before children):
# Launch vs. Skip (Skip = license the idea out), market Strong vs. Weak, then Expand vs. Maintain
set.seed(42)
df <-tibble::tibble(
  !!NODE_ID      := c("D0", "C0", "C2", "D1", "T4", "T1", "C1", "T5", "T6", "T2", "T3"),
  !!NODE_TYPE    := c("decision", "chance", "chance", "decision", "terminal", "terminal",
                      "chance", "terminal", "terminal", "terminal", "terminal"),
  !!PARENT_ID    := c(NA, "D0", "D0", "C0", "C0", "D1", "D1", "C2", "C2", "C1", "C1"),
  !!BRANCH_LABEL := c(NA, "Launch", "Skip", "Strong", "Weak", "Expand", "Maintain",
                      "Partner", "None", "Steady", "Slump"),
  !!PROBABILITY  := c(NA, NA, NA, 0.6, 0.4, NA, NA, 0.5, 0.5, 0.7, 0.3),
  !!PAYOFF       := c(NA, NA, NA, NA, 20, 300, NA, 60, 0, 150, 90),
  !!PRUNED       := c(FALSE, FALSE, TRUE, FALSE, FALSE, FALSE, TRUE, TRUE, TRUE, TRUE, TRUE)
)

# EMV rollback: terminals carry their payoff, chance nodes the probability-weighted sum
# of their children, decision nodes the best child; children come after their parents
value <- df[[PAYOFF]]
for (i in rev(seq_len(nrow(df)))) {
  kids <- which(df[[PARENT_ID]] == df[[NODE_ID]][i])
  if (df[[NODE_TYPE]][i] == "chance") value[i] <- sum(df[[PROBABILITY]][kids] * value[kids])
  if (df[[NODE_TYPE]][i] == "decision") value[i] <- max(value[kids])
}
df[[EMV]] <- ifelse(is.na(df[[PAYOFF]]), value, NA)

# Plot: layout and drawing read only df and the constants above
# Node kinds in order of first appearance: the root is a decision, the first leaf a terminal
is_term <- !(df[[NODE_ID]] %in% df[[PARENT_ID]])
is_dec  <- !is_term & df[[NODE_TYPE]] == df[[NODE_TYPE]][1]
is_chc  <- !is_term & !is_dec
dead    <- df[[PRUNED]]

# Tree layout: x steps with depth, y is the hand-placed row of each node
depth <- integer(nrow(df))
for (i in seq_len(nrow(df))[-1]) depth[i] <- depth[match(df[[PARENT_ID]][i], df[[NODE_ID]])] + 1
y_pos <- c(D0 = -0.1, C0 = 0.8, C2 = -0.9, D1 = 1.5, T4 = 0.0, T1 = 2.2, C1 = 0.9,
           T5 = -0.5, T6 = -1.3, T2 = 1.3, T3 = 0.5)
nodes <- data.frame(
  x      = 1.0 + 1.9 * depth,
  y      = unname(y_pos[df[[NODE_ID]]]),
  pay    = df[[PAYOFF]],
  emv_lbl = ifelse(is.na(df[[EMV]]), NA, paste0("$", round(df[[EMV]]), "K")),
  dec = is_dec, chc = is_chc, term = is_term, dead = dead
)

# Edges run from each node's parent; chance branches carry their probability
ch  <- which(!is.na(df[[PARENT_ID]]))
par <- match(df[[PARENT_ID]][ch], df[[NODE_ID]])
edges <- data.frame(
  label  = ifelse(is.na(df[[PROBABILITY]][ch]), df[[BRANCH_LABEL]][ch],
                  paste0("p=", df[[PROBABILITY]][ch], "\n", df[[BRANCH_LABEL]][ch])),
  dead   = dead[ch],
  # the double strike marks a rejected option of a decision node
  mark   = dead[ch] & is_dec[par],
  x0 = nodes$x[par], y0 = nodes$y[par], x1 = nodes$x[ch], y1 = nodes$y[ch]
)

# Branch label at 38% from source; offset above/below the line depending on slope
edges$lx <- edges$x0 + 0.38 * (edges$x1 - edges$x0)
edges$ly <- edges$y0 + 0.38 * (edges$y1 - edges$y0)
edges$dy <- ifelse(edges$y1 >= edges$y0, 0.27, -0.27)

# Pruned-mark position at 70% from source
edges$px <- edges$x0 + 0.70 * (edges$x1 - edges$x0)
edges$py <- edges$y0 + 0.70 * (edges$y1 - edges$y0)

# Right-pointing triangle polygons for terminal nodes
hw <- 0.14
term_rows <- which(nodes$term)
tri_frames <- lapply(seq_along(term_rows), function(i) {
  ni <- term_rows[i]
  data.frame(
    x      = c(nodes$x[ni] - hw, nodes$x[ni] - hw, nodes$x[ni] + hw),
    y      = c(nodes$y[ni] - hw * 0.85, nodes$y[ni] + hw * 0.85, nodes$y[ni]),
    dead   = nodes$dead[ni],
    grp    = i
  )
})
tri_data <- do.call(rbind, tri_frames)

# Subsets for conditional styling
e_live  <- edges[!edges$dead, ]
e_dead  <- edges[edges$dead, ]
e_mark  <- edges[edges$mark, ]
t_live  <- tri_data[!tri_data$dead, ]
t_dead  <- tri_data[tri_data$dead, ]
n_dec   <- nodes[nodes$dec, ]
n_chc   <- nodes[nodes$chc & !nodes$dead, ]
n_chcd  <- nodes[nodes$chc &  nodes$dead, ]
n_emv   <- nodes[nodes$dec, ]
n_emvc  <- nodes[nodes$chc & !nodes$dead, ]
n_emvcd <- nodes[nodes$chc &  nodes$dead, ]
n_paylv <- nodes[nodes$term & !nodes$dead, ]
n_paydt <- nodes[nodes$term &  nodes$dead, ]

KEY_Y <- -1.85

# Faded fills for pruned nodes: opaque blends toward the page so edges never show through
fade <- function(col, amount) {
  rgb(t(col2rgb(col) * (1 - amount) + col2rgb(PAGE_BG) * amount), maxColorValue = 255)
}
FADE_CHC  <- fade(COL_CHC, 0.65)
FADE_TERM <- fade(COL_TERM, 0.70)

p <- ggplot() +
  # Edges: active
  geom_segment(
    data = e_live,
    aes(x = x0, y = y0, xend = x1, yend = y1),
    color = INK_SOFT, linewidth = 1.0
  ) +
  # Edges: pruned (dashed, muted)
  geom_segment(
    data = e_dead,
    aes(x = x0, y = y0, xend = x1, yend = y1),
    color = INK_MUTED, linewidth = 0.5, linetype = "dashed", alpha = 0.55
  ) +
  # Terminal triangles: active
  geom_polygon(
    data = t_live,
    aes(x = x, y = y, group = grp),
    fill = COL_TERM, color = INK_SOFT
  ) +
  # Terminal triangles: pruned (faded)
  geom_polygon(
    data = t_dead,
    aes(x = x, y = y, group = grp),
    fill = FADE_TERM, color = INK_MUTED
  ) +
  # Chance nodes (circles): active and pruned
  geom_point(
    data = n_chc,
    aes(x = x, y = y),
    shape = 21, size = 14.5, fill = COL_CHC, color = INK_SOFT, stroke = 0.5
  ) +
  geom_point(
    data = n_chcd,
    aes(x = x, y = y),
    shape = 21, size = 14.5, fill = FADE_CHC, color = INK_MUTED, stroke = 0.5
  ) +
  # Decision nodes (squares)
  geom_point(
    data = n_dec,
    aes(x = x, y = y),
    shape = 22, size = 14.5, fill = COL_DEC, color = INK_SOFT, stroke = 0.5
  ) +
  # EMV values inside decision/chance nodes
  geom_text(
    data = n_emv,
    aes(x = x, y = y, label = emv_lbl),
    color = "white", size = 2.7, fontface = "bold"
  ) +
  geom_text(
    data = n_emvc,
    aes(x = x, y = y, label = emv_lbl),
    color = CHC_INK, size = 2.7, fontface = "bold"
  ) +
  geom_text(
    data = n_emvcd,
    aes(x = x, y = y, label = emv_lbl),
    color = INK_SOFT, size = 2.7, fontface = "bold"
  ) +
  # Branch labels: active
  geom_label(
    data = e_live,
    aes(x = lx, y = ly + dy, label = label),
    color = INK_SOFT, fill = ELEVATED_BG, size = 2.9, lineheight = 0.85,
    label.padding = unit(0.13, "lines"), linewidth = 0
  ) +
  # Branch labels: pruned
  geom_label(
    data = e_dead,
    aes(x = lx, y = ly + dy, label = label),
    color = INK_MUTED, fill = ELEVATED_BG, size = 2.9, lineheight = 0.85,
    label.padding = unit(0.13, "lines"), linewidth = 0
  ) +
  # Double-strike pruned mark on the rejected options
  geom_text(
    data = e_mark,
    aes(x = px, y = py),
    label = "//", color = INK_MUTED, size = 3.8
  ) +
  # Payoff labels: active terminals (right of triangle)
  geom_text(
    data = n_paylv,
    aes(x = x + hw + 0.09, y = y, label = paste0("$", pay, "K")),
    color = INK, size = 3.4, fontface = "bold", hjust = 0
  ) +
  # Payoff labels: pruned terminals
  geom_text(
    data = n_paydt,
    aes(x = x + hw + 0.09, y = y, label = paste0("$", pay, "K")),
    color = INK_MUTED, size = 3.2, hjust = 0, alpha = 0.6
  ) +
  # Key: Decision node
  annotate("point", x = 1.0, y = KEY_Y, shape = 22, size = 5,
           fill = COL_DEC, color = INK_SOFT) +
  annotate("text", x = 1.18, y = KEY_Y, label = "Decision",
           hjust = 0, size = 3.0, color = INK_SOFT) +
  # Key: Chance node
  annotate("point", x = 2.75, y = KEY_Y, shape = 21, size = 5,
           fill = COL_CHC, color = INK_SOFT) +
  annotate("text", x = 2.93, y = KEY_Y, label = "Chance",
           hjust = 0, size = 3.0, color = INK_SOFT) +
  # Key: Terminal node (small right-pointing triangle)
  annotate("polygon",
           x = c(4.35 - 0.07, 4.35 - 0.07, 4.35 + 0.07),
           y = c(KEY_Y - 0.06, KEY_Y + 0.06, KEY_Y),
           fill = COL_TERM, color = INK_SOFT) +
  annotate("text", x = 4.50, y = KEY_Y, label = "Terminal",
           hjust = 0, size = 3.0, color = INK_SOFT) +
  # Key: pruned (rejected) branch, dashed with the double strike
  annotate("segment", x = 5.95, xend = 6.55, y = KEY_Y, yend = KEY_Y,
           color = INK_MUTED, linewidth = 0.5, linetype = "dashed", alpha = 0.7) +
  annotate("text", x = 6.25, y = KEY_Y, label = "//", color = INK_MUTED, size = 3.8) +
  annotate("text", x = 6.70, y = KEY_Y, label = "Pruned (rejected)",
           hjust = 0, size = 3.0, color = INK_SOFT) +
  coord_cartesian(xlim = c(0.35, 9.9), ylim = c(-2.15, 2.65), expand = FALSE) +
  labs(title = "tree-decision · r · ggplot2 · anyplot.ai") +
  theme_void() +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(
      color = INK, size = 12, hjust = 0.5,
      margin = margin(t = 14, b = 8)
    ),
    plot.margin = margin(t = 5, r = 40, b = 20, l = 10)
  )

ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

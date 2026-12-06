#' anyplot.ai
#' parallel-categories-basic: Basic Parallel Categories Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
NODE_WIDTH <- 0.055  # half-width of a category segment, in axis units
GAP_SHARE  <- 0.03   # gap between stacked segments, as a share of the observations
RIBBON_ALPHA <- if (THEME == "light") 0.28 else 0.5  # dark page needs more opacity to keep hues apart
N_SMOOTH   <- 40     # points per ribbon edge curve

# Columns: set these to your table's column names
DIMENSIONS <- c("Acquisition Channel", "Device", "Product", "Outcome")  # role: dimension_

# Data: replace this block with your own table, for example df <- read.csv("customers.csv", check.names = FALSE)
set.seed(42)
channel_probs <- c(Organic = 0.32, "Paid Search" = 0.28, Social = 0.24, Referral = 0.16)
device_probs_by_channel <- list(
  Organic       = c(Desktop = 0.55, Mobile = 0.45),
  "Paid Search" = c(Desktop = 0.42, Mobile = 0.58),
  Social        = c(Desktop = 0.22, Mobile = 0.78),
  Referral      = c(Desktop = 0.60, Mobile = 0.40)
)
product_probs_by_device <- list(
  Desktop = c(Electronics = 0.45, Apparel = 0.25, "Home & Garden" = 0.30),
  Mobile  = c(Electronics = 0.30, Apparel = 0.45, "Home & Garden" = 0.25)
)
outcome_probs_by_product <- list(
  Electronics     = c(Purchased = 0.38, Abandoned = 0.62),
  Apparel         = c(Purchased = 0.30, Abandoned = 0.70),
  "Home & Garden" = c(Purchased = 0.35, Abandoned = 0.65)
)

n_customers <- 2000
channel <- sample(names(channel_probs), n_customers, replace = TRUE, prob = channel_probs)
device  <- vapply(channel, function(ch) {
  probs <- device_probs_by_channel[[ch]]
  sample(names(probs), 1, prob = probs)
}, character(1), USE.NAMES = FALSE)
product <- vapply(device, function(d) {
  probs <- product_probs_by_device[[d]]
  sample(names(probs), 1, prob = probs)
}, character(1), USE.NAMES = FALSE)
outcome <- vapply(product, function(p) {
  probs <- outcome_probs_by_product[[p]]
  sample(names(probs), 1, prob = probs)
}, character(1), USE.NAMES = FALSE)

df <- tibble::as_tibble(setNames(list(channel, device, product, outcome), DIMENSIONS))

# Plot: reads only df and the constants above
dims  <- DIMENSIONS
df    <- df[stats::complete.cases(df[dims]), ]
n_dim <- length(dims)
gap   <- nrow(df) * GAP_SHARE

# Category order per axis: the first by size, each next one by the weighted
# barycenter of its predecessors' positions, so fewer ribbons cross.
orders <- vector("list", n_dim)
orders[[1]] <- names(sort(table(df[[dims[1]]]), decreasing = TRUE))
for (i in seq_len(n_dim)[-1]) {
  agg  <- as.data.frame(table(from = df[[dims[i - 1]]], to = df[[dims[i]]]), stringsAsFactors = FALSE)
  agg  <- agg[agg$Freq > 0, ]
  bary <- tapply(match(agg$from, orders[[i - 1]]) * agg$Freq, agg$to, sum) /
    tapply(agg$Freq, agg$to, sum)
  orders[[i]] <- names(bary)[order(bary)]
}

# Stacked category segments per axis
nodes <- vector("list", n_dim)
for (i in seq_len(n_dim)) {
  totals   <- as.integer(table(factor(df[[dims[i]]], levels = orders[[i]])))
  ymax     <- cumsum(totals) + gap * (seq_along(totals) - 1)
  nodes[[i]] <- tibble::tibble(stage = i, category = orders[[i]], ymin = ymax - totals, ymax = ymax)
}

# Ribbons between neighboring axes, colored by the first dimension and cut
# into a stack on each segment in the order of the segments they join
t <- seq(0, 1, length.out = N_SMOOTH)
w <- t^2 * (3 - 2 * t)  # smoothstep S-curve
bands <- vector("list", n_dim - 1)
for (i in seq_len(n_dim - 1)) {
  edges <- df |>
    count(origin = .data[[dims[1]]], from_cat = .data[[dims[i]]], to_cat = .data[[dims[i + 1]]], name = "value") |>
    mutate(from_pos = match(from_cat, orders[[i]]), to_pos = match(to_cat, orders[[i + 1]]),
           origin_pos = match(origin, orders[[1]])) |>
    group_by(from_cat) |>
    arrange(to_pos, origin_pos, .by_group = TRUE) |>
    mutate(out1 = cumsum(value), out0 = out1 - value) |>
    ungroup() |>
    left_join(transmute(nodes[[i]], from_cat = category, from_base = ymin), by = "from_cat") |>
    group_by(to_cat) |>
    arrange(from_pos, origin_pos, .by_group = TRUE) |>
    mutate(in1 = cumsum(value), in0 = in1 - value) |>
    ungroup() |>
    left_join(transmute(nodes[[i + 1]], to_cat = category, to_base = ymin), by = "to_cat") |>
    mutate(group_id = paste(i, row_number(), sep = "_"))

  k <- rep(seq_len(nrow(edges)), each = N_SMOOTH)
  bands[[i]] <- tibble::tibble(
    group_id = edges$group_id[k],
    origin   = edges$origin[k],
    value    = edges$value[k],
    x        = i + rep(t, times = nrow(edges)),
    ymin     = edges$from_base[k] + edges$out0[k] + rep(w, times = nrow(edges)) *
      ((edges$to_base[k] + edges$in0[k]) - (edges$from_base[k] + edges$out0[k])),
    ymax     = edges$from_base[k] + edges$out1[k] + rep(w, times = nrow(edges)) *
      ((edges$to_base[k] + edges$in1[k]) - (edges$from_base[k] + edges$out1[k]))
  )
}

# Largest flows first, so thin ones stay visible on top
bands <- bind_rows(bands) |>
  mutate(origin = factor(origin, levels = orders[[1]])) |>
  arrange(desc(value))
nodes <- bind_rows(nodes)

p <- ggplot() +
  geom_ribbon(
    data = bands,
    aes(x = x, ymin = ymin, ymax = ymax, group = group_id, fill = origin),
    color = INK, linewidth = 0.12, alpha = RIBBON_ALPHA
  ) +
  geom_rect(
    data = nodes,
    aes(xmin = stage - NODE_WIDTH, xmax = stage + NODE_WIDTH, ymin = ymin, ymax = ymax),
    fill = PAGE_BG, color = INK_SOFT, linewidth = 0.6
  ) +
  geom_text(
    data = nodes,
    aes(x = stage, y = (ymin + ymax) / 2, label = category),
    angle = 90, size = 2.8, color = INK
  ) +
  scale_fill_manual(values = setNames(IMPRINT_PALETTE[seq_along(orders[[1]])], orders[[1]])) +
  scale_x_continuous(
    breaks = seq_len(n_dim), labels = dims,
    expand = expansion(mult = c(0.1, 0.06))
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.02, 0.02))) +
  guides(fill = guide_legend(override.aes = list(alpha = RIBBON_ALPHA + 0.2))) +
  labs(
    title = "parallel-categories-basic · r · ggplot2 · anyplot.ai",
    x = NULL, y = NULL, fill = dims[1]
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_blank(),
    axis.text.y       = element_blank(),
    axis.ticks        = element_blank(),
    axis.text.x       = element_text(color = INK_SOFT, size = 10),
    plot.title        = element_text(color = INK, size = 15),
    legend.position   = "right",
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    plot.margin       = margin(12, 20, 10, 20)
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

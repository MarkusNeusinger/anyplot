#' anyplot.ai
#' venn-basic: Venn Diagram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SET_A <- "Python"      # role: set_a
SET_B <- "SQL"         # role: set_b
SET_C <- "R"           # role: set_c
SIZE  <- "Candidates"  # role: size

# Data: replace this block with your own table, for example df <- read.csv("sets.csv", check.names = FALSE)
# One row per set and per overlap; each size is inclusive (the row for A alone is all of A).
df <- tibble::tibble(
  !!SET_A := c(TRUE,  FALSE, FALSE, TRUE,  TRUE,  FALSE, TRUE),
  !!SET_B := c(FALSE, TRUE,  FALSE, TRUE,  FALSE, TRUE,  TRUE),
  !!SET_C := c(FALSE, FALSE, TRUE,  FALSE, TRUE,  TRUE,  TRUE),
  !!SIZE  := c(120, 95, 70, 40, 25, 30, 12)
)

# Plot: reads only df and the constants above
set_names <- c(SET_A, SET_B, SET_C)
flags     <- as.matrix(df[, set_names])
n_sets    <- length(set_names)
n_rows    <- nrow(df)
n_flagged <- rowSums(flags)

# Exclusive count of each region by inclusion-exclusion over the inclusive sizes
exclusive <- vapply(seq_len(n_rows), function(i) {
  covers <- vapply(seq_len(n_rows), function(j) all(flags[j, flags[i, ]]), logical(1))
  sum(df[[SIZE]][covers] * (-1)^(n_flagged[covers] - n_flagged[i]))
}, numeric(1))

# Circle areas follow the set sizes: radius scales with sqrt(size), the three
# centres sit on a ring at 90, 210 and 330 degrees around the origin
set_size <- vapply(set_names, function(s) max(0, df[[SIZE]][flags[, s]], na.rm = TRUE), numeric(1))
radius   <- 2.2 * sqrt(set_size / max(set_size))
angle    <- (pi / 2 + 2 * pi * (seq_len(n_sets) - 1) / n_sets)
ring     <- 0.65 * mean(radius)
cx       <- ring * cos(angle)
cy       <- ring * sin(angle)

theta   <- seq(0, 2 * pi, length.out = 200)
circles <- bind_rows(lapply(seq_len(n_sets), function(k) {
  tibble::tibble(
    x = cx[k] + radius[k] * cos(theta),
    y = cy[k] + radius[k] * sin(theta),
    set = set_names[k]
  )
})) |> mutate(set = factor(set, levels = set_names))

# Square view that holds every circle plus room for the set labels
label_gap <- 0.4
x_mid  <- 0
y_lo   <- min(cy - radius) - 0.8
y_hi   <- max(cy + radius) + 0.8
half   <- max(max(abs(cx) + radius) + 0.5, (y_hi - y_lo) / 2)
y_mid  <- (y_lo + y_hi) / 2

# Region labels sit at the centroid of the pixels that fall in exactly that region
grid <- expand.grid(
  x = seq(x_mid - half, x_mid + half, length.out = 500),
  y = seq(y_mid - half, y_mid + half, length.out = 500)
)
inside <- vapply(seq_len(n_sets), function(k) {
  (grid$x - cx[k])^2 + (grid$y - cy[k])^2 <= radius[k]^2
}, logical(nrow(grid)))
region_xy <- t(vapply(seq_len(n_rows), function(i) {
  in_region <- apply(inside, 1, function(row) all(row == flags[i, ]))
  c(mean(grid$x[in_region]), mean(grid$y[in_region]))
}, numeric(2)))

region_counts <- tibble::tibble(
  x = region_xy[, 1],
  y = region_xy[, 2],
  count = exclusive,
  focal = n_flagged == n_sets
) |> mutate(pct_label = paste0(round(100 * count / sum(count)), "%"))

set_name_labels <- tibble::tibble(
  x = cx,
  y = ifelse(cy > 0, cy + radius + label_gap, cy - radius - label_gap),
  label = paste0(set_names, " (n=", set_size, ")")
)

p <- ggplot() +
  geom_polygon(
    data = circles, aes(x = x, y = y, fill = set, group = set),
    alpha = 0.5, color = INK_SOFT, linewidth = 0.6
  ) +
  geom_text(
    data = set_name_labels, aes(x = x, y = y, label = label),
    color = INK, size = 4.6, fontface = "bold"
  ) +
  geom_text(
    data = filter(region_counts, !focal), aes(x = x, y = y, label = count),
    color = INK, size = 5.6, fontface = "bold"
  ) +
  geom_text(
    data = filter(region_counts, focal), aes(x = x, y = y, label = count),
    color = INK, size = 7.0, fontface = "bold"
  ) +
  geom_text(
    data = region_counts, aes(x = x, y = y - 0.34, label = pct_label),
    color = INK_SOFT, size = 3.6, fontface = "plain"
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  coord_fixed(
    xlim = c(x_mid - half, x_mid + half), ylim = c(y_mid - half, y_mid + half),
    expand = FALSE
  ) +
  labs(title = "venn-basic · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title = element_text(
      color = INK, size = 12, hjust = 0.5, margin = margin(b = 16)
    ),
    legend.position = "none",
    plot.margin = margin(24, 24, 24, 24)
  )

# --- Save ----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

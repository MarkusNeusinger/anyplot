#' anyplot.ai
#' venn-basic: Venn Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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

# Area shared by two circles of radius r1 and r2 whose centres are d apart
lens_area <- function(d, r1, r2) {
  if (d >= r1 + r2) return(0)
  if (d <= abs(r1 - r2)) return(pi * min(r1, r2)^2)
  a1 <- acos(min(1, max(-1, (d^2 + r1^2 - r2^2) / (2 * d * r1))))
  a2 <- acos(min(1, max(-1, (d^2 + r2^2 - r1^2) / (2 * d * r2))))
  r1^2 * a1 + r2^2 * a2 - 0.5 * sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))
}

# Columns: set these to your table's column names
SET_A <- "Egg"       # role: set_a
SET_B <- "Milk"      # role: set_b
SET_C <- "Flour"     # role: set_c
SIZE  <- "Recipes"   # role: size

# Data: replace this block with your own table, for example df <- read.csv("sets.csv", check.names = FALSE)
# One row per set and per overlap; each size is inclusive (the row for A alone is all of A).
df <- tibble::tibble(
  !!SET_A := c(TRUE,  FALSE, FALSE, TRUE,  TRUE,  FALSE, TRUE),
  !!SET_B := c(FALSE, TRUE,  FALSE, TRUE,  FALSE, TRUE,  TRUE),
  !!SET_C := c(FALSE, FALSE, TRUE,  FALSE, TRUE,  TRUE,  TRUE),
  !!SIZE  := c(96, 85, 117, 41, 56, 48, 32)
)

# Plot: reads only df and the constants above
set_names <- c(SET_A, SET_B, SET_C)
set_names <- set_names[set_names %in% names(df)]
n_sets    <- length(set_names)
flags     <- as.matrix(df[, set_names, drop = FALSE])

# One region per combination of sets; its inclusive size comes from the table
# (a missing overlap row counts 0, a missing row for one set is that set's largest size)
regions   <- as.matrix(expand.grid(rep(list(c(TRUE, FALSE)), n_sets)))[-2^n_sets, , drop = FALSE]
n_regions <- nrow(regions)
n_flagged <- rowSums(regions)
set_size  <- vapply(seq_len(n_sets), function(k) max(0, df[[SIZE]][flags[, k]], na.rm = TRUE), numeric(1))
inclusive <- df[[SIZE]][match(apply(regions, 1, paste, collapse = ""), apply(flags, 1, paste, collapse = ""))]
inclusive[is.na(inclusive)] <- 0
inclusive[n_flagged == 1] <- set_size[apply(regions[n_flagged == 1, , drop = FALSE], 1, which)]

# Exclusive count of each region by inclusion-exclusion over the inclusive sizes
exclusive <- vapply(seq_len(n_regions), function(i) {
  covers <- vapply(seq_len(n_regions), function(j) all(regions[j, regions[i, ]]), logical(1))
  sum(inclusive[covers] * (-1)^(n_flagged[covers] - n_flagged[i]))
}, numeric(1))
total <- sum(exclusive)

# Circle area equals the set size; the distance of every pair is solved so that
# the whole overlap of the two circles has the area of the pair's shared count
radius <- sqrt(set_size / pi)
pairs  <- combn(n_sets, 2)
pair_d <- matrix(0, n_sets, n_sets)
for (m in seq_len(ncol(pairs))) {
  a <- pairs[1, m]; b <- pairs[2, m]
  shared <- inclusive[which(apply(regions, 1, function(r) all(r == (seq_len(n_sets) %in% c(a, b)))))]
  pair_d[a, b] <- pair_d[b, a] <- if (shared >= pi * min(radius[c(a, b)])^2) {
    abs(radius[a] - radius[b])
  } else if (shared <= 0) {
    radius[a] + radius[b]
  } else {
    uniroot(function(d) lens_area(d, radius[a], radius[b]) - shared,
            c(abs(radius[a] - radius[b]), radius[a] + radius[b]))$root
  }
}

# Centres from the pair distances: first circle at the origin, second to its right, third by triangle
cx <- c(0, pair_d[1, 2], rep(0, n_sets - 2))
cy <- numeric(n_sets)
for (k in seq_len(n_sets)[-(1:2)]) {
  cx[k] <- (pair_d[1, k]^2 - pair_d[2, k]^2 + pair_d[1, 2]^2) / (2 * pair_d[1, 2])
  cy[k] <- sqrt(max(pair_d[1, k]^2 - cx[k]^2, 0))
}
y_mid <- (min(cy - radius) + max(cy + radius)) / 2
x_mid <- (min(cx - radius) + max(cx + radius)) / 2

theta   <- seq(0, 2 * pi, length.out = 300)
circles <- bind_rows(lapply(seq_len(n_sets), function(k) {
  tibble::tibble(
    x = cx[k] + radius[k] * cos(theta),
    y = cy[k] + radius[k] * sin(theta),
    set = set_names[k]
  )
})) |> mutate(set = factor(set, levels = set_names))

# The circles fill 83 % of the canvas height: the panel's share of the canvas
# is read from a first build, then the view is sized around the circles
CIRCLE_SHARE <- 0.83
CANVAS_IN    <- 6
theme_venn <- theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 6)),
    plot.subtitle = element_text(color = INK_SOFT, size = 9, hjust = 0.5, margin = margin(b = 10)),
    legend.position = "none",
    plot.margin = margin(20, 20, 20, 20)
  )
p_frame <- ggplot() +
  labs(title = "venn-basic · r · ggplot2 · anyplot.ai",
       subtitle = paste0(SIZE, " in a cookbook by ingredient, ", total, " altogether")) +
  coord_fixed(xlim = c(0, 1), ylim = c(0, 1), expand = FALSE) +
  theme_venn
ragg::agg_png(tempfile(fileext = ".png"), width = CANVAS_IN, height = CANVAS_IN, units = "in", res = 400)
g <- ggplotGrob(p_frame)
panel_at  <- g$layout[match("panel", g$layout$name), ]
panel_row <- panel_at$t
panel_col <- panel_at$l
overhead_h <- sum(vapply(setdiff(seq_along(g$heights), panel_row), function(i)
  grid::convertHeight(g$heights[i], "in", valueOnly = TRUE), numeric(1)))
overhead_w <- sum(vapply(setdiff(seq_along(g$widths), panel_col), function(i)
  grid::convertWidth(g$widths[i], "in", valueOnly = TRUE), numeric(1)))
invisible(dev.off())
panel_h <- CANVAS_IN - overhead_h
panel_w <- CANVAS_IN - overhead_w

extent <- max(cy + radius) - min(cy - radius)
half_y <- extent * panel_h / (CIRCLE_SHARE * CANVAS_IN) / 2
half_x <- half_y * panel_w / panel_h

# Region labels sit at the centroid of the pixels that fall in exactly that region
grid_xy <- expand.grid(
  x = seq(x_mid - half_x, x_mid + half_x, length.out = 500),
  y = seq(y_mid - half_y, y_mid + half_y, length.out = 500)
)
inside <- vapply(seq_len(n_sets), function(k) {
  (grid_xy$x - cx[k])^2 + (grid_xy$y - cy[k])^2 <= radius[k]^2
}, logical(nrow(grid_xy)))
region_xy <- t(vapply(seq_len(n_regions), function(i) {
  in_region <- apply(inside, 1, function(row) all(row == regions[i, ]))
  c(mean(grid_xy$x[in_region]), mean(grid_xy$y[in_region]))
}, numeric(2)))

region_counts <- tibble::tibble(
  x = region_xy[, 1],
  y = region_xy[, 2],
  count = exclusive
) |> mutate(pct_label = paste0(round(100 * count / total), "%"))

# Each set's name and total stand in the free corner of the canvas beside its circle
corners <- expand.grid(sx = c(-1, 1), sy = c(-1, 1))
corner_of <- integer(n_sets)
free <- seq_len(nrow(corners))
for (k in order(radius, decreasing = TRUE)) {
  dist <- (x_mid + corners$sx[free] * half_x - cx[k])^2 + (y_mid + corners$sy[free] * half_y - cy[k])^2
  corner_of[k] <- free[which.min(dist)]
  free <- setdiff(free, corner_of[k])
}
pad <- 0.03 * 2 * half_y
set_name_labels <- tibble::tibble(
  x = x_mid + corners$sx[corner_of] * (half_x - pad),
  y = y_mid + corners$sy[corner_of] * half_y - ifelse(corners$sy[corner_of] < 0, 0.015, -0.02) * 2 * half_y,
  hjust = ifelse(corners$sx[corner_of] < 0, 0, 1),
  vjust = 1,
  label = paste0(set_names, " (n=", set_size, ")")
)

p <- ggplot() +
  geom_polygon(
    data = circles, aes(x = x, y = y, fill = set, group = set),
    alpha = 0.5, color = NA
  ) +
  geom_path(
    data = circles, aes(x = x, y = y, group = set),
    color = INK_SOFT, linewidth = 0.6
  ) +
  geom_text(
    data = set_name_labels, aes(x = x, y = y, label = label, hjust = hjust, vjust = vjust),
    color = INK, size = 4.2, fontface = "bold"
  ) +
  geom_text(
    data = region_counts, aes(x = x, y = y, label = count),
    color = INK, size = 5.6, fontface = "bold"
  ) +
  geom_text(
    data = region_counts, aes(x = x, y = y - 0.075 * half_y, label = pct_label),
    color = INK, size = 3.6, fontface = "plain"
  ) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  coord_fixed(
    xlim = c(x_mid - half_x, x_mid + half_x), ylim = c(y_mid - half_y, y_mid + half_y),
    expand = FALSE, clip = "off"
  ) +
  labs(title = "venn-basic · r · ggplot2 · anyplot.ai",
       subtitle = paste0(SIZE, " in a cookbook by ingredient, ", total, " altogether")) +
  theme_venn

# --- Save ----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = CANVAS_IN,
  height   = CANVAS_IN,
  units    = "in",
  dpi      = 400
)

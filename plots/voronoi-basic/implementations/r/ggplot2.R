#' anyplot.ai
#' voronoi-basic: Voronoi Diagram for Spatial Partitioning
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
X_COORD <- "Easting (km)"   # role: x
Y_COORD <- "Northing (km)"  # role: y

# Data: 25 cell-tower sites; replace this block with your own table of seed points, for example df <- read.csv("seeds.csv", check.names = FALSE)
set.seed(42)
n_points <- 25
df <- tibble::tibble(
  !!X_COORD := runif(n_points, 0, 100),
  !!Y_COORD := runif(n_points, 0, 100)
)

# Plot: reads only df and the constants above
# Voronoi cells: start from the bounding box of the data range and cut it with the
# half-plane of points closer to this seed than to each other seed (Sutherland-Hodgman)
df <- df[stats::complete.cases(df), ]
x_lim <- range(pretty(df[[X_COORD]]))
y_lim <- range(pretty(df[[Y_COORD]]))

clip_half_plane <- function(poly, a, b, c) {
  # keep the part of the polygon with a * x + b * y <= c
  side <- a * poly$x + b * poly$y - c
  nxt <- c(seq_along(side)[-1], 1)
  out_x <- numeric(0)
  out_y <- numeric(0)
  for (k in seq_along(side)) {
    j <- nxt[k]
    if (side[k] <= 0) {
      out_x <- c(out_x, poly$x[k])
      out_y <- c(out_y, poly$y[k])
    }
    if (side[k] * side[j] < 0) {
      t <- side[k] / (side[k] - side[j])
      out_x <- c(out_x, poly$x[k] + t * (poly$x[j] - poly$x[k]))
      out_y <- c(out_y, poly$y[k] + t * (poly$y[j] - poly$y[k]))
    }
  }
  list(x = out_x, y = out_y)
}

sx <- df[[X_COORD]]
sy <- df[[Y_COORD]]
cells <- lapply(seq_len(nrow(df)), function(i) {
  poly <- list(x = x_lim[c(1, 2, 2, 1)], y = y_lim[c(1, 1, 2, 2)])
  for (j in seq_len(nrow(df))[-i]) {
    poly <- clip_half_plane(
      poly,
      a = 2 * (sx[j] - sx[i]),
      b = 2 * (sy[j] - sy[i]),
      c = sx[j]^2 + sy[j]^2 - sx[i]^2 - sy[i]^2
    )
  }
  poly
})

# Neighbours: two cells share an edge when at least two vertices of one lie on the bisector
neighbours <- lapply(seq_len(nrow(df)), function(i) {
  vx <- cells[[i]]$x
  vy <- cells[[i]]$y
  d_i <- (vx - sx[i])^2 + (vy - sy[i])^2
  Filter(function(j) {
    sum(abs(d_i - ((vx - sx[j])^2 + (vy - sy[j])^2)) < 1e-6) >= 2
  }, seq_len(nrow(df))[-i])
})

# Greedy colouring: each cell takes the first palette colour unused by its neighbours
cell_color <- integer(nrow(df))
for (i in seq_len(nrow(df))) {
  free <- setdiff(seq_along(IMPRINT_PALETTE), cell_color[neighbours[[i]]])
  cell_color[i] <- free[1]
}
cell_df <- do.call(rbind, lapply(seq_along(cells), function(i) {
  data.frame(cell = i, x = cells[[i]]$x, y = cells[[i]]$y, fill = IMPRINT_PALETTE[cell_color[i]])
}))

p <- ggplot(cell_df, aes(x = x, y = y, group = cell, fill = fill)) +
  geom_polygon(color = PAGE_BG, linewidth = 0.3) +
  geom_point(
    data = df,
    aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
    inherit.aes = FALSE,
    shape = 21, size = 3, stroke = 0.9,
    color = INK, fill = PAGE_BG
  ) +
  scale_fill_identity() +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  coord_fixed(clip = "off") +
  labs(
    title = "Cell Towers · voronoi-basic · r · ggplot2 · anyplot.ai",
    x = X_COORD,
    y = Y_COORD
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid       = element_blank(),
    panel.border     = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.4),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = 12, face = "bold"),
    plot.margin      = margin(12, 12, 12, 12),
    legend.position  = "none"
  )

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

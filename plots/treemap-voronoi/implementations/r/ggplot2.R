#' anyplot.ai
#' treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: one hue per group, in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LAYOUT_SEED   <- 42      # fixed seed for the initial site positions, so the layout is reproducible
AREA_TOL      <- 0.005   # stop when the absolute area errors add up to 0.5 % of the divided area
MAX_ITER      <- 600
CIRCLE_SIDES  <- 240
LABEL_SHARE   <- 0.04  # cells holding at least this share of the whole circle get a label
MM_PER_UNIT   <- 50      # the unit circle's radius on the 6 in canvas, in mm
LABEL_MIN_MM  <- 2.5     # smallest cell label text size, in mm (about 7 pt)
LABEL_MAX_MM  <- 3.2     # largest cell label text size, in mm
LABEL_LINEHEIGHT <- 0.9
GLYPH_EM      <- 0.6   # average width of a bold label glyph, in em
BORDER_ALLOWANCE <- 0.025  # room a thick group border takes from each side of a cell, in circle units
LABEL_INK_DARK  <- "#1A1A17"
LABEL_INK_LIGHT <- "#F0EFE8"

# Keep the part of a convex polygon (n x 2 matrix) where a . p <= cc
clip_half <- function(poly, a, cc) {
  v <- drop(poly %*% a) - cc
  if (all(v <= 0)) return(poly)
  if (all(v > 0)) return(poly[0, , drop = FALSE])
  n <- nrow(poly)
  nxt <- c(seq_len(n)[-1], 1)
  inside <- v <= 0
  cross_pts <- poly + (poly[nxt, , drop = FALSE] - poly) * (v / (v - v[nxt]))
  idx <- as.vector(rbind(ifelse(inside, seq_len(n), NA), ifelse(inside != inside[nxt], n + seq_len(n), NA)))
  rbind(poly, cross_pts)[idx[!is.na(idx)], , drop = FALSE]
}

poly_area <- function(poly) {
  if (nrow(poly) < 3) return(0)
  x <- poly[, 1]; y <- poly[, 2]; nxt <- c(seq_along(x)[-1], 1)
  abs(sum(x * y[nxt] - x[nxt] * y)) / 2
}

poly_centroid <- function(poly) {
  x <- poly[, 1]; y <- poly[, 2]; nxt <- c(seq_along(x)[-1], 1)
  cr <- x * y[nxt] - x[nxt] * y
  c(sum((x + x[nxt]) * cr), sum((y + y[nxt]) * cr)) / (3 * sum(cr))
}

# Power diagram of weighted sites inside a convex region: one half-plane cut per other site
power_cells <- function(region, sites, w) {
  lapply(seq_len(nrow(sites)), function(i) {
    cell <- region
    for (j in seq_len(nrow(sites))[-i]) {
      cell <- clip_half(cell, 2 * (sites[j, ] - sites[i, ]), sum(sites[j, ]^2) - sum(sites[i, ]^2) - w[j] + w[i])
      if (nrow(cell) < 3) break
    }
    cell
  })
}

# Iterative weighted Voronoi layout: Lloyd moves of the sites plus weight updates until areas match the values
voronoi_layout <- function(region, values) {
  n <- length(values)
  total <- poly_area(region)
  target <- values / sum(values) * total
  if (n == 1) return(list(cells = list(region), error = 0))
  box <- apply(region, 2, range)
  sites <- matrix(numeric(0), ncol = 2)
  edge <- region[c(seq_len(nrow(region))[-1], 1), ] - region
  while (nrow(sites) < n) {
    p <- c(runif(1, box[1, 1], box[2, 1]), runif(1, box[1, 2], box[2, 2]))
    to_p <- sweep(-region, 2, p, "+")
    if (all(edge[, 1] * to_p[, 2] - edge[, 2] * to_p[, 1] >= 0)) sites <- rbind(sites, p)
  }
  w <- rep(total / n * 0.05, n)
  for (it in seq_len(MAX_ITER)) {
    cells <- power_cells(region, sites, w)
    areas <- vapply(cells, poly_area, numeric(1))
    error <- sum(abs(areas - target)) / total
    if (error < AREA_TOL) break
    for (i in seq_len(n)) if (areas[i] > 0) sites[i, ] <- poly_centroid(cells[[i]])
    w <- pmax(w + (target - areas) / total * mean(target) * 2, 0)
    nearest <- vapply(seq_len(n), function(i) min(colSums((t(sites[-i, , drop = FALSE]) - sites[i, ])^2)), numeric(1))
    w <- pmin(w, min(w) + nearest)
  }
  list(cells = cells, error = error)
}

# n shades of one hue: the hue itself first, then steps toward a light tint
shades <- function(hex, n) {
  colorRampPalette(c(hex, colorRampPalette(c(hex, "#FFFFFF"))(10)[7]))(max(n, 2))[seq_len(n)]
}

# Relative luminance (WCAG) of hex colors
fill_lum <- function(hex) {
  ch <- t(col2rgb(hex)) / 255
  ch <- ifelse(ch <= 0.03928, ch / 12.92, ((ch + 0.055) / 1.055)^2.4)
  drop(ch %*% c(0.2126, 0.7152, 0.0722))
}

# Columns: set these to your table's column names
SERVICE_AREA <- "Service area"                      # role: group
SERVICE      <- "Cloud service"                     # role: item
SPEND        <- "Monthly spend (thousand USD)"      # role: value

# Data: replace this block with your own table, for example df <- read.csv("cloud_bill.csv", check.names = FALSE)
df <- tibble::tribble(
  ~area,             ~service,               ~spend,
  "Compute",         "Kubernetes nodes",      142,
  "Compute",         "Virtual machines",       88,
  "Compute",         "GPU instances",          61,
  "Compute",         "Serverless functions",   34,
  "Compute",         "Batch jobs",             26,
  "Databases",       "Managed PostgreSQL",     72,
  "Databases",       "Data warehouse",         55,
  "Databases",       "Search cluster",         33,
  "Databases",       "Redis cache",            21,
  "Storage",         "Object storage",         47,
  "Storage",         "Block volumes",          39,
  "Storage",         "Backups & snapshots",    18,
  "Storage",         "File shares",             9,
  "Networking",      "Data egress",            44,
  "Networking",      "CDN",                    23,
  "Networking",      "Load balancers",         17,
  "Networking",      "NAT gateways",           12,
  "Networking",      "DNS",                     3,
  "Developer tools", "Test environments",      25,
  "Developer tools", "Build minutes",          19,
  "Developer tools", "Artifact registry",       8,
  "Observability",   "Log ingestion",          29,
  "Observability",   "Metrics",                14,
  "Observability",   "Tracing",                 8,
  "Security",        "Web firewall",           11,
  "Security",        "Secrets & identity",      7,
  "Security",        "Key management",          6
) |>
  rename(!!SERVICE_AREA := area, !!SERVICE := service, !!SPEND := spend)

# Plot: reads only df and the constants above
cells_df <- df |>
  filter(!is.na(.data[[SPEND]]), .data[[SPEND]] > 0) |>
  mutate(cell_id = row_number(), group_id = match(.data[[SERVICE_AREA]], unique(.data[[SERVICE_AREA]])))
grand_total <- sum(cells_df[[SPEND]])
group_totals <- cells_df |>
  group_by(group_id, group = .data[[SERVICE_AREA]]) |>
  summarise(total = sum(.data[[SPEND]]), n_items = n(), .groups = "drop") |>
  arrange(group_id)

theta <- seq(0, 2 * pi, length.out = CIRCLE_SIDES + 1)[-(CIRCLE_SIDES + 1)]
circle <- cbind(cos(theta), sin(theta))

# Top-down: the group regions inside the circle first, then the items inside each region
set.seed(LAYOUT_SEED)
group_layout <- voronoi_layout(circle, group_totals$total)
item_polys <- list()
item_errors <- numeric(0)
for (g in group_totals$group_id) {
  members <- cells_df |> filter(group_id == g)
  item_layout <- voronoi_layout(group_layout$cells[[g]], members[[SPEND]])
  item_errors <- c(item_errors, item_layout$error)
  item_polys <- c(item_polys, Map(function(cell, id) data.frame(x = cell[, 1], y = cell[, 2], cell_id = id),
                                  item_layout$cells, members$cell_id))
}
item_polys <- bind_rows(item_polys)
group_polys <- bind_rows(Map(function(cell, g) data.frame(x = cell[, 1], y = cell[, 2], group_id = g),
                             group_layout$cells, group_totals$group_id))

# One color family per group: shades from a darker to a lighter tint of the group's Imprint hue
cells_df <- cells_df |>
  group_by(group_id) |>
  mutate(
    rank_in_group = rank(-.data[[SPEND]], ties.method = "first"),
    fill = shades(IMPRINT_PALETTE[group_id[1]], n())[rank_in_group]
  ) |>
  ungroup()
legend_fill <- IMPRINT_PALETTE[group_totals$group_id]
item_polys <- item_polys |> left_join(cells_df |> select(cell_id, fill), by = "cell_id")

# Labels: name and share inside the larger cells, ink chosen by the fill's luminance
# Largest text size (mm) at which a label box fits the cell, kept clear of the borders, and where it sits.
# A box of half extents (kw, kh) * size around a centre fits a convex cell when every corner stays at least
# BORDER_ALLOWANCE inside every edge; that bound is linear in the size, so each candidate centre has a closed form.
fit_label <- function(poly, widest, n_lines) {
  kw <- GLYPH_EM * widest / 2 / MM_PER_UNIT
  kh <- (1 + LABEL_LINEHEIGHT * (n_lines - 1)) / 2 / MM_PER_UNIT
  nxt <- c(seq_len(nrow(poly))[-1], 1)
  edge <- poly[nxt, , drop = FALSE] - poly
  normal <- cbind(-edge[, 2], edge[, 1]) / sqrt(rowSums(edge^2))
  if (sum(normal * (poly_centroid(poly) - poly)) < 0) normal <- -normal
  reach <- kw * abs(normal[, 1]) + kh * abs(normal[, 2])
  box <- apply(poly, 2, range)
  grid <- as.matrix(expand.grid(seq(box[1, 1], box[2, 1], length.out = 25), seq(box[1, 2], box[2, 2], length.out = 25)))
  size <- apply(grid, 1, function(p) min((rowSums(normal * sweep(-poly, 2, p, "+")) - BORDER_ALLOWANCE) / reach))
  best <- which.max(size)
  list(size = unname(size[best]), cx = unname(grid[best, 1]), cy = unname(grid[best, 2]))
}
# Long names may break at a space into two lines; a cell takes whichever layout lets its label run larger
wrap_name <- function(s) paste(strwrap(s, max(9, ceiling(nchar(s) / 2) + 1)), collapse = "\n")
best_label <- function(poly, service, share) {
  pct <- sprintf("%.1f%%", 100 * share)
  fits <- lapply(unique(c(service, wrap_name(service))), function(nm) {
    lines <- c(strsplit(nm, "\n")[[1]], pct)
    c(fit_label(poly, max(nchar(lines)), length(lines)), label = paste(nm, pct, sep = "\n"))
  })
  fits[[which.max(vapply(fits, `[[`, numeric(1), "size"))]]
}
cell_shapes <- item_polys |>
  group_by(cell_id) |>
  summarise(poly = list(cbind(x, y)), .groups = "drop")
labels_df <- cells_df |>
  left_join(cell_shapes, by = "cell_id") |>
  mutate(share = .data[[SPEND]] / grand_total) |>
  filter(share >= LABEL_SHARE, !is.na(.data[[SERVICE]]))
fits <- bind_rows(Map(best_label, labels_df$poly, labels_df[[SERVICE]], labels_df$share))
labels_df <- bind_cols(labels_df, fits) |>
  mutate(
    text_size = pmin(LABEL_MAX_MM, size),
    ink = ifelse(fill_lum(fill) < 0.2, LABEL_INK_LIGHT, LABEL_INK_DARK)
  )
# A cell too small for a readable label stays unlabeled, and so does every cell with a smaller share,
# so a labeled cell is never smaller than an unlabeled one
too_small <- labels_df$share[labels_df$text_size < LABEL_MIN_MM]
labels_df <- labels_df |> filter(share > max(c(too_small, 0)))

legend_labels <- sprintf("%s  %.0f%%", group_totals$group, 100 * group_totals$total / grand_total)
plot_title <- "treemap-voronoi · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot() +
  geom_polygon(data = item_polys, aes(x = x, y = y, group = cell_id, fill = fill),
               color = PAGE_BG, linewidth = 0.35) +
  geom_polygon(data = group_polys, aes(x = x, y = y, group = group_id),
               fill = NA, color = PAGE_BG, linewidth = 1.8, linejoin = "round") +
  geom_polygon(data = data.frame(x = circle[, 1], y = circle[, 2]), aes(x = x, y = y),
               fill = NA, color = INK_SOFT, linewidth = 0.5) +
  geom_text(data = labels_df, aes(x = cx, y = cy, label = label, color = ink, size = text_size),
            lineheight = LABEL_LINEHEIGHT, fontface = "bold") +
  scale_fill_identity(guide = "legend", breaks = legend_fill, labels = legend_labels, name = SERVICE_AREA) +
  scale_color_identity() +
  scale_size_identity() +
  coord_equal(clip = "off") +
  labs(
    title = plot_title,
    subtitle = sprintf("%s by %s: %s in total, cell area proportional to spend",
                       SPEND, tolower(SERVICE_AREA), format(grand_total, big.mark = ","))
  ) +
  guides(fill = guide_legend(nrow = 2, byrow = TRUE, title.position = "top", title.hjust = 0.5,
                             override.aes = list(color = NA))) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size, face = "bold", hjust = 0.5,
                                     margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8, hjust = 0.5, margin = margin(b = 6)),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title      = element_text(color = INK, size = 10, face = "bold"),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.key.size   = unit(0.45, "cm"),
    legend.margin     = margin(5, 8, 5, 8),
    plot.margin       = margin(14, 14, 12, 14)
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

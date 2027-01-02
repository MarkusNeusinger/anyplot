#' anyplot.ai
#' circlepacking-basic: Circle Packing Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
NODE_ID <- "Id"         # role: id
PARENT  <- "Category"   # role: parent
LABEL   <- "File"       # role: label
SIZE_KB <- "Size (KB)"  # role: value

# Data: a repository's directory tree, sized by file weight (replace with your own table)
set.seed(42)
category_keys <- c("src", "tests", "docs", "assets", "config", "scripts")
category_names <- c(
  src = "Source Code", tests = "Tests", docs = "Documentation",
  assets = "Assets", config = "Config", scripts = "Scripts"
)
meanlog_by_cat <- c(src = 5.2, tests = 4.3, docs = 4.0, assets = 6.1, config = 3.0, scripts = 4.1)
sdlog_by_cat   <- c(src = 0.55, tests = 0.6, docs = 0.7, assets = 0.9, config = 0.5, scripts = 0.6)
file_pool <- list(
  src     = c("router", "auth", "database", "utils", "server", "api", "cache", "logger", "parser",
              "scheduler", "session"),
  tests   = c("test_auth", "test_api", "test_database", "test_utils", "test_router", "test_cache",
              "test_logger", "test_parser", "test_server", "test_session", "test_scheduler"),
  docs    = c("readme", "architecture", "api-guide", "changelog", "contributing", "faq",
              "install", "roadmap", "security", "tutorial", "glossary"),
  assets  = c("logo", "banner", "icon-set", "hero-image", "background", "favicon",
              "avatar", "sprite-sheet", "footer-art", "splash", "pattern"),
  config  = c("app", "database", "logging", "ci", "docker", "eslint",
              "nginx", "redis", "secrets", "linting", "env"),
  scripts = c("deploy", "build", "migrate", "seed", "backup", "release",
              "lint", "rollback", "cleanup", "bootstrap", "healthcheck")
)
file_ext <- c(src = ".R", tests = ".R", docs = ".md", assets = ".png", config = ".yaml", scripts = ".sh")

df <- bind_rows(lapply(category_keys, function(key) {
  n_files <- sample(6:11, 1)
  names   <- sample(file_pool[[key]], n_files)
  tibble(
    !!NODE_ID := paste0(key, "_", sprintf("%02d", seq_len(n_files))),
    !!PARENT  := category_names[[key]],
    !!LABEL   := paste0(names, file_ext[[key]]),
    !!SIZE_KB := round(rlnorm(n_files, meanlog = meanlog_by_cat[[key]], sdlog = sdlog_by_cat[[key]]), 1)
  )
}))

# Plot: reads only df and the constants above
# --- Layout helpers -----------------------------------------------------
# Fraction of the square canvas the root circle spans, and the panel's side
# in points (6 in canvas minus margins and title); both turn a font size in
# points into data units for the label boxes.
FIT_LIM   <- 1.04
PANEL_PT  <- 374
FOLDER_PT <- 10      # folder name size
FILE_MIN_PT <- 6.5   # smallest file name that is still drawn
FILE_MAX_PT <- 10

# Can a circle of radius rk (with an optional label box above it, wk wide and
# hk high) sit at each candidate centre without touching the placed items?
spot_is_free <- function(cx, cy, rk, wk, hk, px, py, pr, pw, ph, pad) {
  free <- rep(TRUE, length(cx))
  for (j in seq_along(px)) {
    free <- free & sqrt((cx - px[j])^2 + (cy - py[j])^2) >= rk + pr[j] + pad - 1e-7
    if (wk > 0) {
      dx <- pmax(cx - wk / 2 - px[j], 0, px[j] - cx - wk / 2)
      dy <- pmax(cy + rk - py[j], 0, py[j] - cy - rk - hk)
      free <- free & dx^2 + dy^2 >= (pr[j] + 0.5 * pad)^2
    }
    if (pw[j] > 0) {
      dx <- pmax(px[j] - pw[j] / 2 - cx, 0, cx - px[j] - pw[j] / 2)
      dy <- pmax(py[j] + pr[j] - cy, 0, cy - py[j] - pr[j] - ph[j])
      free <- free & dx^2 + dy^2 >= (rk + 0.5 * pad)^2
    }
    if (wk > 0 && pw[j] > 0) {
      free <- free & !(abs(cx - px[j]) < (wk + pw[j]) / 2 &
                       cy + rk < py[j] + pr[j] + ph[j] & py[j] + pr[j] < cy + rk + hk)
    }
  }
  free
}

# Centres that touch one placed circle, on a ring of angles around it
tangent_ring <- function(px, py, pr, rk, pad, extra) {
  ang <- seq(0, 2 * pi, length.out = 73)[-73]
  dist <- rep(pr + rk + pad + extra, each = length(ang))
  list(
    x = rep(px, each = length(ang)) + dist * rep(cos(ang), times = length(px)),
    y = rep(py, each = length(ang)) + dist * rep(sin(ang), times = length(px))
  )
}

# Centres that touch two placed circles i and j (two per pair)
tangent_pairs <- function(px, py, pr, rk, pad) {
  pairs <- t(utils::combn(seq_along(px), 2))
  i <- pairs[, 1]
  j <- pairs[, 2]
  d  <- sqrt((px[j] - px[i])^2 + (py[j] - py[i])^2)
  di <- pr[i] + rk + pad
  dj <- pr[j] + rk + pad
  ok <- d > 0 & d <= di + dj & d >= abs(di - dj)
  i <- i[ok]; j <- j[ok]; d <- d[ok]; di <- di[ok]; dj <- dj[ok]
  a  <- (di^2 - dj^2 + d^2) / (2 * d)
  h  <- sqrt(pmax(di^2 - a^2, 0))
  ux <- (px[j] - px[i]) / d
  uy <- (py[j] - py[i]) / d
  bx <- px[i] + a * ux
  by <- py[i] + a * uy
  list(x = c(bx - h * uy, bx + h * uy), y = c(by + h * ux, by - h * ux))
}

# Front placement: the largest circle first, then each next one touching two
# placed circles, at the free spot nearest to the centroid of what is placed.
# lab_w / lab_h describe an optional label box standing on top of a circle.
pack_circles <- function(radii, pad, lab_w = 0 * radii, lab_h = 0 * radii) {
  n   <- length(radii)
  ord <- order(radii, decreasing = TRUE)
  r <- radii[ord]; w <- lab_w[ord]; h <- lab_h[ord]
  x <- numeric(n); y <- numeric(n)
  for (k in seq_len(n)[-1]) {
    idx <- seq_len(k - 1)
    cand <- if (k == 2) tangent_ring(x[1], y[1], r[1], r[k], pad, 0) else tangent_pairs(x[idx], y[idx], r[idx], r[k], pad)
    ok <- spot_is_free(cand$x, cand$y, r[k], w[k], h[k], x[idx], y[idx], r[idx], w[idx], h[idx], pad)
    extra <- 0
    while (!any(ok)) {
      extra <- extra + 0.25 * mean(r)
      cand <- tangent_ring(x[idx], y[idx], r[idx], r[k], pad, extra)
      ok <- spot_is_free(cand$x, cand$y, r[k], w[k], h[k], x[idx], y[idx], r[idx], w[idx], h[idx], pad)
    }
    gx <- sum(x[idx] * r[idx]^2) / sum(r[idx]^2)
    gy <- sum(y[idx] * r[idx]^2) / sum(r[idx]^2)
    score <- sqrt((cand$x - gx)^2 + (cand$y - gy)^2)
    score[!ok] <- Inf
    best <- which.min(score)
    x[k] <- cand$x[best]
    y[k] <- cand$y[best]
  }
  tibble(x = x[order(ord)], y = y[order(ord)], r = radii)
}

# Largest distance from a centre p to the far edge of any circle
reach <- function(p, x, y, r) max(sqrt((x - p[1])^2 + (y - p[2])^2) + r)

# Smallest circle around the given circles (points are circles of radius 0)
enclose <- function(x, y, r) {
  p <- c(sum(x * (r + 1e-9)) / sum(r + 1e-9), sum(y * (r + 1e-9)) / sum(r + 1e-9))
  for (pass in 1:3) {
    p <- optim(p, reach, x = x, y = y, r = r, method = "Nelder-Mead",
               control = list(reltol = 1e-13, maxit = 4000))$par
  }
  c(x = p[1], y = p[2], r = reach(p, x, y, r))
}

circle_points <- function(id, cx, cy, r, n = 120) {
  theta <- seq(0, 2 * pi, length.out = n)
  tibble(id = id, x = cx + r * cos(theta), y = cy + r * sin(theta))
}

# File name on two lines, broken after "-" or "_" or before the extension
two_lines <- function(s) {
  n    <- nchar(s)
  cuts <- unique(c(gregexpr("[-_]", s)[[1]], gregexpr("\\.", s)[[1]] - 1))
  cuts <- cuts[cuts >= 2 & cuts <= n - 2]
  if (length(cuts) == 0) cuts <- floor(n / 2)
  cut <- cuts[which.min(pmax(cuts, n - cuts))]
  paste0(substr(s, 1, cut), "\n", substr(s, cut + 1, n))
}

# Largest font size (pt) at which the text block fits inside a circle of radius r_pt
fit_pt <- function(text, r_pt) {
  lines <- strsplit(text, "\n")[[1]]
  half_w <- 0.31 * max(nchar(lines))
  half_h <- 0.5 * length(lines)
  min(FILE_MAX_PT, 0.9 * r_pt / sqrt(half_w^2 + half_h^2))
}

# --- Level 1: pack the files of each folder; the folder is the smallest circle around them
leaves <- df %>%
  filter(!is.na(.data[[SIZE_KB]]), .data[[SIZE_KB]] > 0) %>%
  mutate(
    id       = .data[[NODE_ID]],
    category = .data[[PARENT]],
    label    = .data[[LABEL]],
    value    = .data[[SIZE_KB]],
    r        = sqrt(value / pi)
  )
categories <- unique(leaves$category)
pad_leaf <- 0.04 * median(leaves$r)

leaves_packed <- leaves %>%
  group_by(category) %>%
  group_modify(~ {
    p <- pack_circles(.x$r, pad_leaf)
    e <- enclose(p$x, p$y, p$r)
    bind_cols(.x, tibble(x = p$x - e[["x"]], y = p$y - e[["y"]], enclose_r = e[["r"]]))
  }) %>%
  ungroup()

category_stats <- leaves_packed %>%
  group_by(category) %>%
  summarise(draw_r = first(enclose_r) + 1.5 * pad_leaf, .groups = "drop") %>%
  arrange(match(category, categories))

# --- Level 2: pack the folders, each with its name standing right above it, and
# take the smallest root circle around folders and names. The size of a name in
# data units depends on the root's size, so the layout settles in a few passes.
u <- 0.3
for (pass in 1:5) {
  name_w <- nchar(category_stats$category) * 0.62 * FOLDER_PT * u
  name_h <- rep(1.3 * FOLDER_PT * u, nrow(category_stats))
  pos <- pack_circles(category_stats$draw_r, 5 * pad_leaf, name_w, name_h)
  top <- pos$y + pos$r + name_h
  root <- enclose(
    c(pos$x, pos$x - name_w / 2, pos$x + name_w / 2),
    c(pos$y, top, top),
    c(pos$r, 0 * name_w, 0 * name_w)
  )
  root_r <- root[["r"]] * 1.025
  u <- 2 * FIT_LIM * root_r / PANEL_PT
}
category_stats$x_cat <- pos$x - root[["x"]]
category_stats$y_cat <- pos$y - root[["y"]]

leaves_final <- leaves_packed %>%
  left_join(category_stats %>% select(category, x_cat, y_cat), by = "category") %>%
  mutate(abs_x = x + x_cat, abs_y = y + y_cat)

# --- Polygons for rendering ----------------------------------------------
root_poly <- circle_points("root", 0, 0, root_r)

cat_polys <- bind_rows(Map(
  circle_points,
  id = category_stats$category, cx = category_stats$x_cat,
  cy = category_stats$y_cat, r = category_stats$draw_r
))

leaf_polys <- bind_rows(Map(
  circle_points,
  id = leaves_final$id, cx = leaves_final$abs_x,
  cy = leaves_final$abs_y, r = leaves_final$r
)) %>%
  left_join(leaves_final %>% select(id, category), by = "id")

# Folder names sit centred right above their own circle
cat_labels <- category_stats %>%
  mutate(
    label_x = x_cat,
    label_y = y_cat + draw_r + 0.3 * FOLDER_PT * u
  )

# --- Title (fontsize scales with title length) ---------------------------
plot_title <- "circlepacking-basic · r · ggplot2 · anyplot.ai"
title_n <- nchar(plot_title)
title_ratio <- if (title_n > 67) 67 / title_n else 1.0
title_fontsize <- max(8, round(12 * title_ratio))

fill_values <- setNames(IMPRINT_PALETTE[seq_along(categories)], categories)

# Text color per category chosen for contrast against that category's fill
# (data-tied, so — like the fill colors themselves — it does not flip with
# THEME): dark ink on the light fills, light ink on the dark ones.
pal_rgb        <- col2rgb(fill_values)
pal_luma       <- (0.299 * pal_rgb["red", ] + 0.587 * pal_rgb["green", ] + 0.114 * pal_rgb["blue", ]) / 255
leaf_label_ink <- ifelse(pal_luma < 0.4, "#FAF8F1", "#1A1A17")

# --- File names: one or two lines, whichever fits larger; drawn from 6.5 pt up
leaf_names <- leaves_final %>%
  mutate(
    r_pt      = r / u,
    one_line  = label,
    two_line  = vapply(label, two_lines, character(1)),
    pt_one    = mapply(fit_pt, one_line, r_pt),
    pt_two    = mapply(fit_pt, two_line, r_pt),
    shown     = ifelse(pt_two > pt_one, two_line, one_line),
    label_pt  = pmax(pt_one, pt_two),
    label_size = label_pt / .pt,
    text_color = leaf_label_ink[category]
  ) %>%
  filter(label_pt >= FILE_MIN_PT)

# --- Plot ------------------------------------------------------------------
p <- ggplot() +
  geom_polygon(data = root_poly, aes(x, y), fill = ELEVATED_BG, color = NA) +
  geom_polygon(
    data = cat_polys, aes(x, y, group = id),
    fill = NA, color = INK_SOFT, linewidth = 0.45
  ) +
  geom_polygon(
    data = leaf_polys, aes(x, y, group = id, fill = category),
    color = PAGE_BG, linewidth = 0.3, alpha = 0.9
  ) +
  geom_text(
    data = cat_labels,
    aes(label_x, label_y, label = category),
    size = FOLDER_PT / .pt, hjust = 0.5, vjust = 0, color = INK, fontface = "bold"
  ) +
  geom_text(
    data = leaf_names,
    aes(abs_x, abs_y, label = shown, size = label_size, color = text_color),
    fontface = "bold", lineheight = 0.9
  ) +
  scale_fill_manual(values = fill_values, guide = "none") +
  scale_color_identity() +
  scale_size_identity(guide = "none") +
  coord_fixed(
    xlim = c(-root_r * FIT_LIM, root_r * FIT_LIM),
    ylim = c(-root_r * FIT_LIM, root_r * FIT_LIM),
    expand = FALSE
  ) +
  labs(title = plot_title) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK, size = title_fontsize, face = "bold", hjust = 0.5, margin = margin(b = 12)),
    plot.margin      = margin(14, 14, 14, 14)
  )

# --- Save --------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

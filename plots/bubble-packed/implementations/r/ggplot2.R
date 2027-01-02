#' anyplot.ai
#' bubble-packed: Basic Packed Bubble Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint categorical palette — first series always #009E73
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# One pass of pairwise overlap resolution: pushes each overlapping pair apart
separate_pairs <- function(px, py, r, strength, jitter = FALSE) {
  n <- length(r)
  for (i in seq_len(n - 1)) {
    for (j in (i + 1):n) {
      dx   <- px[i] - px[j]
      dy   <- py[i] - py[j]
      d    <- sqrt(dx * dx + dy * dy)
      dmin <- r[i] + r[j] + 2e-3
      if (d >= dmin) next
      if (d < 1e-9) {
        if (jitter) px[j] <- px[j] + 1e-3 * runif(1, -1, 1)
        next
      }
      push  <- (dmin - d) * strength
      px[i] <- px[i] + push * dx / d
      py[i] <- py[i] + push * dy / d
      px[j] <- px[j] - push * dx / d
      py[j] <- py[j] - push * dy / d
    }
  }
  list(x = px, y = py)
}

# Force-directed circle packing with sector clustering
pack_circles <- function(r, sectors = NULL, n_iter = 1500) {
  n  <- length(r)
  ga <- pi * (3 - sqrt(5))  # golden angle

  # Golden-angle spiral initial placement
  px <- numeric(n)
  py <- numeric(n)
  for (i in seq_len(n)) {
    ang   <- i * ga
    rs    <- sqrt(i) * mean(r) * 2.0
    px[i] <- rs * cos(ang)
    py[i] <- rs * sin(ang)
  }

  # Iterative overlap resolution with centroid + sector gravity
  for (it in seq_len(n_iter)) {
    res <- separate_pairs(px, py, r, 0.51, jitter = TRUE)
    px  <- res$x
    py  <- res$y

    # Global centroid gravity (tightens pack)
    g  <- 0.04
    cx <- mean(px)
    cy <- mean(py)
    px <- px + g * (cx - px)
    py <- py + g * (cy - py)

    # Sector centroid gravity (clusters same-sector circles)
    if (!is.null(sectors)) {
      gs <- 0.012
      for (s in unique(sectors)) {
        idx  <- which(sectors == s)
        scx  <- mean(px[idx])
        scy  <- mean(py[idx])
        px[idx] <- px[idx] + gs * (scx - px[idx])
        py[idx] <- py[idx] + gs * (scy - py[idx])
      }
    }

  }

  # Final tightening: nudge each circle toward nearest non-overlapping neighbor
  for (pass in seq_len(8)) {
    for (i in seq_len(n)) {
      best_gap <- Inf
      best_j   <- NA_integer_
      for (j in seq_len(n)) {
        if (j == i) next
        d   <- sqrt((px[i] - px[j])^2 + (py[i] - py[j])^2)
        gap <- d - r[i] - r[j]
        if (gap > 0 && gap < best_gap) { best_gap <- gap; best_j <- j }
      }
      if (!is.na(best_j) && best_gap > 1e-3) {
        dx   <- px[best_j] - px[i]
        dy   <- py[best_j] - py[i]
        d    <- sqrt(dx^2 + dy^2)
        step <- min(best_gap * 0.45, 0.04)
        px[i] <- px[i] + step * dx / d
        py[i] <- py[i] + step * dy / d
      }
    }
    # Re-resolve any overlaps introduced by tightening
    res <- separate_pairs(px, py, r, 0.51)
    px  <- res$x
    py  <- res$y
  }

  # Overlap-only passes so the final layout has no crossing circles
  for (pass in seq_len(300)) {
    res <- separate_pairs(px, py, r, 0.55)
    px  <- res$x
    py  <- res$y
  }

  list(x = px - mean(px), y = py - mean(py))
}

# Columns: set these to your table's column names
LABEL  <- "Segment"                     # role: label
VALUE  <- "Revenue (USD billion)"       # role: value
SECTOR <- "Sector"                      # role: group

# Data: global technology market segments; replace this block with your own table,
# for example df <- read.csv("segments.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!LABEL := c(
    "E-Commerce", "Digital Ads", "Social",     "Mobile",   "Streaming",
    "Cloud",      "Semicon.",    "IoT",        "5G",
    "ERP",        "AI / ML",    "Analytics",  "Cyber",    "Dev Tools", "SaaS",
    "Payments",   "Lending",    "InsurTech",
    "AR / VR",    "EdTech",     "HealthTech"
  ),
  !!VALUE := c(
    680, 720, 550, 490, 380,
    580, 510, 200, 260,
    460, 620, 420, 240, 160, 380,
    310, 290, 170,
    110, 130, 180
  ),
  !!SECTOR := c(
    rep("Consumer", 5), rep("Infrastructure", 4), rep("Enterprise", 6),
    rep("Fintech", 3), rep("Emerging", 3)
  )
)

# Plot
df <- df |>
  filter(!is.na(.data[[VALUE]])) |>
  mutate(across(all_of(SECTOR), \(v) factor(v, levels = unique(v))))
sector_levels <- levels(df[[SECTOR]])

# Area-proportional radii: the largest circle spans R_MAX data units
R_MAX     <- 0.456
df$radius <- sqrt(df[[VALUE]] / max(df[[VALUE]])) * R_MAX

pos  <- pack_circles(df$radius, sectors = as.character(df[[SECTOR]]))
df$x <- pos$x
df$y <- pos$y

# Circle polygons for geom_polygon
n_pts        <- 72
circle_polys <- bind_rows(lapply(seq_len(nrow(df)), function(i) {
  theta <- seq(0, 2 * pi, length.out = n_pts + 1)
  tibble(
    x      = df$x[i] + df$radius[i] * cos(theta),
    y      = df$y[i] + df$radius[i] * sin(theta),
    id     = i,
    sector = as.character(df[[SECTOR]][i])
  )
})) |>
  mutate(sector = factor(sector, levels = sector_levels))

# Labels: name + value in the larger circles, name alone in the Emerging sector's
# small circles; text stays inside its circle, clear of the rim, or is left out
LUM_DARK_FILL <- 0.2  # relative luminance below which a fill takes white label ink
SMALL_SECTOR  <- as.character(df[[SECTOR]][which.min(df[[VALUE]])])  # sector of the smallest circle: its small circles carry a name at LABEL_PT_SMALL
LABEL_PT      <- 7.7          # name and value in the larger circles
LABEL_PT_SMALL <- 5.6         # names in the small circles, regular weight
RIM_CLEARANCE <- 0.82         # text block corners stay within this share of the radius
PT_PER_MM     <- 72.27 / 25.4

# Inches per data unit: panel extent of the cluster on the square canvas
# (canvas less margins, title, subtitle and legend), equal aspect
PANEL_W_IN <- 5.7
PANEL_H_IN <- 4.3
span_x <- diff(range(c(df$x - df$radius, df$x + df$radius)))
span_y <- diff(range(c(df$y - df$radius, df$y + df$radius)))
in_per_unit <- min(PANEL_W_IN / span_x, PANEL_H_IN / span_y)

text_in <- function(txt, pt, bold = TRUE) {
  mapply(\(t, p) {
    systemfonts::shape_string(t, weight = if (bold) "bold" else "normal", size = p, res = 720)$metrics$width / 720
  }, txt, rep_len(pt, length(txt)), USE.NAMES = FALSE)
}
RIM_CLEARANCE_SMALL <- 0.92   # small circles have little room to spare
fits <- function(w_in, h_in, r_in, clearance = RIM_CLEARANCE) {
  sqrt((w_in / 2)^2 + (h_in / 2)^2) <= clearance * r_in
}

value_txt <- format(df[[VALUE]], trim = TRUE)
big       <- df$radius >= 0.526 * R_MAX
small_lab <- !big & as.character(df[[SECTOR]]) == SMALL_SECTOR
r_in      <- df$radius * in_per_unit
name_w    <- ifelse(big, text_in(df[[LABEL]], LABEL_PT),
                    text_in(df[[LABEL]], LABEL_PT_SMALL, bold = FALSE))
pair_w    <- pmax(name_w, text_in(value_txt, LABEL_PT))
line_h    <- function(pt) pt / 72 * 1.15
two_ok    <- big & fits(pair_w, 2 * line_h(LABEL_PT), r_in)
one_ok    <- (big & !two_ok & fits(name_w, line_h(LABEL_PT), r_in)) |
  (small_lab & fits(name_w, line_h(LABEL_PT_SMALL), r_in, RIM_CLEARANCE_SMALL))

label_df <- df |>
  mutate(
    label = ifelse(two_ok, paste0(.data[[LABEL]], "\n", value_txt), .data[[LABEL]]),
    pt    = ifelse(big, LABEL_PT, LABEL_PT_SMALL),
    face  = ifelse(big, "bold", "plain")
  ) |>
  filter(two_ok | one_ok) |>
  mutate(
    # Label ink follows the fill, not the theme: white on dark fills (blue, red),
    # dark ink on the lighter ones (green, lavender, ochre)
    fill_hex    = IMPRINT_PALETTE[match(as.character(.data[[SECTOR]]), sector_levels)],
    fill_lum    = vapply(fill_hex, \(h) {
      rgb_lin <- (col2rgb(h)[, 1] / 255)^2.2
      sum(c(0.2126, 0.7152, 0.0722) * rgb_lin)
    }, numeric(1)),
    label_color = ifelse(fill_lum < LUM_DARK_FILL, "#FFFFFF", "#1A1A17"),
    size_mm     = pt / PT_PER_MM
  )

# Title — square canvas, no scaling needed (42 chars < 67)
plot_title <- "bubble-packed · r · ggplot2 · anyplot.ai"
n_chr      <- nchar(plot_title)
title_sz   <- if (n_chr > 67) round(12 * 67 / n_chr) else 12

p <- ggplot() +
  geom_polygon(
    data      = circle_polys,
    aes(x = x, y = y, group = id, fill = sector),
    color    = PAGE_BG,
    linewidth = 0.35
  ) +
  geom_text(
    data     = label_df,
    aes(x = x, y = y, label = label, color = label_color, size = size_mm, fontface = face),
    lineheight = 0.95
  ) +
  scale_color_identity() +
  scale_size_identity() +
  scale_x_continuous(expand = expansion(mult = 0.01)) +
  scale_y_continuous(expand = expansion(mult = 0.01)) +
  scale_fill_manual(
    values = setNames(IMPRINT_PALETTE[seq_along(sector_levels)], sector_levels),
    name   = SECTOR
  ) +
  coord_equal() +
  labs(
    title    = plot_title,
    subtitle = sprintf("Circle area: %s in USD billion (illustrative figures)", tolower(sub(" \\(.*", "", VALUE)))
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = NA),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    plot.title          = element_text(
      color  = INK,
      size   = title_sz,
      hjust  = 0.5,
      face   = "plain",
      margin = margin(t = 10, b = 4)
    ),
    plot.subtitle     = element_text(
      color  = INK_SOFT,
      size   = 9,
      hjust  = 0.5,
      margin = margin(b = 6)
    ),
    plot.title.position = "plot",
    legend.position   = "bottom",
    legend.direction  = "horizontal",
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.margin     = margin(6, 8, 6, 8),
    plot.margin       = margin(16, 16, 16, 16)
  )

# Save — square canvas: 6 x 6 in @ 400 dpi = 2400 x 2400 px
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' radar-multi: Multi-Series Radar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

IMPRINT_PALETTE <- c(
  "#009E73", # 1 — brand green, always first series
  "#C475FD", # 2 — lavender
  "#4467A3", # 3 — blue
  "#BD8233", # 4 — ochre
  "#AE3030", # 5 — matte red
  "#2ABCCD", # 6 — cyan
  "#954477", # 7 — rose
  "#99B314"  # 8 — lime
)

# coord_polar() munges straight polygon edges into arcs when interpolating
# between vertices; is_linear = TRUE keeps the radar spokes and value rings
# as straight-edged polygons, matching the spec's "closed polygon" per axis.
# clip = "off" lets the manually-placed category labels below sit outside
# the r=100 ring without being clipped by the panel boundary.
coord_radar <- function(start = 0, direction = 1, clip = "off") {
  ggproto("CoordRadar", CoordPolar,
    theta = "x", r = "y", start = start, direction = sign(direction),
    is_linear = function(coord) TRUE,
    clip = clip
  )
}

# Columns: set these to your table's column names
ATTRIBUTE <- "Attribute"     # role: category
SCORE     <- "Score (0-100)" # role: value
PHONE     <- "Phone"         # role: series

# Data: replace this block with your own table, for example df <- read.csv("phones.csv", check.names = FALSE)
set.seed(42)
attributes <- c("Battery Life", "Camera", "Performance", "Display", "Value", "Durability")
df <- tibble::tibble(
  !!PHONE     := rep(c("Aurora X12", "Nimbus S8", "Ridgeline Pro"), each = length(attributes)),
  !!ATTRIBUTE := rep(attributes, times = 3),
  !!SCORE     := c(
    72, 65, 88, 80, 55, 70,   # Aurora X12   - performance-focused flagship
    90, 78, 60, 68, 82, 75,   # Nimbus S8    - battery + value pick
    58, 92, 75, 95, 45, 85    # Ridgeline Pro - camera + display, premium price
  )
)

# Plot: reads only df and the constants above
df[[ATTRIBUTE]] <- factor(df[[ATTRIBUTE]], levels = unique(df[[ATTRIBUTE]]))
df[[PHONE]]     <- factor(df[[PHONE]], levels = unique(df[[PHONE]]))
attr_levels <- levels(df[[ATTRIBUTE]])

# The outer ring is the next multiple of 20 above the largest score; rings run
# every fifth of it (20/40/60/80/100 for a 0-100 scale).
r_max   <- ceiling(max(df[[SCORE]], na.rm = TRUE) / 20) * 20
r_step  <- r_max / 5
ring_at <- seq(r_step, r_max, by = r_step)
n_axes  <- length(attr_levels)
START   <- -pi / 2

ring_df <- function(r) {
  out <- data.frame(factor(attr_levels, levels = attr_levels), r)
  names(out) <- c(ATTRIBUTE, SCORE)
  out
}

# Spokes run from the center to the outer ring only.
spoke_df <- rbind(ring_df(0), ring_df(r_max))

# Axis names sit outside the outer ring, anchored by their nearest edge so the
# gap to the ring (and to the leader halos) is the same on every side.
theta_k  <- START + 2 * pi * (seq_len(n_axes) - 0.5) / n_axes
label_df <- ring_df(r_max * 1.12)
label_df$label <- attr_levels
label_df$hj    <- 0.5 - 0.5 * sin(theta_k)
label_df$vj    <- 0.5 - 0.5 * cos(theta_k)

# Value labels stand on their rings in the gap between the last two axes, at the
# angle where every ring position is farthest from every polygon outline.
to_xy <- function(x, r) {
  th <- START + 2 * pi * (x - 0.5) / n_axes
  cbind(r * sin(th), r * cos(th))
}
seg_dist <- function(p, a, b) {
  ab <- b - a
  t  <- pmin(pmax(((p[1] - a[, 1]) * ab[, 1] + (p[2] - a[, 2]) * ab[, 2]) / rowSums(ab^2), 0), 1)
  sqrt((p[1] - (a[, 1] + t * ab[, 1]))^2 + (p[2] - (a[, 2] + t * ab[, 2]))^2)
}
outlines <- lapply(split(df, df[[PHONE]]), function(d) {
  d  <- d[!is.na(d[[SCORE]]), ]
  xy <- to_xy(as.integer(d[[ATTRIBUTE]]), d[[SCORE]])
  list(a = xy, b = xy[c(2:nrow(xy), 1), , drop = FALSE])
})
clearance <- function(f) {
  min(unlist(lapply(ring_at, function(r) {
    p <- drop(to_xy(n_axes - 1 + f, r))
    sapply(outlines, function(o) min(seg_dist(p, o$a, o$b)))
  })))
}
gap_grid <- seq(0.15, 0.85, by = 0.025)
gap_pos  <- gap_grid[which.max(sapply(gap_grid, clearance))]
value_df <- data.frame(x = n_axes - 1 + gap_pos, y = ring_at, label = format(ring_at))

# Value rings are drawn here rather than by the polar grid, which always adds one
# more ring past the end of the scale.
theta_fine <- seq(0.5, n_axes + 0.5, length.out = 361)
rings_df <- data.frame(
  x = rep(theta_fine, times = length(ring_at)),
  y = rep(ring_at, each = length(theta_fine))
)

# Each phone's single strongest attribute, ringed with an open halo.
leader_idx <- tapply(seq_len(nrow(df)), df[[PHONE]], function(idx) idx[which.max(df[[SCORE]][idx])])
leader_df <- df[unlist(leader_idx), ]

p <- ggplot(df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], group = .data[[PHONE]],
                    color = .data[[PHONE]], fill = .data[[PHONE]])) +
  geom_path(data = rings_df, aes(x = x, y = y, group = y),
            inherit.aes = FALSE, color = GRID, linewidth = 0.3) +
  geom_path(data = spoke_df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], group = .data[[ATTRIBUTE]]),
            inherit.aes = FALSE, color = GRID, linewidth = 0.3) +
  geom_polygon(alpha = 0.25, linewidth = 1.0) +
  geom_point(size = 4.5) +
  geom_point(
    data = leader_df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], color = .data[[PHONE]]),
    inherit.aes = FALSE, shape = 1, size = 6.5, stroke = 1.6, show.legend = FALSE
  ) +
  geom_text(
    data = label_df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], label = label, hjust = hj, vjust = vj),
    inherit.aes = FALSE, color = INK, size = 10 / .pt
  ) +
  geom_label(
    data = value_df, aes(x = x, y = y, label = label), inherit.aes = FALSE,
    fill = PAGE_BG, text.colour = INK_SOFT, border.colour = NA, size = 8 / .pt,
    label.padding = unit(0.12, "lines"), label.r = unit(0, "lines")
  ) +
  coord_radar(start = START) +
  scale_y_continuous(limits = c(0, r_max), breaks = ring_at, expand = c(0, 0),
                     oob = scales::oob_keep) +
  scale_x_discrete(limits = attr_levels) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  labs(
    title = "radar-multi · r · ggplot2 · anyplot.ai",
    subtitle = SCORE,
    caption = "Each phone leads on a different axis — no single winner across all six attributes",
    x = NULL, y = NULL, color = NULL, fill = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.border       = element_blank(),
    axis.line          = element_blank(),
    axis.ticks         = element_blank(),
    panel.grid         = element_blank(),
    # category labels and ring values come from the text layers above
    axis.text          = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "bold", hjust = 0.5),
    plot.subtitle      = element_text(color = INK_SOFT, size = 10, hjust = 0.5, margin = margin(t = 2, b = 2)),
    plot.caption       = element_text(color = INK_SOFT, size = 7, hjust = 0.5, margin = margin(t = 8)),
    plot.margin        = margin(8, 64, 8, 64),
    legend.position    = "bottom",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_blank()
  ) +
  guides(fill = guide_legend(override.aes = list(alpha = 0.5)))

# Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

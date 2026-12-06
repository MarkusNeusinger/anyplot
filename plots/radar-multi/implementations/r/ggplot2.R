#' anyplot.ai
#' radar-multi: Multi-Series Radar Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-08-20

library(ggplot2)
library(ragg)

set.seed(42)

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
r_max  <- ceiling(max(df[[SCORE]], na.rm = TRUE) / 20) * 20
r_step <- r_max / 5

# Alternating ring bands (drawn back-to-front: wide band first, then a
# narrower band painted in the page color to punch out the gap) give the
# grid a touch of depth beyond the gridlines alone.
ring_df <- function(r) {
  out <- data.frame(factor(attr_levels, levels = attr_levels), r)
  names(out) <- c(ATTRIBUTE, SCORE)
  out
}
ring_hi <- ring_df(r_max * 0.8)
ring_lo <- ring_df(r_max * 0.6)

# Category labels are drawn manually, clear of the outer ring: the polar axis
# text sits exactly on the panel boundary, where the ring cuts through it.
label_df <- ring_df(r_max * 1.16)
label_df$label <- attr_levels

# Each phone's single strongest attribute, ringed with an open halo.
leader_idx <- tapply(seq_len(nrow(df)), df[[PHONE]], function(idx) idx[which.max(df[[SCORE]][idx])])
leader_df <- df[unlist(leader_idx), ]

p <- ggplot(df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], group = .data[[PHONE]],
                    color = .data[[PHONE]], fill = .data[[PHONE]])) +
  geom_polygon(data = ring_hi, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]]), inherit.aes = FALSE,
               fill = INK, alpha = 0.16) +
  geom_polygon(data = ring_lo, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]]), inherit.aes = FALSE,
               fill = PAGE_BG) +
  geom_polygon(alpha = 0.25, linewidth = 1.0) +
  geom_point(size = 4.5) +
  geom_point(
    data = leader_df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], color = .data[[PHONE]]),
    inherit.aes = FALSE, shape = 1, size = 8, stroke = 1.6, show.legend = FALSE
  ) +
  geom_text(
    data = label_df, aes(x = .data[[ATTRIBUTE]], y = .data[[SCORE]], label = label),
    inherit.aes = FALSE, color = INK, size = 10 / .pt
  ) +
  coord_radar(start = -pi / 2) +
  # Open-ended upper limit so the panel grows to fit the label layer; breaks
  # stop at the outer ring, so no gridline is drawn out there.
  scale_y_continuous(limits = c(0, NA), breaks = seq(0, r_max, by = r_step),
                     expand = expansion(mult = c(0, 0.06))) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_fill_manual(values = IMPRINT_PALETTE) +
  labs(
    title = "radar-multi · r · ggplot2 · anyplot.ai",
    caption = "Each phone leads on a different axis — no single winner across all six attributes",
    x = NULL, y = SCORE, color = NULL, fill = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.border       = element_blank(),
    axis.line          = element_blank(),
    axis.ticks         = element_blank(),
    panel.grid.major   = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    # category labels come from the geom_text layer, so the built-in polar
    # axis text is suppressed to avoid a second, overlapping set.
    axis.text.x        = element_blank(),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.title.y       = element_text(color = INK_SOFT, size = 7, hjust = 0.85, margin = margin(r = 4)),
    plot.title         = element_text(color = INK, size = 12, face = "bold", hjust = 0.5),
    plot.caption       = element_text(color = INK_SOFT, size = 7, hjust = 0.5, margin = margin(t = 8)),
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

#' anyplot.ai
#' parliament-basic: Parliament Seat Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette, canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
PARTY <- "Party"  # role: party
SEATS <- "Seats"  # role: seats

# Data: replace this block with your own table, for example df <- read.csv("chamber.csv", check.names = FALSE)
df <- tibble::tibble(
  !!PARTY := c("Harbor Union", "Ridgeline Front", "Cobalt Guild", "Meadow League",
               "Quarry Alliance", "Willow Assembly", "Lantern Circle"),
  !!SEATS := c(142, 118, 97, 85, 68, 62, 48)
)

# Plot: reads only df and the constants above
df[[PARTY]] <- factor(df[[PARTY]], levels = unique(df[[PARTY]]))
df[[SEATS]] <- round(dplyr::coalesce(as.numeric(df[[SEATS]]), 0))
n_seats <- sum(df[[SEATS]])

# Concentric arcs: as many as the chamber's size allows (up to 14), the arcs as far
# apart as neighboring seats within an arc; the inner radius follows from that
OUTER <- 2.5
n_rows <- 14
while (n_rows > 1 && pi * n_rows * (n_rows - 1) / 2 > 0.5 * n_seats) n_rows <- n_rows - 1
arc_area <- pi * n_rows * (n_rows - 1) / 2
inner    <- if (n_rows > 1) OUTER * (n_seats - arc_area) / (n_seats + arc_area) else OUTER
radii    <- if (n_rows > 1) seq(inner, OUTER, length.out = n_rows) else OUTER
gap      <- if (n_rows > 1) (OUTER - inner) / (n_rows - 1) else pi * OUTER / n_seats
dot_r    <- 0.75 * gap / 2

# Seats per arc grow with its radius (largest remainder), so spacing stays even
share   <- n_seats * radii / sum(radii)
per_row <- floor(share)
short   <- n_seats - sum(per_row)
per_row[order(share - per_row, decreasing = TRUE)[seq_len(short)]] <-
  per_row[order(share - per_row, decreasing = TRUE)[seq_len(short)]] + 1

seats <- do.call(rbind, lapply(seq_len(n_rows), function(i) {
  k <- seq_len(per_row[i])
  data.frame(angle = pi * (1 - (k - 0.5) / per_row[i]), radius = radii[i])
}))
# Left to right across all arcs, so each party fills one contiguous wedge
seats <- seats[order(-round(seats$angle, 9), seats$radius), ]
seats$party <- rep(df[[PARTY]], times = df[[SEATS]])
seats$x <- seats$radius * cos(seats$angle)
seats$y <- seats$radius * sin(seats$angle)

# The panel has a fixed size, so a dot's size in points follows from its size in data units
PANEL_W <- 5.4
span_x  <- 2 * (OUTER + dot_r)
span_y  <- OUTER + 2 * dot_r
dot_pt  <- 2 * dot_r / span_x * PANEL_W * 72  # pch 21 draws a circle 0.75 of the font size wide

legend_labels <- sprintf("%s  (%.0f)", df[[PARTY]], df[[SEATS]])
party_colors  <- setNames(IMPRINT_PALETTE[seq_len(nrow(df))], levels(df[[PARTY]]))

p <- ggplot(seats, aes(x = x, y = y, fill = party)) +
  geom_point(shape = 21, size = dot_pt / (0.75 * .pt), stroke = 0, color = PAGE_BG) +
  scale_fill_manual(values = party_colors, labels = legend_labels) +
  coord_fixed(xlim = c(-OUTER - dot_r, OUTER + dot_r), ylim = c(-dot_r, OUTER + dot_r),
              expand = FALSE, clip = "off") +
  labs(title = "parliament-basic · r · ggplot2 · anyplot.ai",
       fill = sprintf("%s (%s)", PARTY, tolower(SEATS))) +
  guides(fill = guide_legend(override.aes = list(size = 6), nrow = 2, byrow = TRUE)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_blank(),
    axis.text         = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 8)),
    plot.margin       = margin(16, 16, 16, 16),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 10),
    legend.position   = "bottom",
    legend.title.position = "top",
    legend.title      = element_text(color = INK, size = 11, hjust = 0.5),
    legend.margin     = margin(8, 12, 8, 12),
    panel.widths      = unit(PANEL_W, "in"),
    panel.heights     = unit(PANEL_W * span_y / span_x, "in")
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)

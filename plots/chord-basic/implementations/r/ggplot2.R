#' anyplot.ai
#' chord-basic: Basic Chord Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette — one distinct hue per region, first sector brand green
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Geometry helpers (pure math) -------------------------------------------
deg2rad <- function(d) d * pi / 180

pt_on_circle <- function(angle_deg, r) {
  data.frame(x = r * cos(deg2rad(angle_deg)), y = r * sin(deg2rad(angle_deg)))
}

arc_seq <- function(a_from, a_to, r, n = 50) {
  a <- seq(a_from, a_to, length.out = n)
  data.frame(x = r * cos(deg2rad(a)), y = r * sin(deg2rad(a)))
}

# Quadratic bezier with control point pinned at the centre (0, 0) — this is
# what bends each chord toward the middle of the circle.
bezier_to_centre <- function(p0, p1, n = 40) {
  t <- seq(0, 1, length.out = n)
  data.frame(
    x = (1 - t)^2 * p0$x + t^2 * p1$x,
    y = (1 - t)^2 * p0$y + t^2 * p1$y
  )
}

# Columns: set these to your table's column names
SOURCE <- "Origin region"                    # role: source
TARGET <- "Destination region"               # role: target
VALUE  <- "Migrants (millions per year)"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("flows.csv", check.names = FALSE)
# Annual migration flows between world regions; rows are grouped by origin in
# the order the sectors are laid out around the circle.
set.seed(42)
df <- tibble::tibble(
  !!SOURCE := c("Africa", "Africa", "Africa",
                "Europe", "Europe", "Europe",
                "Asia", "Asia", "Asia",
                "Oceania", "Oceania",
                "N. America", "N. America",
                "S. America", "S. America", "S. America"),
  !!TARGET := c("Europe", "Asia", "N. America",
                "N. America", "Asia", "Oceania",
                "Europe", "N. America", "Oceania",
                "Asia", "Europe",
                "Europe", "Asia",
                "N. America", "Europe", "Oceania"),
  !!VALUE  := c(2.4, 1.3, 0.9,
                1.6, 1.0, 0.7,
                3.2, 2.8, 1.1,
                0.5, 0.4,
                0.8, 0.6,
                2.1, 1.2, 0.3)
)

# Plot: reads only df and the constants above
flows <- data.frame(
  source = df[[SOURCE]],
  target = df[[TARGET]],
  value  = df[[VALUE]]
)
flows <- flows[complete.cases(flows), ]  # a missing cell has no flow to draw
flows$id <- seq_len(nrow(flows))
entities <- unique(c(flows$source, flows$target))

# --- Sector layout: each region gets an arc sized by its total flow ---------
R_IN   <- 1.00   # inner radius — chords attach here
R_OUT   <- 1.085  # outer radius — sector band thickness
R_LAB   <- 1.12   # region labels, anchored on the side facing away from the ring
GAP_DEG <- 3      # blank gap between adjacent sectors
N       <- length(entities)

sector_total <- sapply(entities, function(e) {
  sum(flows$value[flows$source == e]) + sum(flows$value[flows$target == e])
})
avail <- 360 - N * GAP_DEG

sector_df <- data.frame(entity = entities, sec_total = sector_total)
sector_df$span    <- sector_df$sec_total / sum(sector_total) * avail
sector_df$a_start <- NA_real_
sector_df$a_end   <- NA_real_
cursor <- 90  # start at the top, lay sectors counter-clockwise
for (i in seq_len(N)) {
  sector_df$a_start[i] <- cursor
  sector_df$a_end[i]   <- cursor + sector_df$span[i]
  cursor <- sector_df$a_end[i] + GAP_DEG
}

# --- Flow ends: each flow occupies a slice on its source AND target sector --
ends <- bind_rows(
  transmute(flows, entity = source, flow_id = id, is_source = TRUE,  value, partner = target),
  transmute(flows, entity = target, flow_id = id, is_source = FALSE, value, partner = source)
)
ends$entity  <- factor(ends$entity, levels = entities)
ends$partner <- factor(ends$partner, levels = entities)
ends <- ends %>%
  arrange(entity, is_source, partner) %>%
  group_by(entity) %>%
  mutate(cum_end = cumsum(value), cum_start = cum_end - value) %>%
  ungroup() %>%
  left_join(sector_df, by = "entity") %>%
  mutate(
    ang1 = a_start + cum_start / sec_total * span,
    ang2 = a_start + cum_end   / sec_total * span
  )

# --- Build sector band polygons (annulus segments) --------------------------
sector_poly <- do.call(rbind, lapply(seq_len(N), function(i) {
  outer <- arc_seq(sector_df$a_start[i], sector_df$a_end[i], R_OUT)
  inner <- arc_seq(sector_df$a_end[i], sector_df$a_start[i], R_IN)  # reversed
  poly  <- rbind(outer, inner)
  poly$entity <- entities[i]
  poly$group  <- paste0("sector_", i)
  poly
}))

# --- Build chord ribbons: source arc → bezier → target arc → bezier back ----
ribbon_df <- do.call(rbind, lapply(flows$id, function(fid) {
  src <- ends[ends$flow_id == fid & ends$is_source, ]
  tgt <- ends[ends$flow_id == fid & !ends$is_source, ]
  poly <- rbind(
    arc_seq(src$ang1, src$ang2, R_IN, n = 20),
    bezier_to_centre(pt_on_circle(src$ang2, R_IN), pt_on_circle(tgt$ang1, R_IN)),
    arc_seq(tgt$ang1, tgt$ang2, R_IN, n = 20),
    bezier_to_centre(pt_on_circle(tgt$ang2, R_IN), pt_on_circle(src$ang1, R_IN))
  )
  poly$group      <- paste0("ribbon_", fid)
  poly$src_entity <- as.character(src$entity)
  poly
}))
# Draw widest chords first so thin ones stay visible on top
ribbon_order <- flows$id[order(flows$value, decreasing = TRUE)]
ribbon_df$group <- factor(ribbon_df$group,
                          levels = paste0("ribbon_", ribbon_order))

# --- Region labels at the sector mid-angle ----------------------------------
label_df <- sector_df %>%
  mutate(
    mid = (a_start + a_end) / 2,
    x   = R_LAB * cos(deg2rad(mid)),
    y   = R_LAB * sin(deg2rad(mid)),
    hj  = 0.5 - 0.5 * cos(deg2rad(mid)),
    vj  = 0.5 - 0.5 * sin(deg2rad(mid))
  )

fill_values <- setNames(IMPRINT_PALETTE[seq_len(N)], entities)

# --- Plot -------------------------------------------------------------------
p <- ggplot() +
  geom_polygon(
    data = ribbon_df,
    aes(x, y, group = group, fill = src_entity),
    alpha = 0.55, color = NA
  ) +
  geom_polygon(
    data = sector_poly,
    aes(x, y, group = group, fill = entity),
    color = PAGE_BG, linewidth = 0.5
  ) +
  geom_text(
    data = label_df,
    aes(x, y, label = entity, hjust = hj, vjust = vj),
    color = INK, size = 3.8, fontface = "bold"
  ) +
  scale_fill_manual(values = fill_values, guide = "none") +
  coord_fixed(xlim = c(-1.62, 1.62), ylim = c(-1.62, 1.62), expand = FALSE) +
  labs(
    title    = "chord-basic · r · ggplot2 · anyplot.ai",
    subtitle = "Annual migration flows between world regions · chord width ∝ migrants, coloured by origin"
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title       = element_text(color = INK,      size = 12, hjust = 0.5,
                                    face = "bold", margin = margin(t = 6, b = 3)),
    plot.subtitle    = element_text(color = INK_SOFT, size = 8,  hjust = 0.5,
                                    margin = margin(b = 4)),
    plot.margin      = margin(10, 10, 10, 10)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

#' anyplot.ai
#' circos-basic: Circos Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants: pure geometry formulas that hold for any data
deg2rad <- function(deg) deg * pi / 180

polar_xy <- function(angle_deg, r) c(r * cos(deg2rad(angle_deg)), r * sin(deg2rad(angle_deg)))

arc_path <- function(a0, a1, r, n = 30) {
    angles <- seq(a0, a1, length.out = n)
    data.frame(x = r * cos(deg2rad(angles)), y = r * sin(deg2rad(angles)))
}

bezier_path <- function(p0, p1, control = c(0, 0), n = 30) {
    t <- seq(0, 1, length.out = n)
    data.frame(
        x = (1 - t)^2 * p0[1] + 2 * (1 - t) * t * control[1] + t^2 * p1[1],
        y = (1 - t)^2 * p0[2] + 2 * (1 - t) * t * control[2] + t^2 * p1[2]
    )
}

# Columns: set these to your table's column names
SOURCE <- "Origin region"                  # role: source
TARGET <- "Destination region"             # role: target
VALUE  <- "Trade flow (USD billions)"      # role: value
TRACK  <- "Net trade balance (USD billions)"  # role: track_data

# Data: inter-regional trade flows; replace this block with your own table,
# for example df <- read.csv("flows.csv", check.names = FALSE)
# Segments are laid out clockwise in the order they first appear as an origin.
df <- tibble::tribble(
    ~src,             ~dst,             ~val,
    "North America",  "Europe",         220,
    "North America",  "East Asia",      160,
    "North America",  "Latin America",  190,
    "Latin America",  "North America",  260,
    "Latin America",  "Europe",          60,
    "Europe",         "North America",  330,
    "Europe",         "East Asia",      240,
    "Europe",         "Africa",         110,
    "Europe",         "South Asia",      90,
    "Africa",         "Europe",         120,
    "Africa",         "East Asia",       70,
    "South Asia",     "East Asia",       80,
    "South Asia",     "Europe",          70,
    "East Asia",      "North America",  480,
    "East Asia",      "Europe",         380,
    "East Asia",      "South Asia",     150,
    "East Asia",      "Oceania",         90,
    "Oceania",        "East Asia",      130
)
# Track data: each origin region's net balance (exports minus imports), repeated on its rows
df <- df %>%
    mutate(net = ave(val, src, FUN = sum) - vapply(src, function(r) sum(val[dst == r]), numeric(1))) %>%
    transmute(!!SOURCE := src, !!TARGET := dst, !!VALUE := val, !!TRACK := net)

# Plot: reads only df and the constants above
flows <- df %>%
    transmute(
        source = .data[[SOURCE]], target = .data[[TARGET]],
        value = .data[[VALUE]], track = .data[[TRACK]]
    ) %>%
    filter(!is.na(value)) %>%
    mutate(conn_id = row_number())

segment_order <- unique(c(flows$source, flows$target))

# --- Segment sizing: arc length proportional to total flow touching it ------
gap_deg <- 4
n_seg   <- length(segment_order)

touches <- bind_rows(
    flows %>% transmute(segment = source, conn_id, value, role = "source"),
    flows %>% transmute(segment = target, conn_id, value, role = "target")
)

segment_totals <- touches %>%
    group_by(segment) %>%
    summarise(total = sum(value), .groups = "drop") %>%
    arrange(match(segment, segment_order)) %>%
    mutate(
        span = (360 - gap_deg * n_seg) * total / sum(total),
        color = IMPRINT_PALETTE[seq_len(n())]
    )

start_angle <- 90
angle_starts <- numeric(n_seg)
angle_ends   <- numeric(n_seg)
cur <- start_angle
for (i in seq_len(n_seg)) {
    angle_starts[i] <- cur
    angle_ends[i]   <- cur - segment_totals$span[i]
    cur <- angle_ends[i] - gap_deg
}
segment_totals$angle_start <- angle_starts
segment_totals$angle_end   <- angle_ends

# --- Trade balance per region (net exports − imports) → diverging track ----
balance <- flows %>%
    group_by(segment = source) %>%
    summarise(track = first(track), .groups = "drop")

div_ramp <- grDevices::colorRamp(c("#AE3030", PAGE_BG, "#4467A3"), space = "Lab")
net_to_color <- function(net, max_abs) {
    t <- pmin(pmax((net / max_abs + 1) / 2, 0), 1)
    rgb_mat <- div_ramp(t)
    grDevices::rgb(rgb_mat[, 1], rgb_mat[, 2], rgb_mat[, 3], maxColorValue = 255)
}

segment_totals <- segment_totals %>%
    left_join(balance %>% select(segment, track), by = "segment") %>%
    mutate(track = replace_na(track, 0), track_color = net_to_color(track, max(abs(track), 1)))

# --- Sub-arcs: divide each segment's span among its individual connections -
touches <- touches %>%
    left_join(segment_totals %>% select(segment, total, angle_start, angle_end), by = "segment") %>%
    arrange(segment, conn_id) %>%
    group_by(segment) %>%
    mutate(cum_before = cumsum(value) - value, cum_after = cumsum(value)) %>%
    ungroup() %>%
    mutate(
        seg_span = angle_start - angle_end,
        a0 = angle_start - seg_span * cum_before / total,
        a1 = angle_start - seg_span * cum_after / total
    )

ribbon_edges <- flows %>%
    left_join(
        touches %>% filter(role == "source") %>% transmute(conn_id, a0_s = a0, a1_s = a1),
        by = "conn_id"
    ) %>%
    left_join(
        touches %>% filter(role == "target") %>% transmute(conn_id, a0_t = a0, a1_t = a1),
        by = "conn_id"
    )

# --- Ribbon polygons: two arcs (at the sub-arc radius) joined by two Bezier
#     curves that sweep through the circle's center, the classic chord shape -
r_ribbon <- 1.00

ribbon_polygon <- function(row, r) {
    p_s1 <- polar_xy(row$a1_s, r)
    p_t0 <- polar_xy(row$a0_t, r)
    p_t1 <- polar_xy(row$a1_t, r)
    p_s0 <- polar_xy(row$a0_s, r)

    bind_rows(
        arc_path(row$a0_s, row$a1_s, r),
        bezier_path(p_s1, p_t0),
        arc_path(row$a0_t, row$a1_t, r),
        bezier_path(p_t1, p_s0)
    ) %>% mutate(conn_id = row$draw_order, source = row$source)
}

# Draw larger flows first and smaller ones last (on top) so thin connections
# stay traceable through the dense crossing zone near the center.
ribbon_edges <- ribbon_edges %>%
    arrange(desc(value)) %>%
    mutate(draw_order = row_number())

ribbons <- bind_rows(lapply(seq_len(nrow(ribbon_edges)), function(i) {
    ribbon_polygon(ribbon_edges[i, ], r_ribbon)
})) %>%
    left_join(segment_totals %>% select(segment, color), by = c("source" = "segment"))

# --- Track ring: constant-width band colored by net trade balance ----------
r_track_inner <- 1.06
r_track_outer <- 1.16

track_polys <- bind_rows(lapply(seq_len(nrow(segment_totals)), function(i) {
    seg <- segment_totals[i, ]
    bind_rows(
        arc_path(seg$angle_start, seg$angle_end, r_track_outer),
        arc_path(seg$angle_end, seg$angle_start, r_track_inner)
    ) %>% mutate(segment = seg$segment, color = seg$track_color)
}))

# --- Outer ring: one colored sector per segment -----------------------------
r_seg_inner <- 1.25
r_seg_outer <- 1.35

segment_polys <- bind_rows(lapply(seq_len(nrow(segment_totals)), function(i) {
    seg <- segment_totals[i, ]
    bind_rows(
        arc_path(seg$angle_start, seg$angle_end, r_seg_outer),
        arc_path(seg$angle_end, seg$angle_start, r_seg_inner)
    ) %>% mutate(segment = seg$segment, color = seg$color)
}))

# --- Segment labels, flipped on the circle's left half for legibility ------
segment_totals <- segment_totals %>%
    mutate(
        mid_angle   = (angle_start + angle_end) / 2,
        norm_angle  = ((mid_angle %% 360) + 360) %% 360,
        label_r     = r_seg_outer + 0.10,
        label_x     = label_r * cos(deg2rad(mid_angle)),
        label_y     = label_r * sin(deg2rad(mid_angle)),
        flipped     = norm_angle > 90 & norm_angle < 270,
        label_angle = ifelse(flipped, mid_angle + 180, mid_angle),
        label_hjust = ifelse(flipped, 1, 0)
    )

# --- Plot --------------------------------------------------------------------
# Dark page: a higher alpha keeps the blue and rose ribbons clear of the background
RIBBON_ALPHA <- if (THEME == "light") 0.42 else 0.58

title_text <- "Inter-regional Trade Flows · circos-basic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title_text))))

p <- ggplot() +
    geom_polygon(
        data = ribbons, aes(x, y, group = conn_id, fill = color),
        color = NA, alpha = RIBBON_ALPHA
    ) +
    geom_polygon(
        data = track_polys, aes(x, y, group = segment, fill = color),
        color = PAGE_BG, linewidth = 0.4
    ) +
    geom_polygon(
        data = segment_polys, aes(x, y, group = segment, fill = color),
        color = PAGE_BG, linewidth = 0.6
    ) +
    geom_text(
        data = segment_totals,
        aes(x = label_x, y = label_y, label = segment, angle = label_angle, hjust = label_hjust),
        size = 3.2, color = INK, vjust = 0.5
    ) +
    scale_fill_identity() +
    coord_fixed(xlim = c(-1.8, 1.8), ylim = c(-1.8, 1.8), clip = "off") +
    labs(
        title   = title_text,
        caption = sprintf(
            "Ribbon width: %s\nInner ring: net trade balance (red = deficit, cream = balanced, blue = surplus)",
            VALUE
        )
    ) +
    theme_void(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title       = element_text(color = INK, size = title_size, hjust = 0.5, margin = margin(b = 10)),
        plot.caption     = element_text(color = INK_SOFT, size = 7, hjust = 0.5, margin = margin(t = 10)),
        plot.margin      = margin(t = 15, r = 15, b = 15, l = 15)
    )

# --- Save (PNG, both themes) -------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 6,
    height   = 6,
    units    = "in",
    dpi      = 400
)

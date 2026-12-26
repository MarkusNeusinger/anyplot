#' anyplot.ai
#' circos-basic: Circos Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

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
FULL_BAR <- 5000   # enrolled students that fill a bar to the outer edge of its track
GAP_DEG  <- 4      # gap between neighbouring segments, in degrees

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

# Blend colors toward the page color: w = 0 keeps the color, w = 1 gives the page
mix_with_page <- function(col, w) {
    m <- grDevices::col2rgb(col) * (1 - w) + grDevices::col2rgb(PAGE_BG)[, 1] * w
    grDevices::rgb(m[1, ], m[2, ], m[3, ], maxColorValue = 255)
}

# Columns: set these to your table's column names
SOURCE   <- "From field"                  # role: source
TARGET   <- "To field"                    # role: target
VALUE    <- "Students changing per year"  # role: value
ENROLLED <- "Students enrolled"           # role: track_data

# Data: students who change their study field at an invented university;
# replace this block with your own table, for example df <- read.csv("changes.csv", check.names = FALSE)
# Segments are laid out clockwise in the order they first appear as a source.
flows_raw <- tibble::tribble(
    ~src,           ~dst,           ~val,
    "Engineering",  "Informatics",  120,
    "Informatics",  "Engineering",   45,
    "Mathematics",  "Informatics",   95,
    "Informatics",  "Mathematics",   30,
    "Physics",      "Engineering",   70,
    "Engineering",  "Physics",       25,
    "Physics",      "Mathematics",   60,
    "Biology",      "Psychology",    85,
    "Psychology",   "Biology",       40,
    "Economics",    "Mathematics",   50,
    "Mathematics",  "Economics",     15,
    "Law",          "Psychology",    65,
    "Economics",    "Law",           55
)
enrolled <- c(
    Engineering = 4600, Informatics = 3900, Mathematics = 1800, Physics = 1300,
    Biology = 2700, Psychology = 3400, Economics = 2300, Law = 900
)
df <- flows_raw %>%
    transmute(!!SOURCE := src, !!TARGET := dst, !!VALUE := val, !!ENROLLED := unname(enrolled[src]))

# Plot: reads only df and the constants above
flows <- df %>%
    transmute(
        source = .data[[SOURCE]], target = .data[[TARGET]],
        value = .data[[VALUE]], enrolled = .data[[ENROLLED]]
    ) %>%
    filter(!is.na(value)) %>%
    mutate(conn_id = row_number())

segment_order <- unique(c(flows$source, flows$target))

# --- Segment sizing: arc length proportional to total flow touching it ------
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
        span = (360 - GAP_DEG * n_seg) * total / sum(total),
        color = IMPRINT_PALETTE[(seq_len(n()) - 1) %% length(IMPRINT_PALETTE) + 1]
    )

start_angle <- 90
angle_starts <- numeric(n_seg)
angle_ends   <- numeric(n_seg)
cur <- start_angle
for (i in seq_len(n_seg)) {
    angle_starts[i] <- cur
    angle_ends[i]   <- cur - segment_totals$span[i]
    cur <- angle_ends[i] - GAP_DEG
}
segment_totals$angle_start <- angle_starts
segment_totals$angle_end   <- angle_ends

# --- Students enrolled per field (from its rows as a source) → inner bars ---
enrolled_by_field <- flows %>%
    group_by(segment = source) %>%
    summarise(enrolled = first(enrolled), .groups = "drop")

segment_totals <- segment_totals %>%
    left_join(enrolled_by_field, by = "segment") %>%
    mutate(
        enrolled   = replace_na(enrolled, 0),
        band_color = mix_with_page(color, 0.78)
    )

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

# --- Inner track: a pale band per field, with a bar from zero in the field's color
r_track_inner <- 1.04
r_track_outer <- 1.20

sector <- function(a0, a1, r0, r1) {
    bind_rows(arc_path(a0, a1, r1), arc_path(a1, a0, r0))
}

band_polys <- bind_rows(lapply(seq_len(nrow(segment_totals)), function(i) {
    seg <- segment_totals[i, ]
    sector(seg$angle_start, seg$angle_end, r_track_inner, r_track_outer) %>%
        mutate(segment = seg$segment, color = seg$band_color)
}))

bar_polys <- bind_rows(lapply(which(segment_totals$enrolled > 0), function(i) {
    seg <- segment_totals[i, ]
    r_bar <- r_track_inner + (r_track_outer - r_track_inner) * min(seg$enrolled / FULL_BAR, 1)
    sector(seg$angle_start, seg$angle_end, r_track_inner, r_bar) %>%
        mutate(segment = seg$segment, color = seg$color)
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

# --- Segment labels: level text outside the ring, centred on a box that clears it
# Half-extent of each name's box in data units, from its length (3.4 mm text on a 6 in canvas)
LABEL_PAD <- 0.07
segment_totals <- segment_totals %>%
    mutate(
        mid_angle = (angle_start + angle_end) / 2,
        half_w    = 0.027 * nchar(segment),
        half_h    = 0.045,
        # distance from the ring to the box centre: the box's reach along the radial direction
        reach     = half_w * abs(cos(deg2rad(mid_angle))) + half_h * abs(sin(deg2rad(mid_angle))),
        label_r   = r_seg_outer + LABEL_PAD + reach,
        label_x   = label_r * cos(deg2rad(mid_angle)),
        label_y   = label_r * sin(deg2rad(mid_angle))
    )

# --- Plot --------------------------------------------------------------------
# Dark page: a higher alpha keeps the blue and rose ribbons clear of the background
RIBBON_ALPHA <- if (THEME == "light") 0.42 else 0.58

title_text <- "Changes of Study Field · circos-basic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title_text))))

# The panel is as wide as the ring plus its labels
x_half <- max(abs(segment_totals$label_x) + segment_totals$half_w) + 0.03
y_half <- max(abs(segment_totals$label_y) + segment_totals$half_h, r_seg_outer) + 0.03
y_half <- max(y_half, x_half)

p <- ggplot() +
    geom_polygon(
        data = ribbons, aes(x, y, group = conn_id, fill = color),
        color = PAGE_BG, linewidth = 0.12, alpha = RIBBON_ALPHA
    ) +
    geom_polygon(
        data = band_polys, aes(x, y, group = segment, fill = color),
        color = NA
    ) +
    geom_polygon(
        data = bar_polys, aes(x, y, group = segment, fill = color),
        color = NA
    ) +
    geom_polygon(
        data = segment_polys, aes(x, y, group = segment, fill = color),
        color = PAGE_BG, linewidth = 0.6
    ) +
    geom_text(
        data = segment_totals,
        aes(x = label_x, y = label_y, label = segment),
        size = 3.4, color = INK
    ) +
    scale_fill_identity() +
    coord_fixed(xlim = c(-x_half, x_half), ylim = c(-y_half, y_half), expand = FALSE, clip = "off") +
    labs(
        title   = title_text,
        caption = sprintf(
            "Ribbon width: %s, in the color of the field they leave\nInner bars: %s, full bar = %s",
            tolower(VALUE), tolower(ENROLLED), format(FULL_BAR, big.mark = ",")
        )
    ) +
    theme_void(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title       = element_text(color = INK, size = title_size, hjust = 0.5, margin = margin(b = 6)),
        plot.caption     = element_text(color = INK_SOFT, size = 7.5, hjust = 0.5, margin = margin(t = 6)),
        plot.margin      = margin(t = 10, r = 0, b = 10, l = 0)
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

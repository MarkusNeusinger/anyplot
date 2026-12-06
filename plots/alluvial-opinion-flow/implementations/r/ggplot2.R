#' anyplot.ai
#' alluvial-opinion-flow: Opinion Flow Diagram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-30

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette: the ordered Likert levels take steps of the diverging marks
# ramp instead (matte red pole, grey midpoint, brand green pole)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
RAMP_GOOD <- IMPRINT_PALETTE[1]
RAMP_BAD  <- IMPRINT_PALETTE[5]
RAMP_MID  <- if (THEME == "light") "#6B6A63" else "#686762"

# Ribbon opacity: stable respondents, the dominant direction of a category pair,
# and the minor direction (stronger on dark so thin strands keep standing out)
ALPHA_STABLE   <- if (THEME == "light") 0.55 else 0.62
ALPHA_DOMINANT <- if (THEME == "light") 0.38 else 0.46
ALPHA_MINOR    <- if (THEME == "light") 0.16 else 0.24

KIND_ALPHA <- c(minor = ALPHA_MINOR, dominant = ALPHA_DOMINANT, stable = ALPHA_STABLE)

# Constants: the ordered answer scale, listed from the bottom of each column up
LEVELS <- c("Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree")
SURVEY_QUESTION <- "Support for a national carbon tax"

# Columns: set these to your table's column names
WAVE   <- "Transition between waves"  # role: wave
SOURCE <- "Opinion in source wave"    # role: source_category
TARGET <- "Opinion in target wave"    # role: target_category
FLOW   <- "Respondents"               # role: flow_count

# Data: replace this block with your own table, for example df <- read.csv("flows.csv", check.names = FALSE)
# One row per transition between neighbouring waves: 500 respondents, 3 waves
set.seed(42)
m12 <- matrix(c(
    65, 12,  3,  0,  0,   # Strongly Agree →
    10,110, 15,  5,  0,   # Agree →
     3, 18, 72, 25, 12,   # Neutral →
     0,  5, 15, 78, 12,   # Disagree →
     0,  0,  2,  8, 30    # Strongly Disagree →
), nrow = 5, byrow = TRUE, dimnames = list(LEVELS, LEVELS))
m23 <- matrix(c(
    68,  8,  2,  0,  0,   # Strongly Agree →
    12,115, 12,  6,  0,   # Agree →
     2, 12, 63, 22,  8,   # Neutral →
     0,  4, 10, 90, 12,   # Disagree →
     0,  0,  1,  8, 45    # Strongly Disagree →
), nrow = 5, byrow = TRUE, dimnames = list(LEVELS, LEVELS))
as_rows <- function(m, label) {
    g <- expand.grid(src = rownames(m), tgt = colnames(m), stringsAsFactors = FALSE)
    g$n    <- m[cbind(g$src, g$tgt)]
    g$wave <- label
    g[g$n > 0, ]
}
flows <- rbind(
    as_rows(m12, "Wave 1 (January) → Wave 2 (April)"),
    as_rows(m23, "Wave 2 (April) → Wave 3 (July)")
)
df <- tibble::tibble(
    !!WAVE   := flows$wave,
    !!SOURCE := flows$src,
    !!TARGET := flows$tgt,
    !!FLOW   := flows$n
)

# Plot: reads only df and the constants above
transitions <- unique(df[[WAVE]])
wave_names  <- unique(c(sub(" → .*", "", transitions), sub(".* → ", "", transitions)))
n_waves     <- length(wave_names)
wave_x      <- seq_len(n_waves)
node_w      <- 0.10

present    <- unique(c(df[[SOURCE]], df[[TARGET]]))
categories <- c(intersect(LEVELS, present), setdiff(present, LEVELS))
level_cols <- setNames(colorRampPalette(c(RAMP_GOOD, RAMP_MID, RAMP_BAD))(length(categories)), categories)

# One flow matrix per transition (rows = source category, columns = target)
mats <- lapply(transitions, function(tr) {
    d <- df[df[[WAVE]] == tr, ]
    m <- matrix(0, length(categories), length(categories), dimnames = list(categories, categories))
    m[cbind(match(d[[SOURCE]], categories), match(d[[TARGET]], categories))] <- d[[FLOW]]
    m
})

# Respondents per category and wave: sources of each transition, targets of the last
wave_totals <- c(lapply(mats, rowSums, na.rm = TRUE), list(colSums(mats[[length(mats)]], na.rm = TRUE)))

# Compute stacked y-positions for each category at a wave
stack_pos <- function(totals, gap_frac = 0.025) {
    g   <- sum(totals) * gap_frac
    pos <- data.frame(
        category = names(totals), total = as.numeric(totals),
        y_bot = NA_real_, y_top = NA_real_, y_mid = NA_real_,
        stringsAsFactors = FALSE
    )
    y <- 0
    for (i in seq_len(nrow(pos))) {
        pos$y_bot[i] <- y
        pos$y_top[i] <- y + pos$total[i]
        pos$y_mid[i] <- y + pos$total[i] / 2
        y            <- y + pos$total[i] + g
    }
    pos
}

wave_pos <- lapply(wave_totals, stack_pos)

# Compute flow y-segments, stacked within each node in category order; a
# changer flow is "dominant" when it outweighs the opposite flow of its pair
flow_segs <- function(mat, pfrom, pto) {
    src_off <- setNames(pfrom$y_bot, pfrom$category)
    tgt_off <- setNames(pto$y_bot,   pto$category)
    rows    <- list()
    for (from_c in categories) {
        for (to_c in categories) {
            cnt <- mat[from_c, to_c]
            if (is.na(cnt) || cnt == 0) next
            y1b <- src_off[[from_c]]
            y2b <- tgt_off[[to_c]]
            kind <- if (from_c == to_c) "stable" else if (isTRUE(cnt > mat[to_c, from_c])) "dominant" else "minor"
            rows[[length(rows) + 1]] <- data.frame(
                from = from_c, to = to_c, count = cnt, kind = kind,
                y1_bot = y1b, y1_top = y1b + cnt,
                y2_bot = y2b, y2_top = y2b + cnt,
                stringsAsFactors = FALSE
            )
            src_off[[from_c]] <- src_off[[from_c]] + cnt
            tgt_off[[to_c]]   <- tgt_off[[to_c]]   + cnt
        }
    }
    do.call(rbind, rows)
}

# S-curve bezier ribbon polygon (control points keep curve horizontal at nodes)
bezier_ribbon <- function(x1, x2, y1b, y1t, y2b, y2t, n = 80) {
    t  <- seq(0, 1, length.out = n)
    xm <- (x1 + x2) / 2
    bx <- (1 - t)^3 * x1 + 3 * (1 - t)^2 * t * xm + 3 * (1 - t) * t^2 * xm + t^3 * x2
    yh <- (1 - t)^3 * y1t + 3 * (1 - t)^2 * t * y1t + 3 * (1 - t) * t^2 * y2t + t^3 * y2t
    yl <- (1 - t)^3 * y1b + 3 * (1 - t)^2 * t * y1b + 3 * (1 - t) * t^2 * y2b + t^3 * y2b
    data.frame(x = c(bx, rev(bx)), y = c(yh, rev(yl)))
}

make_ribbons <- function(segs, x1, x2) {
    do.call(rbind, lapply(seq_len(nrow(segs)), function(i) {
        s   <- segs[i, ]
        rbn <- bezier_ribbon(x1, x2, s$y1_bot, s$y1_top, s$y2_bot, s$y2_top)
        rbn$from      <- s$from
        rbn$kind      <- s$kind
        rbn$ribbon_id <- paste0(s$from, "_", s$to, "_x", x1)
        rbn
    }))
}

ribbons <- do.call(rbind, lapply(seq_along(mats), function(k) {
    make_ribbons(flow_segs(mats[[k]], wave_pos[[k]], wave_pos[[k + 1]]), wave_x[k], wave_x[k + 1])
}))

# Node rectangles for all waves
node_rects <- do.call(rbind, lapply(seq_len(n_waves), function(k) {
    pos <- wave_pos[[k]]
    data.frame(
        category = pos$category,
        xmin = wave_x[k] - node_w / 2, xmax = wave_x[k] + node_w / 2,
        ymin = pos$y_bot, ymax = pos$y_top,
        stringsAsFactors = FALSE
    )
}))

# Wave column headers
wave_top <- max(vapply(wave_pos, function(p) max(p$y_top), numeric(1)))
headers <- data.frame(
    x     = wave_x,
    y     = wave_top * 1.14,
    label = sub(" \\(", "\n(", wave_names)
)

# Category + count labels: left of the first wave, right of the last wave
wrap_cat <- function(cat) gsub("Strongly ", "Strongly\n", cat)
first_pos <- wave_pos[[1]]
last_pos  <- wave_pos[[n_waves]]

cat_left <- data.frame(
    x     = wave_x[1] - node_w / 2 - 0.04,
    y     = first_pos$y_mid,
    label = paste0(wrap_cat(first_pos$category), "\n(", first_pos$total, ")"),
    hjust = 1.0
)
cat_right <- data.frame(
    x     = wave_x[n_waves] + node_w / 2 + 0.04,
    y     = last_pos$y_mid,
    label = paste0(wrap_cat(last_pos$category), "\n(", last_pos$total, ")"),
    hjust = 0.0
)

# Count labels beside the nodes of the middle waves (none with only two waves)
mid_waves <- seq_len(n_waves)[-c(1, n_waves)]
w_counts <- data.frame(x = numeric(), y = numeric(), label = character(), hjust = numeric())
for (k in mid_waves) {
    w_counts <- rbind(w_counts, data.frame(
        x     = wave_x[k] + node_w / 2 + 0.025,
        y     = wave_pos[[k]]$y_mid,
        label = as.character(wave_pos[[k]]$total),
        hjust = 0.0
    ))
}

# Title and subtitle: net change between the first and last wave from the totals
net        <- last_pos$total - first_pos$total
up         <- which.max(net)
down       <- which.min(net)
short_wave <- sub(" \\(.*", "", wave_names)
signed     <- function(v) paste0(ifelse(v < 0, "−", "+"), abs(v))
title_str    <- paste0(SURVEY_QUESTION, " · alluvial-opinion-flow · r · ggplot2 · anyplot.ai")
title_fs     <- max(8L, round(12L * 67L / nchar(title_str)))
subtitle_str <- paste0(
    "Net change ", short_wave[1], "→", sub("Wave ", "", short_wave[n_waves]), ": ",
    first_pos$category[down], " ", signed(net[down]), "  ·  ",
    first_pos$category[up], " ", signed(net[up]), "\n",
    "Strong ribbons = stable respondents  ·  medium = dominant direction of a switch  ·  faint = opposite direction"
)

p <- ggplot() +
    # Ribbon layers, faintest first: minor-direction changers, the dominant
    # direction of each category pair (the net flow), then stable respondents
    lapply(names(KIND_ALPHA), function(kind) {
        geom_polygon(
            data  = ribbons[ribbons$kind == kind, ],
            aes(x = x, y = y, group = ribbon_id, fill = from),
            alpha = KIND_ALPHA[[kind]],
            color = NA
        )
    }) +
    # Nodes
    geom_rect(
        data      = node_rects,
        aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = category),
        color     = PAGE_BG,
        linewidth = 0.35
    ) +
    # Category + count labels (first wave left, last wave right)
    geom_text(
        data       = cat_left,
        aes(x = x, y = y, label = label, hjust = hjust),
        size       = 3.0,
        color      = INK,
        lineheight = 0.85
    ) +
    geom_text(
        data       = cat_right,
        aes(x = x, y = y, label = label, hjust = hjust),
        size       = 3.0,
        color      = INK,
        lineheight = 0.85
    ) +
    # Count labels of the middle waves
    geom_text(
        data  = w_counts,
        aes(x = x, y = y, label = label, hjust = hjust),
        size  = 2.8,
        color = INK_MUTED
    ) +
    # Wave headers
    geom_text(
        data       = headers,
        aes(x = x, y = y, label = label),
        size       = 3.2,
        color      = INK,
        fontface   = "bold",
        lineheight = 0.9
    ) +
    scale_fill_manual(values = level_cols, guide = "none") +
    labs(title = title_str, subtitle = subtitle_str) +
    theme_void() +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title      = element_text(
            color  = INK_SOFT,
            size   = title_fs,
            hjust  = 0.5,
            margin = margin(t = 14, b = 4)
        ),
        plot.subtitle   = element_text(
            color  = INK_MUTED,
            size   = 7.5,
            hjust  = 0.5,
            margin = margin(b = 8)
        ),
        plot.margin = margin(t = 12, r = 100, b = 20, l = 100, unit = "pt")
    ) +
    coord_cartesian(clip = "off")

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

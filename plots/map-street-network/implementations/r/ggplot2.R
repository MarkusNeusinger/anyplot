#' anyplot.ai
#' map-street-network: City Street Network Map by Road Class
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
STREET_INK  <- INK  # neutral anchor: one street colour, road class is carried by width

# Constants
ROAD_CLASSES <- c("primary", "secondary", "tertiary", "residential")
AREA_CLASSES <- c("park", "water")
ROAD_WIDTH   <- c(primary = 1.6, secondary = 1.0, tertiary = 0.5, residential = 0.22)
# Imprint semantic picks: park -> brand green, water -> blue, both translucent so they stay quiet
AREA_FILL    <- c(park = alpha(IMPRINT_PALETTE[1], 0.30), water = alpha(IMPRINT_PALETTE[3], 0.38))

# Columns: set these to your table's column names
FEATURE       <- "Feature ID"     # role: feature_id
VERTEX        <- "Vertex order"   # role: vertex_order
EAST          <- "East (m)"       # role: x_m
NORTH         <- "North (m)"      # role: y_m
FEATURE_CLASS <- "Feature class"  # role: feature_class

# Data: replace this block with your own table, for example df <- read.csv("streets.csv", check.names = FALSE)
# An invented trading town: old market centre inside a ring road, radial main roads,
# a merchants' grid quarter to the east, a river with three bridges and a rotated grid beyond it
set.seed(42)
size    <- 3000
cx      <- 1250
cy      <- 1950
grid_x0 <- 1900
bank_n  <- function(x) 880 + 110 * sin(2 * pi * x / 2200 + 0.6) + 120
bank_s  <- function(x) 880 + 110 * sin(2 * pi * x / 2200 + 0.6) - 120
ring_r  <- function(a) 470 + 30 * sin(3 * a + 0.4)

polygon_tbl <- function(x, y, cls) tibble(x = x, y = y, cls = cls)
ellipse     <- function(x0, y0, a, b) {
    t <- seq(0, 2 * pi, length.out = 49)[-49]
    wob <- 1 + 0.06 * sin(3 * t + 1) + 0.04 * cos(5 * t)
    polygon_tbl(x0 + a * wob * cos(t), y0 + b * wob * sin(t), "park")
}

river_x <- seq(0, size, by = 50)
areas <- list(
    polygon_tbl(c(river_x, rev(river_x)),
                c(bank_n(river_x) - 45, rev(bank_s(river_x) + 45)), "water"),
    polygon_tbl(c(2400, 2600, 2600, 2400), cy + c(290, 290, 580, 580), "park"),
    ellipse(700, 400, 290, 170),
    ellipse(390, 2670, 220, 150)
)

in_parks <- function(px, py) {
    hit <- rep(FALSE, length(px))
    for (park in Filter(\(a) a$cls[1] == "park", areas)) {
        qx <- mean(park$x) + 0.985 * (park$x - mean(park$x))
        qy <- mean(park$y) + 0.985 * (park$y - mean(park$y))
        j <- length(qx)
        for (i in seq_along(qx)) {
            cross <- ((qy[i] > py) != (qy[j] > py)) &
                (px < (qx[j] - qx[i]) * (py - qy[i]) / (qy[j] - qy[i]) + qx[i])
            hit <- xor(hit, cross)
            j <- i
        }
    }
    hit
}
in_box   <- function(x, y) x >= 0 & x <= size & y >= 0 & y <= size
ok_north <- function(x, y) in_box(x, y) & y >= bank_n(x) & x <= grid_x0 & !in_parks(x, y)
ok_east  <- function(x, y) in_box(x, y) & y >= bank_n(x) - 1e-6 & !in_parks(x, y)
ok_south <- function(x, y) in_box(x, y) & y <= bank_s(x) & !in_parks(x, y)
ok_main  <- function(x, y) in_box(x, y) & y >= bank_n(x)

cut_point <- function(xa, ya, xb, yb, ok) {
    lo <- 0
    hi <- 1
    for (k in 1:24) {
        m <- (lo + hi) / 2
        if (ok(xa + m * (xb - xa), ya + m * (yb - ya))) lo <- m else hi <- m
    }
    c(xa + lo * (xb - xa), ya + lo * (yb - ya))
}

streets <- list()
add_street <- function(x, y, cls, ok) {
    inside <- ok(x, y)
    run_x <- c()
    run_y <- c()
    runs <- list()
    for (i in seq_along(x)) {
        if (inside[i]) {
            if (length(run_x) == 0 && i > 1) {
                p <- cut_point(x[i], y[i], x[i - 1], y[i - 1], ok)
                run_x <- p[1]
                run_y <- p[2]
            }
            run_x <- c(run_x, x[i])
            run_y <- c(run_y, y[i])
        } else if (length(run_x) > 0 || (i > 1 && inside[i - 1])) {
            if (i > 1 && inside[i - 1]) {
                p <- cut_point(x[i - 1], y[i - 1], x[i], y[i], ok)
                run_x <- c(run_x, p[1])
                run_y <- c(run_y, p[2])
            }
            runs <- c(runs, list(tibble(x = run_x, y = run_y, cls = cls)))
            run_x <- c()
            run_y <- c()
        }
    }
    if (length(run_x) > 0) runs <- c(runs, list(tibble(x = run_x, y = run_y, cls = cls)))
    keep <- Filter(\(r) nrow(r) >= 2 && sum(sqrt(diff(r$x)^2 + diff(r$y)^2)) > 6, runs)
    streets <<- c(streets, keep)
}

# Ring road, cut into pieces between the radial roads
ring_a <- seq(0, 2 * pi, length.out = 73)[-73]
ring_x <- cx + ring_r(ring_a) * cos(ring_a)
ring_y <- cy + ring_r(ring_a) * sin(ring_a)
for (k in 0:8) {
    idx <- (k * 8 + 0:8) %% 72 + 1
    add_street(ring_x[idx], ring_y[idx], "secondary", in_box)
}

# Radial main roads; three of the southern ones bridge the river
arc_r <- seq(640, 3800, by = 160)
radial_deg <- seq(0, 320, by = 40)
for (d in radial_deg) {
    a <- d * pi / 180
    rho <- c(ring_r(a), arc_r)
    add_street(cx + rho * cos(a), cy + rho * sin(a), "primary",
               if (d %in% c(240, 280, 320)) in_box else ok_main)
}

# Concentric lanes and cross lanes between the radials outside the ring
for (k in seq_along(radial_deg)) {
    a0 <- radial_deg[k] * pi / 180
    for (rho in arc_r) {
        cls <- if ((rho - 640) %% 480 == 0) "tertiary" else "residential"
        for (j in 1:4) {
            a <- seq(a0 + (j - 1) * pi / 18, a0 + j * pi / 18, length.out = 7)
            add_street(cx + rho * cos(a), cy + rho * sin(a), cls, ok_north)
        }
    }
    for (a in a0 + c(1, 2, 3) * pi / 18) {
        rho <- c(ring_r(a), arc_r)
        for (i in seq_len(length(rho) - 1)) {
            add_street(cx + rho[i:(i + 1)] * cos(a), cy + rho[i:(i + 1)] * sin(a),
                       "residential", ok_north)
        }
    }
}

# Old market centre: bent spokes from the market loop to the ring, joined by crooked lanes
spoke_idx <- seq(1, 72, by = 4)
spokes <- lapply(spoke_idx, function(i) {
    a <- ring_a[i]
    f <- c(0, 0.25, 0.5, 0.75, 1)
    bend <- c(0, rnorm(3, sd = 20), 0)
    x0 <- cx + 75 * cos(a)
    y0 <- cy + 75 * sin(a)
    tibble(x = x0 + f * (ring_x[i] - x0) - bend * sin(a),
           y = y0 + f * (ring_y[i] - y0) + bend * cos(a))
})
for (s in seq_along(spokes)) {
    add_street(spokes[[s]]$x, spokes[[s]]$y,
               if (s %% 2 == 1) "tertiary" else "residential", in_box)
    nxt <- spokes[[s %% length(spokes) + 1]]
    for (f in 2:4) {
        if (runif(1) < 0.6) {
            mid <- c(mean(c(spokes[[s]]$x[f], nxt$x[f])), mean(c(spokes[[s]]$y[f], nxt$y[f]))) +
                rnorm(2, sd = 18)
            add_street(c(spokes[[s]]$x[f], mid[1], nxt$x[f]),
                       c(spokes[[s]]$y[f], mid[2], nxt$y[f]), "residential", in_box)
            if (runif(1) < 0.4) {
                turn <- runif(1, 0, 2 * pi)
                len <- runif(1, 30, 60)
                add_street(mid[1] + c(0, len * 0.5 * cos(turn), len * cos(turn + 0.5)),
                           mid[2] + c(0, len * 0.5 * sin(turn), len * sin(turn + 0.5)),
                           "residential", in_box)
            }
        }
    }
}
market <- bind_rows(lapply(spokes, \(s) s[1, ]))
add_street(c(market$x, market$x[1]), c(market$y, market$y[1]), "tertiary", in_box)

# Riverside roads on both banks
for (s in 0:2) {
    bx <- seq(s * 1000, (s + 1) * 1000, by = 50)
    add_street(bx, bank_n(bx), "secondary", in_box)
    add_street(bx, bank_s(bx), "secondary", in_box)
}

# Merchants' grid quarter east of the old town
col_x <- seq(grid_x0, size - 100, by = 100)
row_k <- seq(-10, 10)
row_y <- cy + 145 * row_k
keep_row <- row_y > max(bank_n(col_x)) + 40 & row_y < size & row_k != 0
for (i in seq_along(col_x)) {
    vy <- c(bank_n(col_x[i]), row_y[keep_row], size)
    cls <- if (i == 1) "secondary" else if ((i - 1) %% 4 == 0) "tertiary" else "residential"
    for (j in seq_len(length(vy) - 1)) add_street(rep(col_x[i], 2), vy[j:(j + 1)], cls, ok_east)
}
for (k in which(keep_row)) {
    hx <- c(col_x, size)
    cls <- if (row_k[k] %% 3 == 0) "tertiary" else "residential"
    for (j in seq_len(length(hx) - 1)) add_street(hx[j:(j + 1)], rep(row_y[k], 2), cls, ok_east)
}

# Rotated residential grid south of the river
tilt <- 18 * pi / 180
u <- seq(-2300, 2300, by = 100)
v <- seq(-900, 800, by = 120)
to_x <- function(uu, vv) 1500 + uu * cos(tilt) - vv * sin(tilt)
to_y <- function(uu, vv) 420 + uu * sin(tilt) + vv * cos(tilt)
for (vv in v) {
    cls <- if (round((vv + 900) / 120) %% 4 == 0) "tertiary" else "residential"
    for (i in seq_len(length(u) - 1)) {
        add_street(to_x(u[i:(i + 1)], vv), to_y(u[i:(i + 1)], vv), cls, ok_south)
    }
}
for (uu in u) {
    cls <- if (round((uu + 2300) / 100) %% 5 == 0) "tertiary" else "residential"
    for (i in seq_len(length(v) - 1)) {
        add_street(to_x(uu, v[i:(i + 1)]), to_y(uu, v[i:(i + 1)]), cls, ok_south)
    }
}

features <- c(areas, streets)
df <- bind_rows(lapply(seq_along(features), function(i) {
    tibble(
        !!FEATURE       := i,
        !!VERTEX        := seq_len(nrow(features[[i]])),
        !!EAST          := round(features[[i]]$x, 1),
        !!NORTH         := round(features[[i]]$y, 1),
        !!FEATURE_CLASS := features[[i]]$cls
    )
}))

# Plot: reads only df and the constants above
df <- df |> arrange(.data[[FEATURE]], .data[[VERTEX]])
areas_df <- df |>
    filter(.data[[FEATURE_CLASS]] %in% AREA_CLASSES) |>
    mutate(!!FEATURE_CLASS := factor(.data[[FEATURE_CLASS]], levels = AREA_CLASSES))
roads_df <- df |>
    filter(.data[[FEATURE_CLASS]] %in% ROAD_CLASSES) |>
    mutate(!!FEATURE_CLASS := factor(.data[[FEATURE_CLASS]], levels = ROAD_CLASSES))

x_rng <- range(df[[EAST]], na.rm = TRUE)
y_rng <- range(df[[NORTH]], na.rm = TRUE)
span  <- max(diff(x_rng), diff(y_rng))
nice  <- c(50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000)
bar_len <- max(nice[nice <= span / 3])
bar_x0 <- x_rng[1]
bar_y  <- y_rng[1] - span * 0.045
bar_h  <- span * 0.008
bar_unit <- if (bar_len >= 1000) "km" else "m"
bar_div  <- if (bar_len >= 1000) 1000 else 1

# Higher road classes are drawn later, on top of lower ones
road_layers <- lapply(rev(ROAD_CLASSES), function(cls) {
    geom_path(
        data = roads_df |> filter(.data[[FEATURE_CLASS]] == cls),
        aes(x = .data[[EAST]], y = .data[[NORTH]], group = .data[[FEATURE]],
            linewidth = .data[[FEATURE_CLASS]]),
        colour = STREET_INK, lineend = "round", linejoin = "round"
    )
})

p <- ggplot() +
    geom_polygon(
        data = areas_df,
        aes(x = .data[[EAST]], y = .data[[NORTH]], group = .data[[FEATURE]],
            fill = .data[[FEATURE_CLASS]]),
        colour = NA
    ) +
    road_layers +
    annotate("rect", xmin = bar_x0, xmax = bar_x0 + bar_len / 2,
             ymin = bar_y, ymax = bar_y + bar_h, fill = INK, colour = INK, linewidth = 0.3) +
    annotate("rect", xmin = bar_x0 + bar_len / 2, xmax = bar_x0 + bar_len,
             ymin = bar_y, ymax = bar_y + bar_h, fill = PAGE_BG, colour = INK, linewidth = 0.3) +
    annotate("text", x = bar_x0 + c(0, bar_len / 2, bar_len), y = bar_y - bar_h * 1.4,
             label = c("0", format(bar_len / 2 / bar_div), paste(bar_len / bar_div, bar_unit)),
             colour = INK_SOFT, size = 2.8, vjust = 1) +
    annotate("text", x = x_rng[2], y = bar_y - bar_h * 1.4,
             label = "Invented city · not real map data",
             colour = INK_MUTED, size = 2.6, hjust = 1, vjust = 1, fontface = "italic") +
    scale_linewidth_manual(values = ROAD_WIDTH, breaks = ROAD_CLASSES, name = "Road class",
                           labels = tools::toTitleCase) +
    scale_fill_manual(values = AREA_FILL, breaks = AREA_CLASSES, name = "Area",
                      labels = tools::toTitleCase) +
    guides(
        linewidth = guide_legend(order = 1, override.aes = list(colour = STREET_INK)),
        fill      = guide_legend(order = 2)
    ) +
    coord_equal(xlim = x_rng, ylim = c(bar_y - span * 0.035, y_rng[2]), expand = FALSE, clip = "off") +
    labs(
        title    = "map-street-network · r · ggplot2 · anyplot.ai",
        subtitle = paste("Saltmere, an invented trading town: an old market centre in a ring road,",
                         "radial main roads, a merchants' grid quarter and a river with three bridges",
                         sep = "\n")
    ) +
    theme_void(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, colour = NA),
        plot.title        = element_text(colour = INK, size = 12, face = "bold", margin = margin(b = 4)),
        plot.subtitle     = element_text(colour = INK_SOFT, size = 8, lineheight = 1.15,
                                         margin = margin(b = 8)),
        plot.margin       = margin(14, 16, 10, 16),
        plot.title.position = "plot",
        legend.position   = "right",
        legend.box        = "vertical",
        legend.box.just   = "left",
        legend.justification = c(0, 0.5),
        legend.spacing.y  = unit(10, "pt"),
        legend.background = element_rect(fill = ELEVATED_BG, colour = NA),
        legend.key        = element_rect(fill = ELEVATED_BG, colour = NA),
        legend.margin     = margin(6, 8, 6, 8),
        legend.box.spacing = unit(8, "pt"),
        legend.key.width  = unit(22, "pt"),
        legend.title      = element_text(colour = INK, size = 10),
        legend.text       = element_text(colour = INK_SOFT, size = 8)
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

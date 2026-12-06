#' anyplot.ai
#' maze-circular: Circular Maze Puzzle
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
BAND_ALT <- if (THEME == "light") "#EDEAE0" else "#242420"

# Imprint palette: position 1 marks the goal
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CENTER_R     <- 0.5   # radius of the goal chamber
ENTRY_SECTOR <- 1     # sector of the outer wall that holds the entry gap

# Columns: the wall table that the Data block builds
X_COORD <- "x"    # role: extra
Y_COORD <- "y"    # role: extra
SEGMENT <- "seg"  # role: extra

# Data: a generated maze; replace this block with your own wall table of x, y and seg
set.seed(42)
RINGS      <- 7
SECTORS    <- 12
ANGLE_STEP <- 2 * pi / SECTORS

# Iterative DFS spanning tree over the ring/sector cells: exactly one route from entry to center
arc_open    <- matrix(FALSE, nrow = RINGS - 1, ncol = SECTORS)
radial_open <- matrix(FALSE, nrow = RINGS,     ncol = SECTORS)
visited     <- matrix(FALSE, nrow = RINGS,     ncol = SECTORS)

visited[RINGS, ENTRY_SECTOR] <- TRUE
dfs_stack <- list(list(r = RINGS, s = ENTRY_SECTOR))

while (length(dfs_stack) > 0) {
    top <- dfs_stack[[length(dfs_stack)]]
    r   <- top$r
    s   <- top$s
    sl  <- if (s == 1) SECTORS else s - 1
    sr  <- if (s == SECTORS) 1 else s + 1

    cands <- character(0)
    if (r > 1     && !visited[r - 1, s]) cands <- c(cands, "in")
    if (r < RINGS && !visited[r + 1, s]) cands <- c(cands, "out")
    if (!visited[r, sl])                  cands <- c(cands, "left")
    if (!visited[r, sr])                  cands <- c(cands, "right")

    if (length(cands) == 0) {
        dfs_stack <- dfs_stack[-length(dfs_stack)]
        next
    }

    dir <- sample(cands, 1)

    if (dir == "in") {
        arc_open[r - 1, s] <- TRUE
        visited[r - 1, s]  <- TRUE
        dfs_stack <- c(dfs_stack, list(list(r = r - 1, s = s)))
    } else if (dir == "out") {
        arc_open[r, s]     <- TRUE
        visited[r + 1, s]  <- TRUE
        dfs_stack <- c(dfs_stack, list(list(r = r + 1, s = s)))
    } else if (dir == "left") {
        radial_open[r, sl] <- TRUE
        visited[r, sl]     <- TRUE
        dfs_stack <- c(dfs_stack, list(list(r = r, s = sl)))
    } else {
        radial_open[r, s]  <- TRUE
        visited[r, sr]     <- TRUE
        dfs_stack <- c(dfs_stack, list(list(r = r, s = sr)))
    }
}

center_sector <- sample(seq_len(SECTORS), 1)

# Wall segments: center boundary with the goal gap, closed ring arcs, closed radial walls
wall_parts <- list()

a0   <- (center_sector - 1) * ANGLE_STEP - pi / 2
angs <- seq(a0 + ANGLE_STEP, a0 + 2 * pi, length.out = 180)
wall_parts[[1]] <- data.frame(x = CENTER_R * cos(angs), y = CENTER_R * sin(angs))

for (r in seq_len(RINGS - 1)) {
    for (s in seq_len(SECTORS)) {
        if (!arc_open[r, s]) {
            angs <- seq((s - 1) * ANGLE_STEP, s * ANGLE_STEP, length.out = 20) - pi / 2
            wall_parts[[length(wall_parts) + 1]] <- data.frame(
                x = (CENTER_R + r) * cos(angs), y = (CENTER_R + r) * sin(angs)
            )
        }
    }
}

for (r in seq_len(RINGS)) {
    for (s in seq_len(SECTORS)) {
        if (!radial_open[r, s]) {
            angle <- s * ANGLE_STEP - pi / 2
            radii <- c(CENTER_R + r - 1, CENTER_R + r)
            wall_parts[[length(wall_parts) + 1]] <- data.frame(
                x = radii * cos(angle), y = radii * sin(angle)
            )
        }
    }
}

df <- do.call(rbind, lapply(seq_along(wall_parts), function(i) {
    data.frame(wall_parts[[i]], seg = i)
}))
names(df) <- c(X_COORD, Y_COORD, SEGMENT)

# Plot: reads only df and the constants above
OUTER_R <- CENTER_R + RINGS

# Alternating ring bands (even rings tinted) for depth
band_angs <- seq(0, 2 * pi, length.out = 120)
band_rings <- seq(2, RINGS, by = 2)
bands <- do.call(rbind, lapply(band_rings, function(r) {
    ri <- CENTER_R + r - 1
    ro <- CENTER_R + r
    data.frame(
        x    = c(ro * cos(band_angs), ri * cos(rev(band_angs))),
        y    = c(ro * sin(band_angs), ri * sin(rev(band_angs))),
        ring = r
    )
}))

# Outer boundary, heavier stroke, open at the entry sector
entry_a0   <- (ENTRY_SECTOR - 1) * ANGLE_STEP - pi / 2
outer_angs <- seq(entry_a0 + ANGLE_STEP, entry_a0 + 2 * pi, length.out = 300)
outer_wall <- data.frame(x = OUTER_R * cos(outer_angs), y = OUTER_R * sin(outer_angs))

# Goal disc at the center and START label below the entry gap
goal_r    <- CENTER_R * 0.65
goal_angs <- seq(0, 2 * pi, length.out = 80)
goal_disc <- data.frame(x = goal_r * cos(goal_angs), y = goal_r * sin(goal_angs))

entry_mid <- entry_a0 + ANGLE_STEP / 2
entry_lx  <- OUTER_R * 1.05 * cos(entry_mid)
entry_ly  <- OUTER_R * 1.05 * sin(entry_mid)

extent <- OUTER_R * 1.09

p <- ggplot() +
    geom_polygon(
        data = bands,
        aes(x = .data[[X_COORD]], y = .data[[Y_COORD]], group = ring),
        fill = BAND_ALT, color = NA
    ) +
    geom_path(
        data = df,
        aes(x = .data[[X_COORD]], y = .data[[Y_COORD]], group = .data[[SEGMENT]]),
        color = INK, linewidth = 0.9, lineend = "round"
    ) +
    geom_path(
        data = outer_wall,
        aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
        color = INK, linewidth = 1.3, lineend = "round"
    ) +
    geom_polygon(
        data = goal_disc, aes(x = .data[[X_COORD]], y = .data[[Y_COORD]]),
        fill = IMPRINT_PALETTE[1], color = NA
    ) +
    annotate("text", x = 0, y = 0,
             label = "★", color = PAGE_BG, size = 2.5) +
    annotate("text", x = entry_lx, y = entry_ly,
             label = "START", color = INK_SOFT, size = 2.6,
             fontface = "bold", hjust = 0.5, vjust = 0.5) +
    coord_equal(
        xlim = c(-extent, extent),
        ylim = c(-extent, extent),
        expand = FALSE
    ) +
    labs(
        title   = "maze-circular · r · ggplot2 · anyplot.ai",
        caption = sprintf("rings: %d · sectors: %d · medium difficulty", RINGS, SECTORS)
    ) +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title = element_text(
            color = INK, size = 12, hjust = 0.5,
            margin = ggplot2::margin(t = 6, b = 2)
        ),
        plot.caption = element_text(
            color = INK_SOFT, size = 7, hjust = 0.5,
            margin = ggplot2::margin(t = 2, b = 4)
        ),
        plot.margin = ggplot2::margin(4, 4, 4, 4)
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

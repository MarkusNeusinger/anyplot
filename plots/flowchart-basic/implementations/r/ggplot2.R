#' anyplot.ai
#' flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)
library(systemfonts)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
STEP_TYPES <- c("start", "process", "decision", "end")
TERMINAL_TYPES <- c("start", "end")  # drawn as a stadium
DECISION_TYPE <- "decision"          # drawn as a diamond
TYPE_COLORS <- setNames(IMPRINT_PALETTE[seq_along(STEP_TYPES)], STEP_TYPES)
FONT_PT <- 10            # layout font size; the drawing is scaled to the canvas afterwards
LINE_PT <- FONT_PT * 1.2 # height of one text line

# Split a label into at most two lines of balanced length
wrap2 <- function(s) {
    words <- strsplit(s, " ")[[1]]
    if (nchar(s) <= 14 || length(words) < 2) return(s)
    cut <- which.min(abs(cumsum(nchar(words) + 1) - nchar(s) / 2))
    cut <- min(cut, length(words) - 1)
    paste(paste(words[1:cut], collapse = " "), paste(words[-(1:cut)], collapse = " "), sep = "\n")
}

# Outline of a stadium, rectangle or diamond centred at (cx, cy)
shape_outline <- function(type, cx, cy, w, h) {
    if (type %in% TERMINAL_TYPES) {
        r <- h / 2
        a <- seq(-pi / 2, pi / 2, length.out = 40)
        x <- c(cx + w / 2 - r + r * cos(a), cx - w / 2 + r - r * cos(a))
        y <- c(cy + r * sin(a), cy - r * sin(a))
    } else if (type == DECISION_TYPE) {
        x <- c(cx, cx + w / 2, cx, cx - w / 2)
        y <- c(cy + h / 2, cy, cy - h / 2, cy)
    } else {
        x <- c(cx - w / 2, cx + w / 2, cx + w / 2, cx - w / 2)
        y <- c(cy + h / 2, cy + h / 2, cy - h / 2, cy - h / 2)
    }
    tibble(x = x, y = y)
}

# Columns: set these to your table's column names
STEP_ID    <- "step_id"     # role: step_id
LABEL      <- "label"       # role: label
STEP_TYPE  <- "step_type"   # role: step_type
NEXT_STEP  <- "next_step"   # role: next_step
EXIT_LABEL <- "exit_label"  # role: exit_label
ROW        <- "row"         # role: row
COLUMN     <- "column"      # role: column

# Data: replace this block with your own table, for example df <- read.csv("flow.csv")
df <- tibble(
    !!STEP_ID := c("S1", "S2", "S3", "S3", "S4", "S5", "S5", "S6", "S7", "S7",
                   "S8", "S9", "S10", "S11", "S12"),
    !!LABEL := c("Buoy reading received", "Check the time stamp",
                 "Time stamp valid?", "Time stamp valid?",
                 "Compare with nearby buoys", "Wave height plausible?",
                 "Wave height plausible?", "Store in the archive",
                 "Upload complete?", "Upload complete?", "Reading published",
                 "Restore time from the log", "Flag as suspect",
                 "Send to the forecaster", "Reading discarded"),
    !!STEP_TYPE := c("start", "process", "decision", "decision", "process",
                     "decision", "decision", "process", "decision", "decision",
                     "end", "process", "process", "process", "end"),
    !!NEXT_STEP := c("S2", "S3", "S4", "S9", "S5", "S6", "S10", "S7", "S8", "S6",
                     NA, "S4", "S11", "S12", NA),
    !!EXIT_LABEL := c(NA, NA, "yes", "no", NA, "yes", "no", NA, "yes", "no",
                      NA, NA, NA, NA, NA),
    !!ROW := c(1, 2, 3, 3, 4, 5, 5, 6, 7, 7, 8, 3, 5, 6, 7),
    !!COLUMN := c(2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 1, 1, 1)
)

# Plot: reads only df and the constants above
steps <- df |>
    distinct(.data[[STEP_ID]], .keep_all = TRUE) |>
    filter(!is.na(.data[[ROW]]), !is.na(.data[[COLUMN]])) |>
    mutate(
        id = .data[[STEP_ID]],
        type = .data[[STEP_TYPE]],
        text = vapply(as.character(.data[[LABEL]]), wrap2, character(1)),
        n_lines = lengths(strsplit(text, "\n")),
        text_w = vapply(strsplit(text, "\n"), \(l) max(string_width(l, size = FONT_PT, res = 72)), numeric(1)),
        text_h = n_lines * LINE_PT,
        r = match(.data[[ROW]], sort(unique(.data[[ROW]]))),
        c = match(.data[[COLUMN]], sort(unique(.data[[COLUMN]])))
    )

# One size per step type, large enough for the longest text of that type
sizes <- steps |>
    group_by(type) |>
    summarise(tw = max(text_w), th = max(text_h)) |>
    mutate(
        h = if_else(type == DECISION_TYPE, 1.75 * th + FONT_PT * 0.6, th + FONT_PT * 1.1),
        w = case_when(
            type == DECISION_TYPE ~ tw / (1 - th / h) + FONT_PT * 1.2,
            type %in% TERMINAL_TYPES ~ tw + h + FONT_PT * 0.4,
            .default = tw + FONT_PT * 2
        )
    )
steps <- steps |> left_join(sizes |> select(type, w, h), by = "type")

col_pitch <- max(steps$w) + FONT_PT * 4
row_pitch <- max(steps$h) + FONT_PT * 2.2
steps <- steps |> mutate(cx = c * col_pitch, cy = -r * row_pitch)

shapes <- bind_rows(lapply(seq_len(nrow(steps)), \(i) {
    s <- steps[i, ]
    shape_outline(s$type, s$cx, s$cy, s$w, s$h) |> mutate(id = s$id, type = s$type)
}))

# Arrows in horizontal and vertical pieces, from border to border
edges <- df |>
    filter(.data[[STEP_ID]] %in% steps$id, .data[[NEXT_STEP]] %in% steps$id) |>
    transmute(from = .data[[STEP_ID]], to = .data[[NEXT_STEP]], answer = .data[[EXIT_LABEL]])
edge_paths <- bind_rows(tibble(edge = integer(), x = numeric(), y = numeric(), answer = character()),
                        lapply(seq_len(nrow(edges)), \(i) {
    s <- steps[match(edges$from[i], steps$id), ]
    t <- steps[match(edges$to[i], steps$id), ]
    dc <- sign(t$c - s$c)
    if (dc == 0 && t$r > s$r) {
        x <- c(s$cx, t$cx)
        y <- c(s$cy - s$h / 2, t$cy + t$h / 2)
    } else if (dc == 0) {
        track <- s$cx + col_pitch / 2
        x <- c(s$cx + s$w / 2, track, track, t$cx + t$w / 2)
        y <- c(s$cy, s$cy, t$cy, t$cy)
    } else if (t$r == s$r) {
        x <- c(s$cx + dc * s$w / 2, t$cx - dc * t$w / 2)
        y <- c(s$cy, t$cy)
    } else if (t$r > s$r && s$type == DECISION_TYPE) {
        x <- c(s$cx + dc * s$w / 2, t$cx, t$cx)
        y <- c(s$cy, s$cy, t$cy + t$h / 2)
    } else if (t$r > s$r) {
        x <- c(s$cx, s$cx, t$cx - dc * t$w / 2)
        y <- c(s$cy - s$h / 2, t$cy, t$cy)
    } else {
        x <- c(s$cx + dc * s$w / 2, t$cx, t$cx)
        y <- c(s$cy, s$cy, t$cy - t$h / 2)
    }
    tibble(edge = i, x = x, y = y, answer = as.character(edges$answer[i]))
}))

# Each answer stands beside the corner its arrow leaves
gap <- FONT_PT * 0.45
answers <- edge_paths |>
    group_by(edge) |>
    summarise(x0 = x[1], y0 = y[1], x1 = x[2], y1 = y[2], answer = first(answer)) |>
    filter(!is.na(answer)) |>
    mutate(
        down = abs(x1 - x0) < 1e-6,
        lx = if_else(down, x0 + gap, x0 + sign(x1 - x0) * gap),
        ly = if_else(down, y0 - gap, y0 + gap),
        hjust = if_else(down | x1 > x0, 0, 1),
        vjust = if_else(down, 1, 0)
    )

# Scale the drawing to the canvas: text size follows the same factor
x_range <- range(shapes$x, edge_paths$x) + c(-1, 1) * FONT_PT
y_range <- range(shapes$y, edge_paths$y) + c(-1, 1) * FONT_PT
fit <- min(400 / diff(x_range), 372 / diff(y_range))
text_pt <- min(FONT_PT * fit, 12)

title <- "Wave Buoy Reading Check · flowchart-basic · r · ggplot2 · anyplot.ai"
title_pt <- round(12 * min(1, 67 / nchar(title)))

p <- ggplot() +
    geom_polygon(
        data = shapes, aes(x = x, y = y, group = id, fill = type, color = type),
        linewidth = 0.7
    ) +
    geom_path(
        data = edge_paths, aes(x = x, y = y, group = edge),
        color = INK_SOFT, linewidth = 0.55, linejoin = "mitre",
        arrow = arrow(length = unit(text_pt * 0.55, "pt"), type = "closed", angle = 22)
    ) +
    geom_text(
        data = steps, aes(x = cx, y = cy, label = text),
        color = INK, size = text_pt / .pt, lineheight = 0.95
    ) +
    geom_text(
        data = answers, aes(x = lx, y = ly, label = answer, hjust = hjust, vjust = vjust),
        color = INK_SOFT, size = text_pt * 0.92 / .pt, fontface = "italic"
    ) +
    scale_fill_manual(values = alpha(TYPE_COLORS, 0.22), na.value = alpha(IMPRINT_PALETTE[5], 0.22), guide = "none") +
    scale_color_manual(values = TYPE_COLORS, na.value = IMPRINT_PALETTE[5], guide = "none") +
    coord_fixed(xlim = x_range, ylim = y_range, expand = FALSE) +
    labs(title = title) +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title = element_text(color = INK, size = title_pt, hjust = 0.5, margin = margin(b = 8)),
        plot.margin = margin(14, 14, 14, 14)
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

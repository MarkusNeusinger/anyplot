#' anyplot.ai
#' dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME     <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG   <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK       <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT  <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants: semantic exception of the Imprint palette. Sentiment maps to
# positive / negative / neutral rather than to ordinal position; any other
# category falls back to its Imprint position.
REMAINDER <- "Other" # label of dots that belong to no listed category
SEMANTIC <- c(Agree = IMPRINT_PALETTE[1], Disagree = IMPRINT_PALETTE[5], Undecided = INK_MUTED)

# Columns: set these to your table's column names
CATEGORY <- "Response"         # role: category
COUNT    <- "Respondents"      # role: count
TOTAL    <- "Survey size"      # role: total

# Data: replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
# "47 out of 100 respondents agreed" — one row per category.
df <- tibble::tibble(
    !!CATEGORY := c("Agree", "Disagree", "Undecided"),
    !!COUNT    := c(47, 33, 20),
    !!TOTAL    := 100
)

# Plot: reads only df and the constants above
df <- df[!is.na(df[[COUNT]]), ]
df[[COUNT]] <- round(df[[COUNT]])
categories <- factor(df[[CATEGORY]], levels = unique(df[[CATEGORY]]))
total <- max(round(df[[TOTAL]][1]), sum(df[[COUNT]]))

# Grid matches the total: as square as possible, filled left to right, top to bottom
n_cols <- ceiling(sqrt(total))
n_rows <- ceiling(total / n_cols)

# Dots beyond the listed counts form a neutral remainder
remainder <- total - sum(df[[COUNT]])
dot_category <- c(as.character(categories)[rep(seq_along(categories), times = df[[COUNT]])],
                  rep(REMAINDER, remainder))
dot_levels <- c(levels(categories), if (remainder > 0) REMAINDER)

index <- seq_len(total)
dots <- tibble::tibble(
    col      = ((index - 1) %% n_cols) + 1,
    row      = n_rows - ((index - 1) %/% n_cols),
    category = factor(dot_category, levels = dot_levels)
)

cat_colors <- vapply(seq_along(dot_levels), function(i) {
    lv <- dot_levels[i]
    if (lv %in% names(SEMANTIC)) SEMANTIC[[lv]] else if (lv == REMAINDER) INK_MUTED else IMPRINT_PALETTE[i]
}, character(1))
names(cat_colors) <- dot_levels

# Manual legend in the same coordinate space as the grid: the automatic legend
# competes with coord_fixed() for width and overflows the fixed canvas.
legend_x_swatch <- n_cols + 1.6
legend_x_label  <- legend_x_swatch + 1.0
legend_x_max    <- legend_x_label + 5.8
legend_header_y <- n_rows - 1

legend_df <- tibble::tibble(
    category = factor(levels(categories), levels = dot_levels),
    y        = legend_header_y - 2 * seq_along(levels(categories)),
    label    = sprintf("%s — %d", levels(categories),
                       as.integer(tapply(df[[COUNT]], categories, sum)))
)

title <- "Customer Satisfaction Survey · dot-matrix-proportional · r · ggplot2 · anyplot.ai"
title_fontsize <- max(round(12 * min(1, 67 / nchar(title))), 8)

p <- ggplot() +
    geom_point(
        data = dots, aes(x = col, y = row, color = category),
        size = 8, shape = 16
    ) +
    geom_point(
        data = legend_df, aes(x = legend_x_swatch, y = y, color = category),
        size = 8, shape = 16
    ) +
    geom_text(
        data = legend_df,
        aes(x = legend_x_label, y = y, label = label),
        hjust = 0, size = 4.8, color = INK_SOFT
    ) +
    annotate(
        "text",
        x = legend_x_swatch, y = legend_header_y,
        label = sprintf("Responses (n = %d)", total),
        hjust = 0, size = 4.8, color = INK, fontface = "bold"
    ) +
    scale_color_manual(values = cat_colors, guide = "none") +
    coord_fixed(
        ratio = 1,
        xlim = c(0.3, legend_x_max),
        ylim = c(0.3, n_rows + 0.7),
        expand = FALSE
    ) +
    labs(title = title) +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title = element_text(
            color = INK,
            size = title_fontsize,
            hjust = 0.5,
            margin = margin(b = 16)
        ),
        plot.margin = margin(t = 20, r = 20, b = 20, l = 20)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot = p,
    device = ragg::agg_png,
    width = 8,
    height = 4.5,
    units = "in",
    dpi = 400
)

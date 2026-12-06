#' anyplot.ai
#' burndown-sprint: Agile Sprint Burndown Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-14

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73",  # 1 — brand green (actual burndown)
    "#C475FD",  # 2 — lavender
    "#4467A3",  # 3 — blue (ideal line)
    "#BD8233",  # 4 — ochre
    "#AE3030",  # 5 — matte red
    "#2ABCCD",  # 6 — cyan
    "#954477",  # 7 — rose
    "#99B314"   # 8 — lime
)

ANYPLOT_AMBER <- "#DDCC77"  # scope-change marker (warning/caution)

# Columns: set these to your table's column names
DAY    <- "Sprint day"  # role: day
ACTUAL <- "Actual"      # role: remaining
IDEAL  <- "Ideal"       # role: ideal

# Data: replace this block with your own table, for example df <- read.csv("sprint.csv", check.names = FALSE)
# 10 working days, 52 story points committed, +8 points of scope added on day 4
set.seed(42)
sprint_days <- 1:10
df <- tibble::tibble(
    !!DAY    := sprint_days,
    !!ACTUAL := c(52, 47, 43, 40, 56, 50, 44, 35, 22, 0),
    !!IDEAL  := seq(52, 0, length.out = length(sprint_days))
)

# Plot: reads only df and the constants above
y_max          <- max(df[[ACTUAL]], df[[IDEAL]], na.rm = TRUE)
scope_change_x <- df[[DAY]][which(diff(df[[ACTUAL]]) > 0)[1]] + 0.5  # between the day before and after the jump
weekend_xmin   <- median(df[[DAY]]) # band between the two working weeks

plot_title  <- "burndown-sprint · r · ggplot2 · anyplot.ai"
title_size  <- max(8, round(12 * 67 / nchar(plot_title)))

p <- ggplot(df, aes(x = .data[[DAY]])) +

    # Weekend shading band (between working week 1 and 2)
    annotate(
        "rect",
        xmin = weekend_xmin, xmax = weekend_xmin + 1,
        ymin = -Inf, ymax = Inf,
        fill = INK_SOFT, alpha = 0.08
    ) +

    # Ideal burndown line (dashed, blue) — mapped for legend
    geom_line(
        aes(y = .data[[IDEAL]], color = IDEAL, linetype = IDEAL),
        linewidth = 0.9
    ) +

    # Actual remaining work as step series — mapped for legend
    geom_step(
        aes(y = .data[[ACTUAL]], color = ACTUAL, linetype = ACTUAL),
        linewidth = 1.2
    ) +

    # Points on actual line for daily readings
    geom_point(
        aes(y = .data[[ACTUAL]], color = ACTUAL),
        size = 3.0, shape = 16, show.legend = FALSE
    ) +

    # Scope change marker — vertical dotted line in amber
    geom_vline(
        xintercept = scope_change_x,
        color      = ANYPLOT_AMBER,
        linewidth  = 0.8,
        linetype   = "dotted"
    ) +

    # Scope change annotation label
    annotate(
        "text",
        x        = scope_change_x - 0.12,
        y        = y_max * 0.96,
        label    = "+8 pts\nscope added",
        color    = ANYPLOT_AMBER,
        size     = 2.8,
        hjust    = 1,
        fontface = "bold"
    ) +

    # Weekend annotation
    annotate(
        "text",
        x     = weekend_xmin + 0.25,
        y     = y_max * 0.2,
        label = "weekend",
        color = INK_MUTED,
        size  = 2.8,
        angle = 90
    ) +

    # Native legend via color + linetype aesthetic mappings
    scale_color_manual(
        values = setNames(c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[3]), c(ACTUAL, IDEAL)),
        name   = NULL,
        breaks = c(ACTUAL, IDEAL),
        guide  = guide_legend(
            override.aes = list(
                linetype  = c("solid", "dashed"),
                linewidth = c(1.2, 0.9),
                shape     = c(16, NA)
            )
        )
    ) +
    scale_linetype_manual(
        values = setNames(c("solid", "dashed"), c(ACTUAL, IDEAL)),
        name   = NULL,
        guide  = guide_none()
    ) +

    # Axes
    scale_x_continuous(
        breaks = df[[DAY]],
        labels = paste0("Day ", df[[DAY]]),
        expand = expansion(mult = c(0.03, 0.05))
    ) +
    scale_y_continuous(
        limits = c(0, y_max * 1.1),
        expand = expansion(mult = c(0.02, 0.04))
    ) +

    labs(
        title = plot_title,
        x     = "Sprint Day",
        y     = "Remaining Story Points"
    ) +

    theme_minimal(base_size = 8) +
    theme(
        plot.background      = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background     = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major     = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor     = element_blank(),
        panel.border         = element_blank(),
        axis.line            = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.ticks           = element_line(color = INK_SOFT, linewidth = 0.3),
        axis.title           = element_text(color = INK,      size = 10),
        axis.text            = element_text(color = INK_SOFT, size = 8),
        axis.text.x          = element_text(angle = 30, hjust = 1),
        plot.title           = element_text(color = INK, size = title_size,
                                            margin = margin(b = 10)),
        plot.margin          = margin(20, 20, 15, 15),
        legend.position        = "inside",
        legend.position.inside = c(0.98, 0.98),
        legend.justification   = c(1, 1),
        legend.background    = element_rect(fill = PAGE_BG, color = NA),
        legend.key           = element_rect(fill = PAGE_BG, color = NA),
        legend.text          = element_text(color = INK_SOFT, size = 8),
        legend.key.width     = unit(2, "lines"),
        legend.margin        = margin(2, 4, 2, 4)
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

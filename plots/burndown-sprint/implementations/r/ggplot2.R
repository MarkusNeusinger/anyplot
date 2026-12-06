#' anyplot.ai
#' burndown-sprint: Agile Sprint Burndown Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
DAY    <- "Sprint day"    # role: day
ACTUAL <- "Actual"        # role: remaining
IDEAL  <- "Ideal"         # role: ideal
SCOPE  <- "Scope change"  # role: scope_change

# Data: replace this block with your own table, for example df <- read.csv("sprint.csv", check.names = FALSE)
# 12 calendar days (Monday start, weekend on days 6-7), 52 story points committed, +8 points of scope added on day 4
sprint_days <- 1:12
df <- tibble::tibble(
    !!DAY    := sprint_days,
    !!ACTUAL := c(52, 47, 43, 48, 44, 44, 44, 38, 31, 24, 12, 0),
    !!IDEAL  := seq(52, 0, length.out = length(sprint_days)),
    !!SCOPE  := c(0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0)
)

# Plot: reads only df and the constants above
y_max <- max(df[[ACTUAL]], df[[IDEAL]], na.rm = TRUE)

# Scope change: the day the total scope shifts, which is also where the actual series jumps
scope_rows <- which(df[[SCOPE]] != 0)
scope_x    <- df[[DAY]][scope_rows[1]]
scope_lbl  <- sprintf("%+d pts\nscope added", as.integer(df[[SCOPE]][scope_rows[1]]))

# Non-working days: the days on which the actual series does not move (weekend)
weekend_run <- rle(c(FALSE, diff(df[[ACTUAL]]) == 0))
weekend_end <- cumsum(weekend_run$lengths)[weekend_run$values]
weekend_beg <- weekend_end - weekend_run$lengths[weekend_run$values] + 1
weekends    <- data.frame(xmin = df[[DAY]][weekend_beg] - 0.5, xmax = df[[DAY]][weekend_end] + 0.5)

# Ahead/behind: fill between the step series and the ideal line (above the ideal = behind schedule)
x_fine <- seq(min(df[[DAY]], na.rm = TRUE), max(df[[DAY]], na.rm = TRUE), length.out = 1101)
gap <- data.frame(
    x      = x_fine,
    actual = approx(df[[DAY]], df[[ACTUAL]], xout = x_fine, method = "constant", f = 0)$y,
    ideal  = approx(df[[DAY]], df[[IDEAL]],  xout = x_fine)$y
)
gap$behind_hi <- pmax(gap$actual, gap$ideal)
gap$ahead_lo  <- pmin(gap$actual, gap$ideal)

plot_title  <- "burndown-sprint · r · ggplot2 · anyplot.ai"
title_size  <- max(8, round(12 * 67 / nchar(plot_title)))

p <- ggplot(df, aes(x = .data[[DAY]])) +

    # Weekend shading band over the flat stretch of the actual series
    geom_rect(
        data = weekends, inherit.aes = FALSE,
        aes(xmin = xmin, xmax = xmax, ymin = -Inf, ymax = Inf),
        fill = INK_SOFT, alpha = 0.10
    ) +

    # Behind schedule: actual above the ideal line (matte red); ahead: below it (brand green)
    geom_ribbon(
        data = gap, inherit.aes = FALSE,
        aes(x = x, ymin = ideal, ymax = behind_hi),
        fill = IMPRINT_PALETTE[5], alpha = 0.22
    ) +
    geom_ribbon(
        data = gap, inherit.aes = FALSE,
        aes(x = x, ymin = ahead_lo, ymax = ideal),
        fill = IMPRINT_PALETTE[1], alpha = 0.22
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
        xintercept = scope_x,
        color      = ANYPLOT_AMBER,
        linewidth  = 0.8,
        linetype   = "dotted"
    ) +

    # Scope change annotation label (ink for contrast; the amber stays on the line)
    annotate(
        "text",
        x        = scope_x - 0.12,
        y        = y_max * 0.96,
        label    = scope_lbl,
        color    = INK,
        size     = 2.8,
        hjust    = 1,
        fontface = "bold"
    ) +

    # Weekend annotation
    annotate(
        "text",
        x     = (weekends$xmin + weekends$xmax) / 2,
        y     = y_max * 0.2,
        label = "weekend",
        color = INK_SOFT,
        size  = 2.8,
        angle = 90
    ) +

    # Ahead/behind reading
    annotate(
        "text",
        x        = min(df[[DAY]]) + 0.73 * diff(range(df[[DAY]])),
        y        = y_max * 0.40,
        label    = "behind schedule\n(above ideal)",
        color    = INK,
        size     = 2.8,
        fontface = "bold"
    ) +
    annotate(
        "text",
        x     = min(df[[DAY]]) + 0.2,
        y     = y_max * 0.10,
        label = "below ideal =\nahead of schedule",
        color = INK_SOFT,
        size  = 2.8,
        hjust = 0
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

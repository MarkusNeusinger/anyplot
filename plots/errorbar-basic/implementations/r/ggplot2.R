#' anyplot.ai
#' errorbar-basic: Basic Error Bar Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-30

library(ggplot2)
library(ragg)

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

IMPRINT_PALETTE <- c(
    "#009E73",  # 1 — brand green (first series)
    "#C475FD",  # 2 — lavender
    "#4467A3",  # 3 — blue
    "#BD8233",  # 4 — ochre
    "#AE3030",  # 5 — matte red
    "#2ABCCD",  # 6 — cyan
    "#954477",  # 7 — rose
    "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
TEMPERATURE <- "Temperature"                  # role: x
ACTIVITY    <- "Enzyme Activity (μmol / min)" # role: y
SD          <- "SD"                           # role: error

# Data: enzyme activity across temperature conditions (mean ± 1 SD, n = 12 replicates)
# replace this block with your own table, for example df <- read.csv("activity.csv", check.names = FALSE)
df <- tibble::tibble(
    !!TEMPERATURE := c("20°C", "25°C", "30°C", "35°C", "40°C", "45°C", "50°C"),
    !!ACTIVITY    := c(12.4, 18.7, 27.3, 35.6, 28.4, 19.1, 8.3),
    !!SD          := c(1.8,  2.1,  2.9,  3.2,  2.7,  1.9,  1.4)
)

# Plot: reads only df and the constants above
df[[TEMPERATURE]] <- factor(df[[TEMPERATURE]], levels = unique(df[[TEMPERATURE]]))
p <- ggplot(df, aes(x = .data[[TEMPERATURE]], y = .data[[ACTIVITY]])) +
    geom_errorbar(
        aes(ymin = .data[[ACTIVITY]] - .data[[SD]], ymax = .data[[ACTIVITY]] + .data[[SD]]),
        width     = 0.22,
        linewidth = 1.0,
        color     = IMPRINT_PALETTE[1]
    ) +
    geom_point(
        size  = 3.5,
        color = IMPRINT_PALETTE[1]
    ) +
    scale_y_continuous(expand = expansion(mult = c(0.05, 0.08))) +
    labs(
        x       = TEMPERATURE,
        y       = ACTIVITY,
        title   = "errorbar-basic · r · ggplot2 · anyplot.ai",
        caption = "Error bars: ±1 SD  (n = 12 replicates per condition)"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.border       = element_blank(),
        panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        axis.line          = element_line(color = INK_SOFT, linewidth = 0.5),
        axis.title         = element_text(color = INK,      size = 10),
        axis.text          = element_text(color = INK_SOFT, size = 8),
        plot.title         = element_text(color = INK,      size = 12),
        plot.caption       = element_text(color = INK_SOFT, size = 7,  hjust = 0),
        plot.margin        = margin(20, 24, 16, 20)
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

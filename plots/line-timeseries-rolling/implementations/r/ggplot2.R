#' anyplot.ai
#' line-timeseries-rolling: Time Series with Rolling Average Overlay
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID       <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone
GRID_MINOR <- alpha(INK, 0.05)  # INK at 5 %

# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
DATE       <- "Date"                # role: date
VALUE      <- "Daily App Engagement Score (0-100)"    # role: value
ROLLING    <- "Rolling Average"     # role: rolling_avg
WINDOW     <- 14                    # rolling window, in observations

# Data: replace this block with your own table, for example df <- read.csv("scores.csv", check.names = FALSE)
set.seed(42)
n_days <- 180
engagement_score <- 62 + seq(0, 12, length.out = n_days) +
    8 * sin(seq(0, 4 * pi, length.out = n_days)) +
    rnorm(n_days, mean = 0, sd = 4)
df <- tibble::tibble(
    !!DATE  := seq(as.Date("2025-01-01"), by = "day", length.out = n_days),
    !!VALUE := engagement_score
)
df[[ROLLING]] <- as.numeric(stats::filter(df[[VALUE]], rep(1 / WINDOW, WINDOW), sides = 1))

# Plot: reads only df and the constants above
RAW_LABEL     <- "Raw Data"
ROLLING_LABEL <- sprintf("Rolling Average (%d-day)", WINDOW)
rolling_df <- df |> filter(!is.na(.data[[ROLLING]]))
peak_row   <- rolling_df |> slice_max(.data[[ROLLING]], n = 1)

title_text <- sprintf(
    "%d-Day Rolling Average · line-timeseries-rolling · r · ggplot2 · anyplot.ai",
    WINDOW
)
title_fontsize <- round(12 * min(1.0, 67 / nchar(title_text)))

p <- ggplot(df, aes(x = .data[[DATE]])) +
    geom_line(aes(y = .data[[VALUE]], color = RAW_LABEL), linewidth = 0.5, alpha = 0.7) +
    geom_line(
        data = rolling_df,
        aes(y = .data[[ROLLING]], color = ROLLING_LABEL),
        linewidth = 1.4
    ) +
    geom_point(data = peak_row, aes(y = .data[[ROLLING]]), color = IMPRINT_PALETTE[2], size = 2.2) +
    annotate(
        "text",
        x = peak_row[[DATE]], y = peak_row[[ROLLING]],
        label = sprintf("Peak: %.1f", peak_row[[ROLLING]]),
        color = INK, size = 3, vjust = -1.2, fontface = "bold"
    ) +
    scale_color_manual(
        values = IMPRINT_PALETTE,
        breaks = c(RAW_LABEL, ROLLING_LABEL),
        name = NULL
    ) +
    scale_x_date(date_labels = "%b %Y", date_breaks = "1 month") +
    labs(title = title_text, x = DATE, y = VALUE) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor  = element_line(color = GRID_MINOR, linewidth = 0.2),
        axis.title        = element_text(color = INK, size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        axis.text.x       = element_text(angle = 30, hjust = 1, vjust = 1),
        axis.line         = element_blank(),
        axis.ticks        = element_line(color = INK_SOFT),
        plot.title        = element_text(color = INK, size = title_fontsize),
        legend.position   = "top",
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.background = element_rect(fill = PAGE_BG, color = NA),
        legend.key        = element_rect(fill = PAGE_BG, color = NA)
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

#' anyplot.ai
#' bar-pareto: Pareto Chart with Cumulative Line
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
ANYPLOT_AMBER <- "#DDCC77"

# Columns: set these to your table's column names
CATEGORY <- "Defect category"  # role: category
COUNT    <- "Defect count"     # role: count

# Constants
PARETO_SHARE <- 0.8  # reference line at the 80/20 threshold

# Data
# Manufacturing defect data: two root causes dominate (Pareto principle)
# Replace this block with your own table, for example df <- read.csv("defects.csv", check.names = FALSE)
df <- tibble::tibble(
    !!CATEGORY := c(
        "Surface Scratches", "Misalignment", "Paint Defects",
        "Weld Flaws", "Assembly Gaps", "Contamination",
        "Thread Damage", "Other"
    ),
    !!COUNT := c(500, 300, 80, 55, 30, 18, 10, 7)
)

# Plot
plot_title <- "Manufacturing Defects · bar-pareto · r · ggplot2 · anyplot.ai"

# Sort descending and compute cumulative sums
df <- df |>
    arrange(desc(.data[[COUNT]])) |>
    mutate(
        cum_count = cumsum(coalesce(.data[[COUNT]], 0)),
        !!CATEGORY := factor(.data[[CATEGORY]], levels = unique(.data[[CATEGORY]]))
    )

total_count     <- sum(df[[COUNT]], na.rm = TRUE)
threshold_count <- PARETO_SHARE * total_count
n_vital         <- which(df$cum_count >= threshold_count)[1]
vital_pct       <- round(df$cum_count[n_vital] / total_count * 100)

# Headroom above the 100% level so the last marker is drawn whole
y_max      <- total_count * 1.08
y_breaks   <- pretty(c(0, total_count), n = 4)
below_brk  <- y_breaks[y_breaks < threshold_count]
# Label sits midway between the two gridlines under the threshold
label_y    <- mean(tail(below_brk, 2))

p <- ggplot(df, aes(x = .data[[CATEGORY]])) +

    # Bars (primary axis: raw counts, fill-mapped for legend)
    geom_col(
        aes(y = .data[[COUNT]], fill = COUNT),
        width = 0.7,
        alpha = 0.92
    ) +

    # 80% Pareto threshold reference line (color-mapped for legend)
    geom_hline(
        aes(yintercept = threshold_count, color = "80% threshold"),
        linewidth = 0.85,
        linetype  = "dashed"
    ) +

    # Cumulative percentage line (color-mapped for legend)
    geom_line(
        aes(y = cum_count, group = 1, color = "Cumulative %"),
        linewidth = 1.3
    ) +

    # Markers at center-top of each bar
    geom_point(
        aes(y = cum_count, color = "Cumulative %"),
        size  = 3.5,
        shape = 19
    ) +

    # Annotation: highlight where cumulative % crosses 80%
    annotate(
        "text",
        x     = n_vital + 0.5,
        y     = label_y,
        label = sprintf("Top %d → %d%% of defects", n_vital, vital_pct),
        color = INK_SOFT,
        size  = 3.1,
        hjust = 0
    ) +

    # Dual y-axis: primary = count, secondary = cumulative %
    scale_y_continuous(
        name     = COUNT,
        limits   = c(0, y_max),
        breaks   = y_breaks,
        expand   = expansion(mult = c(0, 0)),
        labels   = scales::comma,
        sec.axis = sec_axis(
            ~ . / total_count * 100,
            name   = "Cumulative percentage (%)",
            breaks = seq(0, 100, 20),
            labels = function(x) paste0(x, "%")
        )
    ) +

    scale_x_discrete(expand = expansion(add = c(0.6, 0.6))) +

    # Legend: fill scale for bars
    scale_fill_manual(
        name   = NULL,
        values = setNames(IMPRINT_PALETTE[1], COUNT)
    ) +

    # Legend: color scale for line and reference
    scale_color_manual(
        name   = NULL,
        values = c(
            "Cumulative %"  = IMPRINT_PALETTE[3],
            "80% threshold" = ANYPLOT_AMBER
        ),
        breaks = c("Cumulative %", "80% threshold"),
        guide = guide_legend(
            override.aes = list(
                linetype  = c("solid", "dashed"),
                shape     = c(16, NA),
                linewidth = c(1.3, 0.85)
            )
        )
    ) +

    labs(
        x     = CATEGORY,
        title = plot_title
    ) +

    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        # L-frame: bottom and left axis lines only (remove full box border)
        panel.border       = element_blank(),
        axis.line.x.bottom = element_line(color = INK_SOFT, linewidth = 0.4),
        axis.line.y.left   = element_line(color = INK_SOFT, linewidth = 0.4),
        panel.grid.major.y = element_line(
            color     = adjustcolor(INK, alpha.f = 0.12),
            linewidth = 0.35
        ),
        panel.grid.major.x = element_blank(),
        panel.grid.minor   = element_blank(),
        axis.title.x       = element_text(color = INK,                size = 10),
        axis.title.y.left  = element_text(color = INK,                size = 10),
        axis.title.y.right = element_text(color = IMPRINT_PALETTE[3], size = 10),
        axis.text.x        = element_text(color = INK_SOFT, size = 7.5, angle = 32, hjust = 1),
        axis.text.y.left   = element_text(color = INK_SOFT,           size = 8),
        # Use INK_SOFT for right-axis ticks in dark mode (better contrast vs. #1A1A17)
        axis.text.y.right  = element_text(
            color = if (THEME == "dark") INK_SOFT else IMPRINT_PALETTE[3],
            size  = 8
        ),
        axis.ticks         = element_line(color = INK_SOFT, linewidth = 0.3),
        plot.title         = element_text(color = INK, size = 12, face = "bold",
                                          margin = margin(b = 8)),
        plot.margin        = margin(t = 15, r = 15, b = 10, l = 10, unit = "pt"),
        legend.position    = "bottom",
        legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text        = element_text(color = INK_SOFT, size = 8),
        legend.key         = element_rect(fill = NA, color = NA),
        legend.key.size    = unit(1, "lines"),
        legend.key.width   = unit(3, "lines"),
        legend.box         = "horizontal",
        legend.margin      = margin(t = 2, b = 4, l = 4, r = 4)
    )

# --- Save ---
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)

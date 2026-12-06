#' anyplot.ai
#' raincloud-basic: Basic Raincloud Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-27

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
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
CONDITION <- "Condition"      # role: category
RT        <- "Reaction time"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("reaction_times.csv", check.names = FALSE)
# Psychology reaction-time experiment across three sleep conditions. The
# Sleep-deprived group is bimodal: a fast subgroup that stayed alert and a slow
# subgroup whose responses degraded, the structure a box plot alone would hide.
set.seed(42)
groups <- c("Control", "Sleep-deprived", "Caffeinated")
n_per  <- 140
n_fast <- round(n_per * 0.55)
df <- tibble::tibble(
    !!CONDITION := rep(groups, each = n_per),
    !!RT := c(
        rnorm(n_per, mean = 420, sd = 55),
        rnorm(n_fast, mean = 470, sd = 40),
        rnorm(n_per - n_fast, mean = 640, sd = 55),
        rnorm(n_per, mean = 365, sd = 45)
    )
)

# Plot: reads only df and the constants above
df <- df |> mutate(
    !!CONDITION := factor(.data[[CONDITION]], levels = unique(.data[[CONDITION]])),
    cat_pos = as.numeric(.data[[CONDITION]])
)
categories <- levels(df[[CONDITION]])
category_colors <- setNames(IMPRINT_PALETTE[seq_along(categories)], categories)

# Cloud: half-violin built from a per-group KDE drawn as a ribbon that rises
# above each category baseline. Pure ggplot2 has no half-violin geom, so the
# density is computed manually and clipped to the [baseline, baseline + height]
# band so it never crosses into the row above.
cloud_height <- 0.42
cloud_data <- df |>
    group_by(.data[[CONDITION]], cat_pos) |>
    group_modify(~ {
        d <- density(.x[[RT]], adjust = 1.0, n = 256, na.rm = TRUE)
        tibble(value = d$x, dens = d$y / max(d$y) * cloud_height)
    }) |>
    ungroup()

# Rain: jittered points placed below each category baseline.
rain_data <- df |>
    mutate(y_pos = cat_pos - 0.18 - runif(n(), 0, 0.20))

p <- ggplot() +
    geom_ribbon(
        data = cloud_data,
        aes(x = value, ymin = cat_pos, ymax = cat_pos + dens,
            fill = .data[[CONDITION]], color = .data[[CONDITION]]),
        alpha = 0.55, linewidth = 0.5
    ) +
    geom_boxplot(
        data = df,
        aes(x = .data[[RT]], y = cat_pos, group = .data[[CONDITION]],
            color = .data[[CONDITION]]),
        width = 0.14, fill = ELEVATED_BG, alpha = 0.95,
        outlier.shape = NA, linewidth = 0.5,
        orientation = "y"
    ) +
    geom_point(
        data = rain_data,
        aes(x = .data[[RT]], y = y_pos, color = .data[[CONDITION]]),
        size = 1.1, alpha = 0.55, stroke = 0
    ) +
    scale_fill_manual(values = category_colors) +
    scale_color_manual(values = category_colors) +
    scale_y_continuous(
        breaks = seq_along(categories),
        labels = categories,
        expand = expansion(add = c(0.45, 0.55))
    ) +
    scale_x_continuous(
        breaks = scales::breaks_width(100),
        labels = function(x) paste0(x, " ms"),
        limits = c(NA, max(df[[RT]], na.rm = TRUE) * 1.19),
        expand = expansion(mult = c(0.02, 0.01))
    ) +
    labs(
        title = "Reaction Time by Condition · raincloud-basic · r · ggplot2 · anyplot.ai",
        x = RT,
        y = NULL
    ) +
    guides(fill = "none", color = "none") +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major.x = element_line(color = GRID, linewidth = 0.3),
        panel.grid.major.y = element_blank(),
        panel.grid.minor   = element_blank(),
        axis.title.x       = element_text(color = INK, size = 10,
                                          margin = margin(t = 8)),
        axis.text.x        = element_text(color = INK_SOFT, size = 9),
        axis.text.y        = element_text(color = INK, size = 11,
                                          margin = margin(r = 6)),
        axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.3),
        axis.ticks         = element_blank(),
        plot.title         = element_text(color = INK, size = 12,
                                          margin = margin(b = 14),
                                          face = "bold"),
        plot.margin        = margin(20, 28, 16, 16)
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

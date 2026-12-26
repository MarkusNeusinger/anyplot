#' anyplot.ai
#' raincloud-basic: Basic Raincloud Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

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
SITE <- "Ringing site"       # role: category
WING <- "Wing length (mm)"   # role: value

# Data: replace this block with your own table, for example df <- read.csv("wings.csv", check.names = FALSE)
# Invented wing lengths of reed buntings at three ringing sites. The coastal
# lagoon is bimodal (smaller females, larger males), the structure a box plot
# alone would hide; the river delta has a thin tail of long wings.
set.seed(42)
sites <- c("Mountain lake", "Coastal lagoon", "River delta")
df <- tibble::tibble(
    !!SITE := rep(sites, times = c(45, 180, 100)),
    !!WING := round(pmin(pmax(c(
        rnorm(45, mean = 81, sd = 1.5),
        rnorm(90, mean = 75, sd = 1.5),
        rnorm(90, mean = 81, sd = 1.5),
        rnorm(90, mean = 74.8, sd = 1.6),
        runif(10, min = 78, max = 82)
    ), 70), 86), 1)
)

# Plot: reads only df and the constants above
n_sites <- length(unique(df[[SITE]]))
df <- df |> mutate(
    !!SITE := factor(.data[[SITE]], levels = unique(.data[[SITE]])),
    cat_pos = n_sites + 1 - as.numeric(.data[[SITE]])
)
categories <- levels(df[[SITE]])
category_colors <- setNames(IMPRINT_PALETTE[seq_along(categories)], categories)

# Cloud: half-violin from a per-group KDE, drawn as a ribbon that stands just
# above each box. ggplot2 has no half-violin geom, so the density is computed
# directly, limited to the group's own range so it ends at its outermost points.
box_half     <- 0.07
cloud_base   <- 0.10
cloud_height <- 0.48
cloud_data <- df |>
    group_by(.data[[SITE]], cat_pos) |>
    group_modify(~ {
        v <- .x[[WING]][!is.na(.x[[WING]])]
        d <- density(v, n = 256, from = min(v), to = max(v))
        tibble(value = d$x, dens = d$y / max(d$y) * cloud_height)
    }) |>
    ungroup()

# Rain: jittered points below each box, separated from it by a clear gap.
rain_data <- df |>
    mutate(y_pos = cat_pos - box_half - 0.10 - runif(n(), 0, 0.18))

p <- ggplot() +
    geom_ribbon(
        data = cloud_data,
        aes(x = value, ymin = cat_pos + cloud_base,
            ymax = cat_pos + cloud_base + dens,
            fill = .data[[SITE]]),
        alpha = 0.55
    ) +
    geom_line(
        data = cloud_data,
        aes(x = value, y = cat_pos + cloud_base + dens,
            color = .data[[SITE]], group = .data[[SITE]]),
        linewidth = 0.6
    ) +
    geom_boxplot(
        data = df,
        aes(x = .data[[WING]], y = cat_pos, group = .data[[SITE]]),
        width = 2 * box_half, color = INK, fill = ELEVATED_BG,
        outlier.shape = NA, linewidth = 0.6, median.linewidth = 1.3,
        staplewidth = 0.5, orientation = "y"
    ) +
    geom_point(
        data = rain_data,
        aes(x = .data[[WING]], y = y_pos, color = .data[[SITE]]),
        size = 1.2, alpha = 0.75, stroke = 0
    ) +
    scale_fill_manual(values = category_colors) +
    scale_color_manual(values = category_colors) +
    scale_y_continuous(
        breaks = n_sites:1,
        labels = categories,
        expand = expansion(add = 0.04)
    ) +
    scale_x_continuous(
        breaks = scales::breaks_width(2),
        expand = expansion(mult = 0.02)
    ) +
    labs(
        title = "Reed Bunting Wings · raincloud-basic · r · ggplot2 · anyplot.ai",
        x = WING,
        y = SITE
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
        axis.title.y       = element_text(color = INK, size = 10,
                                          margin = margin(r = 6)),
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

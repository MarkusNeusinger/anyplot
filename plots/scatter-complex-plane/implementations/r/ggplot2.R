#' anyplot.ai
#' scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-28

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
REAL      <- "Real"       # role: real
IMAGINARY <- "Imaginary"  # role: imaginary
GROUP     <- "Group"      # role: extra

# Data: replace this block with your own table, for example df <- read.csv("numbers.csv", check.names = FALSE)
n_roots <- 5
angles  <- 2 * pi * (0:(n_roots - 1)) / n_roots
df <- tibble::tibble(
    !!REAL      := c(cos(angles), 1.30, -0.60),
    !!IMAGINARY := c(sin(angles), 0.70, -1.40),
    !!GROUP     := c(rep("5th Roots of Unity", n_roots), rep("Arbitrary Points", 2))
)

# Plot: reads only df and the constants above
df[[GROUP]] <- factor(df[[GROUP]], levels = unique(df[[GROUP]]))
re <- df[[REAL]]
im <- df[[IMAGINARY]]

# Label text a + bi, nudged outward along each vector, left- or right-aligned by direction
df$label <- sprintf("%.2f %s %.2fi", re, ifelse(im >= 0, "+", "-"), abs(im))
phase    <- atan2(im, re)
df$lx    <- re + cos(phase) * 0.20
df$ly    <- im + sin(phase) * 0.20 + ifelse(abs(im) < 0.05, 0.12, 0)
df$hj    <- ifelse(cos(phase) > 0.2, 0, ifelse(cos(phase) < -0.2, 1, 0.5))

# Unit circle reference path
theta     <- seq(0, 2 * pi, length.out = 300)
circle_df <- data.frame(x = cos(theta), y = sin(theta))

# Axis limits from the data and the unit circle, with room for the labels
x_range <- range(c(re, -1, 1)) + c(-1.15, 1.25)
y_range <- range(c(im, -1, 1)) + c(-0.45, 0.45)

title_str  <- "scatter-complex-plane · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / max(nchar(title_str), 67)))

p <- ggplot() +
    geom_path(
        data = circle_df, aes(x = x, y = y),
        color = INK_SOFT, linetype = "dashed", linewidth = 0.5
    ) +
    geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.5) +
    geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.5) +
    geom_segment(
        data = df,
        aes(x = 0, y = 0, xend = .data[[REAL]], yend = .data[[IMAGINARY]], color = .data[[GROUP]]),
        arrow     = arrow(length = unit(0.12, "inches"), type = "closed"),
        linewidth = 0.9,
        alpha     = 0.85
    ) +
    geom_point(
        data = df,
        aes(x = .data[[REAL]], y = .data[[IMAGINARY]], color = .data[[GROUP]]),
        size = 3.5
    ) +
    geom_text(
        data = df,
        aes(x = lx, y = ly, label = label, color = .data[[GROUP]], hjust = hj),
        size        = 3.8,
        show.legend = FALSE
    ) +
    scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[GROUP]])), name = NULL) +
    coord_equal(xlim = x_range, ylim = y_range) +
    labs(title = title_str, x = REAL, y = IMAGINARY) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor  = element_blank(),
        panel.border      = element_blank(),
        axis.title        = element_text(color = INK, size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(color = INK, size = title_size, face = "bold"),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.position   = "bottom",
        plot.margin       = margin(t = 20, r = 20, b = 20, l = 20)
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

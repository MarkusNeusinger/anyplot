#' anyplot.ai
#' quiver-basic: Basic Quiver Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 82/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint sequential ramp (marks: colored arrows on the page)
SEQ_MARKS <- if (THEME == "light") {
    list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
    list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
X     <- "Distance east of eye (km)"   # role: x
Y     <- "Distance north of eye (km)"  # role: y
U     <- "Eastward wind (m/s)"         # role: u
V     <- "Northward wind (m/s)"        # role: v

# Data: replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
# Cyclonic flow (u = -y, v = x) damped by a radial Gaussian, so speed peaks in a
# ring around the calm eye; the scale puts the peak at storm force (~34 m/s).
set.seed(42)
grid <- expand_grid(x = seq(-8, 8, by = 1), y = seq(-4.5, 4.5, by = 1))
decay <- exp(-(grid$x^2 + grid$y^2) / 40)
u <- -grid$y * decay * 12
v <- grid$x * decay * 12
df <- tibble::tibble(
    !!X     := grid$x,
    !!Y     := grid$y,
    !!U     := u,
    !!V     := v
)

# Plot: reads only df and the constants above
# One scale for every arrow: the fastest spans 80% of the grid spacing.
df <- df |>
    mutate(
        speed = sqrt(.data[[U]]^2 + .data[[V]]^2)
    )
arrow_scale <- 0.8 / max(df$speed, na.rm = TRUE)
df <- df |>
    mutate(
        xend = .data[[X]] + .data[[U]] * arrow_scale,
        yend = .data[[Y]] + .data[[V]] * arrow_scale
    )

p <- ggplot(df, aes(x = .data[[X]], y = .data[[Y]], xend = xend, yend = yend,
                    color = speed)) +
    geom_segment(
        linewidth = 0.7,
        arrow = arrow(length = unit(2, "mm"), type = "closed", angle = 20)
    ) +
    coord_fixed(ratio = 1, expand = TRUE) +
    scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values) +
    labs(
        x = X,
        y = Y,
        color = "Wind speed (m/s)",
        title = "Cyclonic Wind Field · quiver-basic · r · ggplot2 · anyplot.ai"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background   = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major   = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor   = element_blank(),
        axis.title         = element_text(color = INK, size = 10),
        axis.text          = element_text(color = INK_SOFT, size = 8),
        axis.ticks         = element_blank(),
        plot.title         = element_text(color = INK, size = 12),
        legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text        = element_text(color = INK_SOFT, size = 8),
        legend.title       = element_text(color = INK, size = 10),
        legend.key         = element_rect(fill = PAGE_BG, color = NA),
        plot.margin        = margin(10, 14, 10, 10)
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

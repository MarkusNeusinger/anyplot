#' anyplot.ai
#' polar-basic: Basic Polar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

library(ggplot2)
library(ragg)
library(scales)

# --- Theme tokens -------------------------------------------------------
THEME <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
BRAND <- IMPRINT_PALETTE[1]
GRID <- scales::alpha(INK, 0.15)

# Constants
RING_STEP <- 100   # distance between the round rings
LABEL_STEP <- 30   # degrees between the angle labels

# Columns: set these to your table's column names
ANGLE <- "Angle (deg)"                 # role: theta
INTENSITY <- "Intensity (cd/klm)"      # role: radius

# Data
# Replace this block with your own table, for example df <- read.csv("lamp.csv", check.names = FALSE)
# Light output of an invented ceiling lamp, one reading every 5 degrees.
# 0 degrees points straight down, negative angles lie to the left.
angles <- seq(-90, 90, by = 5)
df <- tibble::tibble(
    !!ANGLE := angles,
    !!INTENSITY := 420 * cos(angles * pi / 180)^1.4
)

# Plot
ring_max <- ceiling(max(df[[INTENSITY]], na.rm = TRUE) / RING_STEP) * RING_STEP
angle_range <- range(df[[ANGLE]], na.rm = TRUE)
label_breaks <- seq(
    ceiling(angle_range[1] / LABEL_STEP) * LABEL_STEP,
    floor(angle_range[2] / LABEL_STEP) * LABEL_STEP,
    by = LABEL_STEP
)

# 0 degrees points straight down: the theta range covers the lower half circle,
# reversed so negative angles lie to the left.
p <- ggplot(df, aes(x = .data[[ANGLE]], y = .data[[INTENSITY]])) +
    geom_path(color = BRAND, linewidth = 1.3, lineend = "round", linejoin = "round") +
    scale_x_continuous(
        limits = angle_range, breaks = label_breaks,
        labels = \(v) paste0(sub("-", "−", v), "°")
    ) +
    scale_y_continuous(limits = c(0, ring_max), breaks = seq(RING_STEP, ring_max, by = RING_STEP)) +
    coord_radial(
        start = pi / 2, end = 3 * pi / 2, reverse = "theta",
        expand = FALSE, rotate.angle = FALSE, r.axis.inside = 105
    ) +
    labs(title = "Ceiling Lamp Intensity (cd/klm) · polar-basic · r · ggplot2 · anyplot.ai") +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major = element_line(color = GRID, linewidth = 0.4),
        axis.text.theta = element_text(color = INK, size = 10),
        axis.ticks.length.theta = unit(16, "pt"),
        axis.text.r = element_text(color = INK_SOFT, size = 9),
        plot.title = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 8)),
        plot.margin = margin(14, 14, 10, 14)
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

#' anyplot.ai
#' polar-basic: Basic Polar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
# Angle (degrees, 0 = down) and distance to plane coordinates: the half circle
# is drawn directly, so the flat edge, rings and labels are exact.
to_xy <- function(angle, radius) {
    data.frame(
        x = radius * sin(angle * pi / 180),
        y = -radius * cos(angle * pi / 180)
    )
}

ring_max <- ceiling(max(df[[INTENSITY]], na.rm = TRUE) / RING_STEP) * RING_STEP
ring_values <- seq(RING_STEP, ring_max, by = RING_STEP)
angle_range <- range(df[[ANGLE]], na.rm = TRUE)
arc_angles <- seq(angle_range[1], angle_range[2], length.out = 181)

rings <- do.call(rbind, lapply(ring_values, function(r) {
    cbind(to_xy(arc_angles, r), ring = r)
}))
edge <- data.frame(x = c(-ring_max, ring_max), y = 0)
line_xy <- to_xy(df[[ANGLE]], df[[INTENSITY]])

label_angles <- seq(
    ceiling(angle_range[1] / LABEL_STEP) * LABEL_STEP,
    floor(angle_range[2] / LABEL_STEP) * LABEL_STEP,
    by = LABEL_STEP
)
label_pad <- ring_max * 0.07
angle_labels <- to_xy(label_angles, ring_max + label_pad)
angle_labels$text <- paste0(sub("-", "−", label_angles), "°")
angle_labels$hjust <- 0.5 - 0.5 * sin(label_angles * pi / 180)
angle_labels$vjust <- 0.5 + 0.5 * cos(label_angles * pi / 180)

ring_labels <- data.frame(x = ring_values, y = ring_max * 0.02, text = ring_values)

p <- ggplot() +
    geom_path(
        data = rings, aes(x = x, y = y, group = ring),
        color = GRID, linewidth = 0.4
    ) +
    geom_path(data = edge, aes(x = x, y = y), color = GRID, linewidth = 0.4) +
    geom_path(
        data = line_xy, aes(x = x, y = y),
        color = BRAND, linewidth = 1.3, lineend = "round", linejoin = "round"
    ) +
    geom_text(
        data = angle_labels,
        aes(x = x, y = y, label = text, hjust = hjust, vjust = vjust),
        color = INK, size = 3.4
    ) +
    geom_text(
        data = ring_labels, aes(x = x, y = y, label = text),
        color = INK_SOFT, size = 3.2, vjust = 0
    ) +
    coord_fixed(
        xlim = c(-ring_max * 1.18, ring_max * 1.18),
        ylim = c(-ring_max * 1.2, ring_max * 0.12),
        expand = FALSE
    ) +
    labs(title = "Ceiling Lamp Intensity (cd/klm) · polar-basic · r · ggplot2 · anyplot.ai") +
    theme_void(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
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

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
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
BRAND <- IMPRINT_PALETTE[1]
GRID <- scales::alpha(INK, 0.15)

# Circular distance between two positions on a ring of n directions.
angular_distance <- function(index, center, n) {
    pmin(abs(index - center), n - abs(index - center))
}

# Columns: set these to your table's column names
DIRECTION <- "Wind direction"      # role: theta
FREQUENCY <- "Wind frequency (%)"  # role: radius

# Data
# Replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
# Wind direction frequency at a coastal weather station, 16-point compass.
set.seed(42)
compass_directions <- c(
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
)
n_directions <- length(compass_directions)
direction_index <- seq_len(n_directions)
prevailing_index <- 11 # SW - prevailing onshore wind for this station
land_breeze_index <- 3 # NE - opposite direction, secondary nighttime land-breeze peak

# Dominant onshore SW wind plus a smaller offshore NE land-breeze counter-peak.
prevailing_bump <- exp(-0.5 * (angular_distance(direction_index, prevailing_index, n_directions) / 2.6)^2)
land_breeze_bump <- 0.35 * exp(-0.5 * (angular_distance(direction_index, land_breeze_index, n_directions) / 2.0)^2)
base_frequency <- prevailing_bump + land_breeze_bump + 0.05

# A frequency distribution across all 16 directions must sum to 100%, so
# normalize before adding measurement noise.
base_frequency <- base_frequency / sum(base_frequency) * 100
df <- tibble::tibble(
    !!DIRECTION := compass_directions,
    !!FREQUENCY := pmax(base_frequency + rnorm(n_directions, 0, 0.4), 0.3)
)

# Plot
df[[DIRECTION]] <- factor(df[[DIRECTION]], levels = unique(df[[DIRECTION]]))

# coord_polar always draws its outer boundary circle at the axis maximum,
# exactly where the default theta-axis labels sit (a ggplot2 rendering
# quirk, not a theme setting) - so compass labels are placed manually at a
# radius comfortably inside that boundary instead of via axis.text.x.
grid_max <- ceiling(max(df[[FREQUENCY]], na.rm = TRUE) / 2.5) * 2.5
label_radius <- grid_max + 1.5
boundary_limit <- grid_max + 3

p <- ggplot(df, aes(x = .data[[DIRECTION]], y = .data[[FREQUENCY]])) +
    geom_col(fill = BRAND, width = 0.85, alpha = 0.9) +
    geom_text(
        aes(y = label_radius, label = .data[[DIRECTION]]),
        color = INK, size = 2.8
    ) +
    coord_polar(theta = "x", start = -pi / nrow(df)) +
    scale_y_continuous(
        limits = c(0, boundary_limit),
        breaks = seq(0, grid_max, by = 5),
        expand = c(0, 0)
    ) +
    labs(
        title = "polar-basic · r · ggplot2 · anyplot.ai",
        x = NULL,
        y = FREQUENCY
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major.x = element_blank(),
        panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
        panel.grid.minor = element_blank(),
        axis.title.x = element_blank(),
        axis.title.y = element_text(color = INK, size = 10),
        axis.text.x = element_blank(),
        axis.text.y = element_text(color = INK_SOFT, size = 8),
        axis.ticks = element_blank(),
        plot.title = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 14)),
        plot.margin = margin(20, 20, 20, 20)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot = p,
    device = ragg::agg_png,
    width = 6,
    height = 6,
    units = "in",
    dpi = 400
)

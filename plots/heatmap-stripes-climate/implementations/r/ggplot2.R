#' anyplot.ai
#' heatmap-stripes-climate: Climate Warming Stripes
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-02

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"

# Imprint diverging ramp for fields: Imprint blue (cold) -> page color -> Imprint red (warm)
COLD_COLOR <- "#4467A3"
WARM_COLOR <- "#AE3030"
MID_COLOR  <- PAGE_BG

# Columns: set these to your table's column names
YEAR    <- "Year"                                   # role: year
ANOMALY <- "Temperature anomaly (°C vs 1961-1990)"  # role: anomaly

# Data: replace this block with your own table, for example df <- read.csv("anomalies.csv", check.names = FALSE)
# Synthetic global temperature anomalies 1880-2024 relative to a 1961-1990 baseline
set.seed(42)
years   <- 1880:2024
trend   <- (years - min(years)) / (max(years) - min(years)) * 1.2
noise   <- rnorm(length(years), 0, 0.12)
dip     <- ifelse(years >= 1945 & years <= 1975, -0.12, 0)
anomaly <- trend + noise + dip
anomaly <- anomaly - mean(anomaly[years >= 1961 & years <= 1990])
df <- tibble::tibble(
    !!YEAR    := years,
    !!ANOMALY := anomaly
)

# Plot: one full-height bar per year, no axes, no labels, no grid
limit <- max(abs(df[[ANOMALY]]), na.rm = TRUE)
p <- ggplot(df, aes(x = .data[[YEAR]], y = 1, fill = .data[[ANOMALY]])) +
    geom_tile(width = 1, height = 2) +
    scale_fill_gradient2(
        low      = COLD_COLOR,
        mid      = MID_COLOR,
        high     = WARM_COLOR,
        midpoint = 0,
        limits   = c(-limit, limit),
        guide    = "none"
    ) +
    scale_x_continuous(expand = c(0, 0)) +
    scale_y_continuous(limits = c(0, 2), expand = c(0, 0)) +
    labs(title = "heatmap-stripes-climate · r · ggplot2 · anyplot.ai") +
    theme_void() +
    theme(
        plot.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title      = element_text(
            color  = INK,
            size   = 12,
            hjust  = 0.5,
            margin = margin(b = 8)
        ),
        plot.margin = margin(t = 20, r = 20, b = 20, l = 20)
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

#' anyplot.ai
#' map-marker-clustered: Clustered Marker Map
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-13

library(ggplot2)
library(dplyr)
library(ragg)
# map_data() reads the state outlines from the maps package, which the runtime omits
if (!requireNamespace("maps", quietly = TRUE)) install.packages("maps", repos = "https://cran.r-project.org")

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
WATER_BG    <- if (THEME == "light") "#CDDFF0" else "#101E2A"
LAND_FILL   <- if (THEME == "light") "#E0EBD5" else "#263322"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE <- c(
    "#009E73", "#C475FD", "#4467A3", "#BD8233",
    "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
LAT      <- "Latitude (°)"   # role: lat
LON      <- "Longitude (°)"  # role: lon
CATEGORY <- "Venue type"     # role: category

# Data: replace this block with your own table, for example df <- read.csv("venues.csv", check.names = FALSE)
set.seed(42)
metro_areas <- data.frame(
    lat = c(
        40.71, 34.05, 41.88, 29.76, 33.45, 39.95, 29.42,
        32.72, 32.78, 30.27, 47.61, 39.74, 42.36, 25.77,
        45.52, 44.98, 33.75, 42.33, 36.17, 36.16
    ),
    lon = c(
        -74.01, -118.24, -87.63, -95.37, -112.07, -75.17, -98.49,
        -117.16, -96.80, -97.74, -122.33, -104.99, -71.06, -80.19,
        -122.68, -93.27, -84.39, -83.05, -115.14, -86.78
    ),
    weight = c(15, 12, 10, 7, 7, 6, 5, 5, 5, 5, 4, 4, 4, 3, 3, 2, 2, 2, 2, 2)
)
n_venues <- 460
city_idx <- sample(
    nrow(metro_areas), n_venues,
    replace = TRUE,
    prob    = metro_areas$weight / sum(metro_areas$weight)
)
df <- tibble::tibble(
    !!LAT      := metro_areas$lat[city_idx] + rnorm(n_venues, 0, 0.55),
    !!LON      := metro_areas$lon[city_idx] + rnorm(n_venues, 0, 0.75),
    !!CATEGORY := factor(
        sample(c("Music", "Sports", "Arts"), n_venues, replace = TRUE, prob = c(0.40, 0.35, 0.25)),
        levels = c("Music", "Sports", "Arts")
    )
)

# Plot: reads only df and the constants above
# Distance-based pre-clustering simulates one fixed zoom-level snapshot; each
# cluster sits at the mean position of its members, a lone venue at its own.
levels_cat <- if (is.factor(df[[CATEGORY]])) levels(df[[CATEGORY]]) else unique(df[[CATEGORY]])
df[[CATEGORY]] <- factor(df[[CATEGORY]], levels = levels_cat)
merge_dist <- 2  # degrees: clusters whose average member distance is below this merge
hc <- hclust(dist(df[, c(LON, LAT)]), method = "average")
clusters <- df %>%
    mutate(group = cutree(hc, h = merge_dist)) %>%
    group_by(group) %>%
    summarize(
        clat     = mean(.data[[LAT]]),
        clon     = mean(.data[[LON]]),
        count    = dplyr::n(),
        category = names(which.max(table(.data[[CATEGORY]]))),
        .groups  = "drop"
    ) %>%
    mutate(category = factor(category, levels = levels_cat))
# Text color per marker fill: white on dark hues, dark ink on the light lavender
label_cols <- ifelse(clusters$category == levels_cat[2], "#1A1A17", "white")

us_states <- map_data("state")

p <- ggplot() +
    geom_polygon(
        data      = us_states,
        aes(x = long, y = lat, group = group),
        fill      = LAND_FILL,
        color     = INK_MUTED,
        linewidth = 0.15
    ) +
    geom_point(
        data   = clusters,
        aes(x = clon, y = clat, size = count, fill = category),
        shape  = 21,
        color  = PAGE_BG,
        alpha  = 0.92,
        stroke = 0.5
    ) +
    geom_text(
        data     = clusters,
        aes(x = clon, y = clat, label = count),
        size     = 2.4,
        color    = label_cols,
        fontface = "bold"
    ) +
    scale_fill_manual(
        values = setNames(IMPRINT_PALETTE[seq_along(levels_cat)], levels_cat),
        name   = CATEGORY,
        guide  = guide_legend(order = 1, override.aes = list(size = 5))
    ) +
    scale_size(
        range  = c(4, 11),
        name   = "Venues",
        breaks = c(5, 20, 50),
        guide  = guide_legend(
            order        = 2,
            override.aes = list(fill = INK_SOFT, color = PAGE_BG, stroke = 0.5)
        )
    ) +
    coord_fixed(
        ratio = 1.3,
        xlim  = c(-126, -66),
        ylim  = c(23.5, 50.5)
    ) +
    labs(
        title = "Venue Clusters · map-marker-clustered · r · ggplot2 · anyplot.ai",
        x     = LON,
        y     = LAT
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = WATER_BG, color = NA),
        panel.grid.major  = element_line(color = INK_SOFT, linewidth = 0.15),
        panel.grid.minor  = element_blank(),
        panel.border      = element_rect(fill = NA, color = INK_SOFT, linewidth = 0.3),
        axis.title        = element_text(color = INK, size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(color = INK, size = 11, face = "bold"),
        legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.title      = element_text(color = INK, size = 9),
        legend.key        = element_rect(fill = NA, color = NA),
        plot.margin       = margin(10, 15, 10, 10)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)

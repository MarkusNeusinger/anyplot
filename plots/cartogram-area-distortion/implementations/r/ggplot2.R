#' anyplot.ai
#' cartogram-area-distortion: Cartogram with Area Distortion by Data Value
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 82/100 | Updated: 2026-12-15

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint sequential ramp for marks (coloured circles on the page), low -> high
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
STATE      <- "State"                          # role: label
LON        <- "Longitude"                      # role: x
LAT        <- "Latitude"                       # role: y
POPULATION <- "Population (millions)"          # role: size
GDP_PC     <- "GDP per capita (USD thousands)" # role: color

# Data: 48 contiguous US states, approximate centroids, 2023 population and
# approximate GDP per capita (~2022); replace with your own table, for example
# df <- read.csv("regions.csv", check.names = FALSE)
df <- tibble::tibble(
  !!STATE := c(
    "CA", "TX", "FL", "NY", "PA", "IL", "OH", "GA", "NC", "MI",
    "NJ", "VA", "WA", "AZ", "TN", "MA", "IN", "MO", "MD", "WI",
    "CO", "MN", "SC", "AL", "LA", "KY", "OR", "OK", "CT", "UT",
    "IA", "NV", "AR", "MS", "KS", "NM", "NE", "ID", "WV", "ME",
    "NH", "MT", "RI", "DE", "SD", "ND", "VT", "WY"
  ),
  !!LON := c(
    -119.4,  -99.9,  -81.5,  -74.0,  -77.2,  -89.2,  -82.9,  -83.6,  -79.4,  -84.7,
     -74.4,  -78.7, -120.7, -111.7,  -86.7,  -71.4,  -86.3,  -92.3,  -76.6,  -89.5,
    -105.5,  -94.3,  -81.2,  -86.8,  -92.3,  -84.3, -122.1,  -97.5,  -72.7, -111.1,
     -93.5, -116.4,  -92.4,  -89.7,  -98.4, -106.0,  -99.9, -114.5,  -80.5,  -69.4,
     -71.6, -110.5,  -71.5,  -75.5, -100.2, -100.5,  -72.7, -107.6
  ),
  !!LAT := c(
    36.8, 31.1, 28.1, 42.2, 40.6, 40.6, 40.4, 32.2, 35.5, 43.3,
    40.1, 37.8, 47.4, 34.2, 35.9, 42.2, 40.0, 38.5, 39.0, 44.5,
    38.9, 46.4, 33.8, 32.8, 31.2, 37.5, 44.6, 35.6, 41.6, 39.4,
    42.0, 38.5, 35.0, 32.7, 38.5, 34.5, 41.5, 44.4, 38.9, 44.9,
    43.7, 47.0, 41.7, 39.0, 44.4, 47.5, 44.0, 43.1
  ),
  !!POPULATION := c(
    39.0, 30.5, 22.6, 19.6, 12.96, 12.6, 11.8, 10.9, 10.7, 10.0,
     9.3,  8.7,  7.8,  7.4,  7.1,  7.0,  6.8,  6.2,  6.2,  5.9,
     5.8,  5.7,  5.3,  5.1,  4.6,  4.5,  4.3,  4.0,  3.6,  3.4,
     3.2,  3.2,  3.0,  2.96, 2.94,  2.1,  2.0,  1.96, 1.78, 1.40,
     1.39, 1.12, 1.10, 1.02, 0.91, 0.78, 0.65, 0.58
  ),
  !!GDP_PC := c(
    78, 67, 58, 95, 62, 71, 57, 58, 64, 52,
    72, 66, 78, 60, 57, 89, 56, 57, 72, 60,
    70, 63, 55, 51, 54, 53, 63, 56, 80, 60,
    60, 64, 52, 47, 59, 51, 60, 54, 46, 55,
    70, 56, 67, 71, 56, 62, 64, 70
  )
)

# Plot: reads only df and the constants above
# Label the most populous states (top half of the population range) for coverage
labeled <- df |> filter(.data[[POPULATION]] >= 5)

# Label colour follows the fill it sits on: white on dark fills, ink on light ones
ramp_fill <- scales::gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(
  scales::rescale(labeled[[GDP_PC]], from = range(df[[GDP_PC]], na.rm = TRUE))
)
fill_lum <- colSums(col2rgb(ramp_fill) * c(0.2126, 0.7152, 0.0722)) / 255
labeled$label_color <- ifelse(fill_lum > 0.45, "#1A1A17", "#FAF8F1")

plot_title <- "US States by Population · cartogram-area-distortion · r · ggplot2 · anyplot.ai"
title_size <- max(8L, round(12 * 67 / nchar(plot_title)))

# Map extent from the data, with room for the reference inset in the lower left
lon_lo <- min(df[[LON]], na.rm = TRUE) - 8
lon_hi <- max(df[[LON]], na.rm = TRUE) + 5.4
lat_lo <- min(df[[LAT]], na.rm = TRUE) - 6
lat_hi <- max(df[[LAT]], na.rm = TRUE) + 3.5

# Reference inset: equal-size dots at the true centroids (no population distortion)
ref_grob <- ggplotGrob(
  ggplot(df, aes(x = .data[[LON]], y = .data[[LAT]])) +
    geom_point(
      fill = INK_MUTED, color = PAGE_BG,
      shape = 21, size = 1.8, stroke = 0.3, alpha = 0.85
    ) +
    coord_fixed(ratio = 1.3) +
    labs(title = "Reference:\nequal-area") +
    theme_void(base_size = 5) +
    theme(
      plot.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.4),
      panel.background = element_rect(fill = ELEVATED_BG, color = NA),
      plot.title       = element_text(color = INK_SOFT, size = 4.5, hjust = 0.5,
                                      margin = margin(t = 2, b = 1)),
      plot.margin      = margin(2, 3, 3, 3, "pt")
    )
)

# Dorling cartogram: circles at geographic centroids, area proportional to population
p <- ggplot(df, aes(x = .data[[LON]], y = .data[[LAT]])) +
  annotation_custom(
    grob = ref_grob,
    xmin = lon_lo, xmax = lon_lo + 19, ymin = lat_lo, ymax = lat_lo + 10
  ) +
  geom_point(
    aes(size = .data[[POPULATION]], fill = .data[[GDP_PC]]),
    shape  = 21,
    color  = PAGE_BG,
    stroke = 0.5,
    alpha  = 0.9
  ) +
  geom_text(
    data     = labeled,
    aes(label = .data[[STATE]]),
    color    = labeled$label_color,
    size     = 2.2,
    fontface = "bold"
  ) +
  scale_size_area(
    max_size = 20,
    breaks   = c(2, 5, 10, 20, 40)
  ) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    labels  = scales::label_number(suffix = "k")
  ) +
  guides(
    size = guide_legend(
      order = 1,
      override.aes = list(fill = INK_MUTED, color = PAGE_BG, alpha = 0.9)
    ),
    fill = guide_colourbar(order = 2)
  ) +
  coord_fixed(ratio = 1.3, xlim = c(lon_lo, lon_hi), ylim = c(lat_lo, lat_hi)) +
  labs(
    title = plot_title,
    x     = LON,
    y     = LAT,
    size  = "Population\n(millions)",
    fill  = "GDP per capita\n(USD thousands)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,    color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,    color = NA),
    panel.border      = element_blank(),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK,       size = 10),
    axis.text         = element_text(color = INK_SOFT,  size = 8),
    plot.title        = element_text(color = INK,       size = title_size,
                                     face = "bold",
                                     margin = margin(b = 10)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT,  size = 8),
    legend.title      = element_text(color = INK,       size = 9),
    legend.key        = element_rect(fill = NA, color = NA),
    legend.position   = "right",
    plot.margin       = margin(t = 10, r = 10, b = 10, l = 10, unit = "pt")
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

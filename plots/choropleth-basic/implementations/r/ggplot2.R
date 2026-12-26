#' anyplot.ai
#' choropleth-basic: Choropleth Map with Regional Coloring
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-02

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint continuous ramp for filled fields (map tiles), low -> high
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# --- Columns: set these to your table's column names ----------------------
COUNTRY <- "Country"                         # role: region
CODE    <- "Code"                            # role: label
TILE_X  <- "Tile column"                     # role: x
TILE_Y  <- "Tile row"                        # role: y
SHARE   <- "Renewable share of electricity (%)"  # role: value

# --- Data -----------------------------------------------------------------
# ggplot2 has no native geographic boundaries, so the map is a schematic
# unit-tile mosaic: each South American country is a set of grid cells laid
# out to keep its real relative position and adjacency. Guyana has no value.
cells <- list(
  Venezuela = c(2, 6, 3, 6, 2, 5),
  Guyana    = c(4, 6),
  Suriname  = c(5, 6),
  Colombia  = c(0, 5, 1, 5, 0, 4, 1, 4, 1, 3),
  Ecuador   = c(0, 3),
  Peru      = c(0, 2, 1, 2, 0, 1),
  Brazil    = c(2, 4, 3, 4, 4, 4, 5, 4,
                2, 3, 3, 3, 4, 3, 5, 3, 6, 3,
                2, 2, 3, 2, 4, 2, 5, 2, 6, 2,
                2, 1, 3, 1, 4, 1, 5, 1,
                3, 0, 4, 0, 5, 0),
  Bolivia   = c(1, 1, 2, 0, 1, 0),
  Paraguay  = c(3, -1, 4, -1),
  Chile     = c(0, 0, 0, -1, 0, -2, 0, -3, 0, -4, 0, -5, 0, -6),
  Argentina = c(1, -1, 2, -1, 1, -2, 2, -2, 1, -3, 2, -3, 1, -4, 1, -5, 1, -6),
  Uruguay   = c(5, -1)
)
codes <- c(
  Venezuela = "VE", Guyana = "GY", Suriname = "SR", Colombia = "CO",
  Ecuador = "EC", Peru = "PE", Brazil = "BR", Bolivia = "BO",
  Paraguay = "PY", Chile = "CL", Argentina = "AR", Uruguay = "UY"
)
shares <- c(
  Venezuela = 65, Guyana = NA, Suriname = 45, Colombia = 70,
  Ecuador = 75, Peru = 60, Brazil = 85, Bolivia = 30,
  Paraguay = 100, Chile = 48, Argentina = 30, Uruguay = 94
)

df <- bind_rows(lapply(names(cells), function(k) {
  xy <- matrix(cells[[k]], ncol = 2, byrow = TRUE)
  tibble::tibble(
    !!COUNTRY := k, !!CODE := codes[[k]],
    !!TILE_X := xy[, 1], !!TILE_Y := xy[, 2], !!SHARE := shares[[k]]
  )
}))

# --- Plot -------------------------------------------------------------------
# One label per country, on the tile closest to the country's centre
labels <- df |>
  group_by(.data[[COUNTRY]]) |>
  slice_min(
    (.data[[TILE_X]] - mean(.data[[TILE_X]]))^2 + (.data[[TILE_Y]] - mean(.data[[TILE_Y]]))^2,
    n = 1, with_ties = FALSE
  ) |>
  ungroup()

# Label colour follows the tile's lightness so it reads on every fill
ramp <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
share_range <- range(df[[SHARE]], na.rm = TRUE)
tile_fill <- ramp(rescale(labels[[SHARE]], from = share_range))
lum <- apply(grDevices::col2rgb(tile_fill), 2, function(v) sum(v * c(0.2126, 0.7152, 0.0722)) / 255)
labels$label_color <- ifelse(is.na(lum), INK, ifelse(lum > 0.45, "#1A1A17", "#FAF8F1"))

has_missing <- anyNA(df[[SHARE]])
missing_names <- unique(df[[COUNTRY]][is.na(df[[SHARE]])])

title_text  <- "choropleth-basic · r · ggplot2 · anyplot.ai"
title_ratio <- if (nchar(title_text) > 67) 67 / nchar(title_text) else 1
title_size  <- max(8, round(12 * title_ratio))

p <- ggplot(df, aes(x = .data[[TILE_X]], y = .data[[TILE_Y]])) +
  geom_tile(
    aes(fill = .data[[SHARE]]),
    color = PAGE_BG, linewidth = 0.4, width = 1, height = 1
  ) +
  geom_text(
    data = labels, aes(label = .data[[CODE]], color = label_color),
    size = 3.2, fontface = "bold"
  ) +
  scale_color_identity() +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
    limits = share_range,
    labels = label_percent(scale = 1),
    na.value = INK_MUTED,
    guide = guide_colorbar(frame.colour = INK_SOFT, ticks.colour = INK_SOFT)
  ) +
  coord_fixed(ratio = 1) +
  labs(
    title    = title_text,
    subtitle = "Schematic tile map of South America · adjacency preserved, not to scale",
    caption  = if (has_missing) paste0("Gray tile: no data (", paste(missing_names, collapse = ", "), ")") else NULL,
    fill     = "Renewable share\nof electricity"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.text         = element_blank(),
    axis.title        = element_blank(),
    axis.ticks        = element_blank(),
    plot.title        = element_text(size = title_size, color = INK, hjust = 0.5),
    plot.subtitle     = element_text(size = 8, color = INK_SOFT, hjust = 0.5),
    plot.caption      = element_text(size = 8, color = INK_SOFT, hjust = 0.5),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(size = 8, color = INK_SOFT),
    legend.title      = element_text(size = 10, color = INK),
    legend.position   = "right",
    plot.margin       = margin(t = 12, r = 8, b = 8, l = 8)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)

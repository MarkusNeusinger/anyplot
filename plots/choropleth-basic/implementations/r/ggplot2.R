#' anyplot.ai
#' choropleth-basic: Choropleth Map with Regional Coloring
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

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

# Imprint continuous ramp for filled fields (map polygons), low -> high
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# --- Columns: set these to your table's column names ----------------------
COUNTRY <- "Country"                             # role: region
CODE    <- "Code"                                # role: label
LON     <- "Longitude (deg)"                     # role: x
LAT     <- "Latitude (deg)"                      # role: y
SHARE   <- "Renewable share of electricity (%)"  # role: value

# --- Data -----------------------------------------------------------------
# No map package is available, so the outlines are simplified lon/lat borders
# written by hand. Each border is stored once and shared by both neighbours
# ("-name" walks it backwards), so adjoining countries meet exactly.
borders <- list(
  CO_VE = c(-71.5, 11.8, -72.3, 9.8, -71.9, 7.0, -70.1, 6.9, -67.8, 6.2, -67.5, 3.5, -67.1, 1.2),
  CO_BR = c(-67.1, 1.2, -69.2, 1.1, -70.0, 0.6, -69.4, -1.0, -69.9, -4.2),
  CO_PE = c(-69.9, -4.2, -72.0, -2.4, -75.3, -0.1),
  CO_EC = c(-75.3, -0.1, -76.9, 0.3, -78.9, 1.4),
  CO_coast = c(-78.9, 1.4, -77.4, 3.8, -77.3, 6.0, -77.9, 7.2, -77.3, 8.7, -76.0, 9.3,
               -75.5, 10.8, -74.2, 11.3, -72.5, 11.8, -72.0, 12.3, -71.5, 11.8),
  VE_coast = c(-71.5, 11.8, -70.0, 12.2, -68.0, 10.6, -65.0, 10.6, -62.0, 10.7, -61.2, 9.0, -60.0, 8.4),
  VE_GY = c(-60.0, 8.4, -60.8, 6.8, -60.7, 5.2),
  VE_BR = c(-60.7, 5.2, -61.5, 4.5, -64.0, 4.1, -64.7, 2.2, -66.3, 0.8, -67.1, 1.2),
  GY_coast = c(-60.0, 8.4, -59.0, 7.7, -57.2, 6.0),
  GY_SR = c(-57.2, 6.0, -57.3, 5.0, -57.2, 3.9, -56.5, 2.0),
  GY_BR = c(-56.5, 2.0, -58.5, 1.3, -59.8, 1.8, -60.0, 3.5, -60.7, 5.2),
  SR_coast = c(-57.2, 6.0, -55.9, 5.95, -54.0, 5.8),
  SR_FG = c(-54.0, 5.8, -54.4, 2.2),
  SR_BR = c(-56.5, 2.0, -54.4, 2.2),
  BR_coast = c(-54.4, 2.2, -52.0, 2.3, -51.6, 4.1, -50.0, 1.5, -48.0, -0.8, -44.5, -2.3, -40.0, -2.9,
               -35.0, -5.2, -34.8, -7.5, -37.0, -11.0, -39.0, -14.0, -39.2, -18.0, -41.0, -22.0,
               -44.0, -23.0, -48.0, -26.0, -48.6, -28.5, -50.5, -31.0, -53.4, -33.7),
  BR_UY = c(-53.4, -33.7, -53.8, -32.0, -55.6, -30.9, -57.6, -30.2),
  BR_AR = c(-57.6, -30.2, -56.0, -28.5, -54.0, -27.2, -54.6, -25.6),
  BR_PY = c(-54.6, -25.6, -54.3, -24.0, -55.5, -22.5, -57.9, -22.1, -58.2, -20.2),
  BR_BO = c(-58.2, -20.2, -58.4, -17.5, -60.0, -16.3, -60.2, -15.0, -61.8, -13.5, -65.3, -9.7,
            -67.8, -10.3, -69.6, -10.9),
  BR_PE = c(-69.6, -10.9, -72.8, -9.5, -73.5, -7.5, -72.5, -5.2, -70.5, -4.2, -69.9, -4.2),
  UY_AR = c(-57.6, -30.2, -58.2, -32.0, -58.4, -33.0, -58.4, -34.0),
  UY_coast = c(-58.4, -34.0, -57.0, -34.4, -55.0, -34.9, -53.4, -33.7),
  AR_PY = c(-54.6, -25.6, -55.7, -27.4, -58.6, -27.3, -57.8, -25.4, -60.0, -24.0, -62.6, -22.2),
  AR_BO = c(-62.6, -22.2, -64.5, -22.2, -67.0, -22.9),
  AR_CL = c(-67.0, -22.9, -68.3, -24.3, -68.5, -27.0, -69.0, -30.0, -70.0, -33.0, -70.5, -36.0,
            -71.2, -39.0, -71.7, -42.0, -72.0, -45.0, -72.6, -48.0, -72.3, -50.5, -70.0, -52.0, -68.4, -52.4),
  AR_coast = c(-68.4, -52.4, -69.0, -51.6, -68.0, -50.0, -65.8, -47.8, -67.5, -46.5, -65.3, -45.0,
               -63.6, -42.6, -65.0, -41.0, -62.3, -40.7, -62.0, -39.0, -57.6, -38.2, -57.5, -36.0,
               -58.5, -34.6, -58.4, -34.0),
  PY_BO = c(-58.2, -20.2, -60.0, -19.4, -62.3, -20.3, -62.6, -22.2),
  BO_PE = c(-69.6, -10.9, -69.2, -12.6, -68.9, -13.5, -69.2, -15.0, -69.1, -16.2, -69.5, -17.5),
  CL_BO = c(-69.5, -17.5, -68.4, -19.4, -68.0, -21.5, -67.0, -22.9),
  PE_CL = c(-70.4, -18.3, -69.5, -17.5),
  PE_coast = c(-80.3, -3.4, -81.2, -5.0, -79.8, -7.2, -78.4, -9.0, -77.0, -12.0, -75.2, -15.2,
               -72.5, -16.7, -70.4, -18.3),
  EC_PE = c(-75.3, -0.1, -75.6, -1.5, -77.8, -3.0, -78.4, -4.6, -79.4, -4.5, -80.3, -3.4),
  EC_coast = c(-78.9, 1.4, -80.0, 0.0, -80.0, -1.0, -80.9, -2.2, -80.3, -3.4),
  CL_coast = c(-70.4, -18.3, -70.2, -23.0, -71.5, -30.0, -71.6, -33.5, -73.4, -37.5, -73.6, -41.5,
               -74.0, -46.0, -75.2, -49.5, -74.2, -52.0, -72.5, -53.3, -70.3, -52.7, -68.4, -52.4)
)
rings <- list(
  Colombia  = c("CO_VE", "CO_BR", "CO_PE", "CO_EC", "CO_coast"),
  Venezuela = c("VE_coast", "VE_GY", "VE_BR", "-CO_VE"),
  Guyana    = c("GY_coast", "GY_SR", "GY_BR", "-VE_GY"),
  Suriname  = c("SR_coast", "SR_FG", "-SR_BR", "-GY_SR"),
  Brazil    = c("BR_coast", "BR_UY", "BR_AR", "BR_PY", "BR_BO", "BR_PE", "-CO_BR", "-VE_BR", "-GY_BR", "SR_BR"),
  Uruguay   = c("BR_UY", "UY_AR", "UY_coast"),
  Argentina = c("BR_AR", "AR_PY", "AR_BO", "AR_CL", "AR_coast", "-UY_AR"),
  Paraguay  = c("BR_PY", "PY_BO", "-AR_PY"),
  Bolivia   = c("BO_PE", "CL_BO", "-AR_BO", "-PY_BO", "BR_BO"),
  Peru      = c("BR_PE", "CO_PE", "EC_PE", "PE_coast", "PE_CL", "-BO_PE"),
  Ecuador   = c("CO_EC", "EC_coast", "-EC_PE"),
  Chile     = c("CL_coast", "-AR_CL", "-CL_BO", "-PE_CL")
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

df <- bind_rows(lapply(names(rings), function(k) {
  pts <- do.call(rbind, lapply(rings[[k]], function(s) {
    xy <- matrix(borders[[sub("^-", "", s)]], ncol = 2, byrow = TRUE)
    if (startsWith(s, "-")) xy[nrow(xy):1, , drop = FALSE] else xy
  }))
  tibble::tibble(
    !!COUNTRY := k, !!CODE := codes[[k]],
    !!LON := pts[, 1], !!LAT := pts[, 2], !!SHARE := shares[[k]]
  )
}))

# --- Plot -------------------------------------------------------------------
# Lambert azimuthal equal-area projection centred on South America (spherical, km)
lon0 <- mean(range(df[[LON]])) * pi / 180
lat0 <- mean(range(df[[LAT]])) * pi / 180
lam  <- df[[LON]] * pi / 180
phi  <- df[[LAT]] * pi / 180
k    <- sqrt(2 / (1 + sin(lat0) * sin(phi) + cos(lat0) * cos(phi) * cos(lam - lon0)))
df$x_km <- 6371 * k * cos(phi) * sin(lam - lon0)
df$y_km <- 6371 * k * (cos(lat0) * sin(phi) - sin(lat0) * cos(phi) * cos(lam - lon0))

# One label per country, at the mean of its outline vertices (stays inside the thin Chile)
labels <- df |>
  group_by(.data[[COUNTRY]]) |>
  summarise(
    !!CODE := first(.data[[CODE]]), !!SHARE := first(.data[[SHARE]]),
    x_km = mean(x_km), y_km = mean(y_km),
    .groups = "drop"
  )

# Label colour follows the fill's lightness so it reads on every fill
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

p <- ggplot(df, aes(x = .data[["x_km"]], y = .data[["y_km"]])) +
  geom_polygon(
    aes(fill = .data[[SHARE]], group = .data[[COUNTRY]]),
    color = PAGE_BG, linewidth = 0.3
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
    subtitle = "South America · Lambert azimuthal equal-area projection",
    caption  = if (has_missing) paste0("Gray: no data (", paste(missing_names, collapse = ", "), ")") else NULL,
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
    legend.key.height = unit(0.9, "in"),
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

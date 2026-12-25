#' anyplot.ai
#' area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
NEUTRAL     <- INK  # Imprint neutral anchor: the snow-height outline

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: grain types of the International Classification for Seasonal Snow on the Ground
GRAIN_COLORS <- c(
  "New snow"          = "#009E73",  # brand green
  "Rounded grains"    = "#BD8233",  # ochre, kept apart from the surface-hoar purple
  "Faceted crystals"  = "#2ABCCD",  # cyan for the convention's light blue
  "Depth hoar"        = "#4467A3",  # blue
  "Surface hoar"      = "#C475FD",  # lavender, stands out from ochre and green neighbours
  "Melt forms"        = "#AE3030"   # matte red names a grain type here
)
GRAIN_CODES  <- c("New snow" = "PP", "Rounded grains" = "RG", "Faceted crystals" = "FC",
                  "Depth hoar" = "DH", "Surface hoar" = "SH", "Melt forms" = "MF")
SURFACE_HOAR <- "Surface hoar"

# Columns: set these to your table's column names
DATE         <- "Date"                       # role: date
LAYER        <- "Layer"                      # role: layer
LAYER_BOTTOM <- "Layer bottom (cm)"          # role: layer_bottom_cm
LAYER_TOP    <- "Layer top (cm)"             # role: layer_top_cm
GRAIN_TYPE   <- "Grain type"                 # role: grain_type
STATION      <- "Station"                    # role: extra

# Data: replace this block with your own table, for example df <- read.csv("snowpack.csv", check.names = FALSE)
# A small snowpack model: each layer keeps a mass per area (kg/m²) from its snowfall,
# its density rises as it settles, thickness = mass / density, layers stack from the ground.
set.seed(42)
days <- seq(as.Date("2024-11-01"), as.Date("2025-05-31"), by = "day")
snowfalls <- tibble::tibble(
  day = as.Date(c("2024-11-21", "2024-11-29", "2024-12-08", "2024-12-19", "2024-12-28",
                  "2025-01-12", "2025-01-24", "2025-02-03", "2025-02-22", "2025-03-04",
                  "2025-03-15", "2025-03-27", "2025-04-08", "2025-04-22")),
  water_kg_m2 = c(28, 18, 35, 22, 40, 45, 30, 38, 42, 30, 48, 25, 20, 15)
)
hoar_day    <- as.Date("2025-01-09")  # clear nights grow surface hoar on the snow surface
facet_day   <- as.Date("2025-02-14")  # a cold, dry spell facets the surface layer
early_until <- as.Date("2024-12-01")  # thin early-season layers near the ground facet into depth hoar
melt_start  <- as.Date("2025-04-05")

mass <- numeric(0); rho <- numeric(0); grain <- character(0); born <- as.Date(character(0)); id <- integer(0)
n_layers <- 0L
rows <- list()
for (k in seq_along(days)) {
  today <- days[k]
  if (today == hoar_day) {
    mass <- c(mass, 3); rho <- c(rho, 200); grain <- c(grain, "Surface hoar")
    n_layers <- n_layers + 1L
    born <- c(born, today); id <- c(id, n_layers)
  }
  fall <- snowfalls$water_kg_m2[snowfalls$day == today]
  if (length(fall) == 1) {
    mass <- c(mass, fall); rho <- c(rho, runif(1, 85, 115)); grain <- c(grain, "New snow")
    n_layers <- n_layers + 1L
    born <- c(born, today); id <- c(id, n_layers)
  }
  if (length(mass) == 0) next

  # Settling: denser under more overburden; surface hoar and melt forms settle to their own limits
  overburden <- rev(cumsum(rev(mass))) - mass / 2
  rho_max <- ifelse(grain == "Melt forms", 460, ifelse(grain == "Surface hoar", 240, 380))
  rate <- ifelse(grain == "Surface hoar", 0.01, 0.035 + overburden / 6000)
  rho <- pmax(rho, rho + (rho_max - rho) * pmin(rate, 0.2))

  # Metamorphism
  age <- as.numeric(today - born)
  grain[grain == "New snow" & age >= 5] <- "Rounded grains"
  early <- born < early_until & grain != "Melt forms"
  grain[early & age >= 14] <- "Faceted crystals"
  grain[early & age >= 38] <- "Depth hoar"
  if (today == facet_day && grain[length(grain)] == "Rounded grains") grain[length(grain)] <- "Faceted crystals"

  # Spring melt removes mass from the top; a wetting front turns the layers above it into melt forms
  if (today >= melt_start) {
    melt_days <- as.numeric(today - melt_start)
    melt <- if (length(fall) == 1) 0 else max(0, 0.6 * melt_days + rnorm(1, 0, 2))
    while (melt > 0 && length(mass) > 0) {
      top <- length(mass)
      taken <- min(melt, mass[top])
      mass[top] <- mass[top] - taken
      melt <- melt - taken
      if (mass[top] < 0.2) {
        mass <- mass[-top]; rho <- rho[-top]; grain <- grain[-top]; born <- born[-top]; id <- id[-top]
      }
    }
    if (length(mass) == 0) next
    depth_from_surface <- rev(cumsum(rev(mass / rho * 100))) - mass / rho * 100
    grain[depth_from_surface <= 4 * melt_days & as.numeric(today - born) >= 2] <- "Melt forms"
  }

  thickness <- mass / rho * 100
  rows[[length(rows) + 1]] <- tibble::tibble(
    date = today, layer = id, bottom = cumsum(thickness) - thickness, top = cumsum(thickness), grain = grain
  )
}
profiles <- bind_rows(rows)
df <- tibble::tibble(
  !!DATE         := profiles$date,
  !!LAYER        := profiles$layer,
  !!LAYER_BOTTOM := round(profiles$bottom, 2),
  !!LAYER_TOP    := round(profiles$top, 2),
  !!GRAIN_TYPE   := profiles$grain,
  !!STATION      := "Kaltgrat Observatory, 2,850 m"
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!DATE := as.Date(.data[[DATE]])) |>
  filter(!is.na(.data[[DATE]]), !is.na(.data[[LAYER_BOTTOM]]), !is.na(.data[[LAYER_TOP]]))

# Each profile spans until the next one, at most one usual profile step (no snow between)
dates <- sort(unique(df[[DATE]]))
step <- if (length(dates) > 1) as.numeric(median(diff(dates))) else 1
date_end <- pmin(c(dates[-1], dates[length(dates)] + step), dates + step)
df <- df |> mutate(x_start = .data[[DATE]], x_end = date_end[match(.data[[DATE]], dates)])

# Grain types in the convention's order; types outside it get the unused Imprint hues
present <- unique(na.omit(df[[GRAIN_TYPE]]))
grain_levels <- c(intersect(names(GRAIN_COLORS), present), setdiff(present, names(GRAIN_COLORS)))
spare <- setdiff(IMPRINT_PALETTE, GRAIN_COLORS)
fill_values <- setNames(ifelse(grain_levels %in% names(GRAIN_COLORS), GRAIN_COLORS[grain_levels],
                               spare[cumsum(!grain_levels %in% names(GRAIN_COLORS))]), grain_levels)
fill_labels <- ifelse(grain_levels %in% names(GRAIN_CODES),
                      paste0(grain_levels, " (", GRAIN_CODES[grain_levels], ")"), grain_levels)
df <- df |> mutate(!!GRAIN_TYPE := factor(.data[[GRAIN_TYPE]], levels = grain_levels))

# Snow height outline: steps along the stack top, down to the ground where the snow starts and ends
surface <- df |>
  group_by(x_start, x_end) |>
  summarise(height = max(.data[[LAYER_TOP]], na.rm = TRUE), .groups = "drop") |>
  arrange(x_start) |>
  mutate(run = cumsum(c(TRUE, x_start[-1] != x_end[-n()])))
outline <- surface |>
  group_by(run) |>
  reframe(
    x = c(first(x_start), as.vector(rbind(x_start, x_end)), last(x_end)),
    y = c(0, rep(height, each = 2), 0)
  )

# Surface hoar callout: the first surface-hoar layer, labelled with the date it was buried
hoar <- df |> filter(.data[[GRAIN_TYPE]] == SURFACE_HOAR)
callout <- NULL
if (nrow(hoar) > 0) {
  hoar_layer <- hoar[[LAYER]][which.min(hoar[[DATE]])]
  heights <- surface |> select(x_start, height)
  hoar_band <- hoar |>
    filter(.data[[LAYER]] == hoar_layer) |>
    left_join(heights, by = "x_start") |>
    filter(.data[[LAYER_TOP]] < height - 0.01)
  if (nrow(hoar_band) > 0) {
    target <- hoar_band[ceiling(nrow(hoar_band) * 0.35), ]
    callout <- tibble::tibble(
      x = target$x_start + (target$x_end - target$x_start) / 2,
      y = (target[[LAYER_BOTTOM]] + target[[LAYER_TOP]]) / 2,
      label_x = target$x_start - 9 * step,
      label_y = max(surface$height[surface$x_start >= target$x_start - 30 * step &
                                     surface$x_start <= target$x_start]) * 1.1,
      label = paste0("Surface hoar, buried ", format(min(hoar_band[[DATE]]), "%d %b"))
    )
  }
}

# Title names the station and the winter
station <- na.omit(unique(df[[STATION]]))
years <- format(range(df[[DATE]]), "%Y")
winter <- if (years[1] == years[2]) years[1] else paste0(years[1], "–", substr(years[2], 3, 4))
plot_title <- paste0(if (length(station) > 0) paste0(station[1], " · ") else "", "Winter ", winter,
                     " · area-snowpack-layers · r · ggplot2 · anyplot.ai")
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

month_start <- as.Date(format(min(df[[DATE]]), "%Y-%m-01"))
month_end <- seq(as.Date(format(max(df$x_end), "%Y-%m-01")), by = "month", length.out = 2)[2]

p <- ggplot(df) +
  geom_rect(aes(xmin = x_start, xmax = x_end, ymin = .data[[LAYER_BOTTOM]], ymax = .data[[LAYER_TOP]],
                fill = .data[[GRAIN_TYPE]], colour = .data[[GRAIN_TYPE]]), linewidth = 0.08) +
  geom_segment(aes(x = x_start, xend = x_end, y = .data[[LAYER_TOP]], yend = .data[[LAYER_TOP]]),
               colour = alpha(PAGE_BG, 0.35), linewidth = 0.12) +
  geom_path(data = outline, aes(x = x, y = y, group = run), colour = NEUTRAL, linewidth = 0.6,
            linejoin = "mitre") +
  scale_fill_manual(values = fill_values, labels = fill_labels, drop = FALSE, name = GRAIN_TYPE) +
  scale_colour_manual(values = fill_values, guide = "none") +
  scale_x_date(limits = c(month_start, month_end), date_breaks = "1 month", date_labels = "%b",
               expand = expansion(mult = 0)) +
  scale_y_continuous(limits = c(0, max(surface$height) * 1.16), breaks = scales::breaks_pretty(n = 8),
                     expand = expansion(mult = 0)) +
  labs(title = plot_title, x = DATE, y = "Height above ground (cm)") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_size, margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.key.size   = unit(0.45, "cm"),
    plot.margin       = margin(12, 14, 10, 10)
  )

if (!is.null(callout)) {
  p <- p +
    geom_segment(data = callout, aes(x = label_x, y = label_y, xend = x, yend = y),
                 colour = INK, linewidth = 0.3) +
    geom_point(data = callout, aes(x = x, y = y), colour = INK, size = 0.6) +
    geom_label(data = callout, aes(x = label_x, y = label_y, label = label), colour = INK,
               fill = ELEVATED_BG, size = 3, linewidth = 0, hjust = 1, label.padding = unit(0.15, "lines"))
}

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
